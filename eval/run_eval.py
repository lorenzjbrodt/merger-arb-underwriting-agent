"""Run every extraction version on the evaluation deals -> eval/runs/<deal_id>/<version>.json.

The 20 deals are a held-out test set: run them once per frozen pipeline version (mua.PIPELINE_VERSION), never to
develop or debug. Output: eval/runs/<version>/<deal_id>/<extraction version>.json.

No memo, no prices: the evaluation scores the extracted terms (against blind hand labels, eval/score.py) and the
timing forecast built from each version's verified terms (against the closing date EDGAR shows). Runs are resumable
(existing files are skipped) and stop cleanly at the budget cap. Do not open eval/runs/ before labeling.

    python eval/run_eval.py [--versions v0,v1,v2,v3] [--only E01,E02] [--force]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua import PIPELINE_VERSION, llm, market, returns, timing  # noqa: E402
from mua import config as C  # noqa: E402
from mua.extract import extract  # noqa: E402
from mua.pipeline import load_deal  # noqa: E402
from mua.retrieval import Retriever  # noqa: E402

RUNS = ROOT / "eval" / "runs" / PIPELINE_VERSION          # one folder per frozen pipeline version


def forecast(verified: dict, deal, a) -> tuple[dict, dict | None]:
    g = timing.parse_expected_closing(verified.get("expected_closing"), deal.announce_date, a.fiscal_year_end)
    offer = returns.offer_value(verified)["value"]
    sh = market.shares_outstanding(deal.cik, deal.announce_date)
    dv = sh["shares"] * offer / 1e6 if sh and offer else None
    feats = timing.features_from_terms(verified, a.sic, dv, g, market.fred_features(deal.announce_date))
    return timing.load().predict(feats, deal.announce_date), g


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--versions", default="v0,v1,v2,v3")
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--label", help="output folder under eval/runs/ (default: the pipeline version), e.g. 1.1-rep2 or 1.1-sonnet")
    ap.add_argument("--model", help="extraction model (default: config.EXTRACT_MODEL); a model ablation, not tuning")
    ap.add_argument("--fresh", action="store_true", help="bypass the response cache: read and write a separate cache for this label, "
                    "so the original responses stay untouched and the repeat itself stays reproducible")
    a = ap.parse_args()
    global RUNS
    label = a.label or PIPELINE_VERSION
    RUNS = ROOT / "eval" / "runs" / label
    if a.fresh:
        C.LLM_CACHE = C.DATA / f"llm_cache_{label}"           # llm.call reads C.LLM_CACHE at call time
    rows = list(csv.DictReader(open(ROOT / "eval" / "deals.csv")))
    if a.only:
        rows = [r for r in rows if r["deal_id"] in a.only.split(",")]
    for r in rows:
        todo = [v for v in a.versions.split(",") if a.force or not (RUNS / r["deal_id"] / f"{v}.json").exists()]
        if not todo:
            continue
        deal, ann = load_deal(cik=r["cik"], announce_date=r["announce_date"])
        R = Retriever(deal.chunks)
        for v in todo:
            try:
                rec = extract(v, deal, retriever=R, model=a.model)
            except llm.BudgetExceeded as e:
                print(f"budget cap reached: {e}; stopping")
                return
            fields = rec["verify"]["fields"]
            verified = {n: (f["value"] if f["status"] == "pass" else None) for n, f in fields.items()}
            tm, g = forecast(verified, deal, ann)
            out = {"pipeline": label, "code_version": PIPELINE_VERSION, "fresh_cache": bool(a.fresh), "deal_id": r["deal_id"], "company": deal.company, "cik": deal.cik, "announce_date": deal.announce_date,
                   "version": v, "model": rec["model"], "effort": rec["effort"], "error": rec.get("error"),
                   "summary": rec["verify"]["summary"], "fields": fields, "usage": rec["usage"], "timing": tm, "stated_closing": g,
                   "notes": rec.get("notes", []), "submissions": rec.get("submissions"),
                   "first_submission_summary": rec.get("first_submission_summary"),
                   "trace": [s for s in rec.get("trace", []) if s.get("step") in ("search", "read", "submit", "verifier_feedback")]}
            p = RUNS / r["deal_id"] / f"{v}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=1, default=str))
            s, u = out["summary"], out["usage"]
            print(f"{r['deal_id']} {v}: pass {s['pass']} fail {s['fail']} not stated {s['not_stated']} | ${u['cost_usd']:.4f} "
                  f"{u['llm_seconds']:.0f}s | ledger ${llm.spent():.3f}", flush=True)


if __name__ == "__main__":
    main()
