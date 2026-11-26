"""Score every extraction version against the blind hand labels -> results/eval_scores.md and .json.

    python eval/score.py                                  # labels from eval/labels.csv (the filled-in template)
    python eval/score.py --labels other.csv --out /tmp/x  # e.g. a test file

Metrics per version (over the labelled deals and fields; a blank label cell is skipped):
  field accuracy       agent value equals the label: exact for categories and yes/no, money within 1%, same date,
                       same number of go-shop days; a missing agent value counts as wrong when the label has a value
  verified accuracy    the same, over the values that passed the verifier
  citation validity    share of the agent's non-null values whose quote passed the verifier (verbatim in the cited
                       section, numbers present)
  abstention precision share of the agent's nulls ("not stated") where the label is also absent
  hallucination rate   share of label-absent fields where the agent gave a value anyway
  cost, latency        mean USD and LLM seconds per deal
  timing error         |forecast closing date - actual closing date (EDGAR)| over closed deals, against the stated
                       date (midpoint of the stated window) and P1's median days by deal type
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua.schema import LABEL_FIELDS  # noqa: E402
from mua.timing import _add_months  # noqa: E402

P1 = json.loads((ROOT / "models" / "p1_constants.json").read_text())
VERSIONS = ["v0", "v1", "v2", "v3"]
ABSENT = {"not stated", "none", "n/a", "na", "-", "no go-shop", "no go shop"}
MONEY = {"offer_price", "target_fee_usd_m", "reverse_fee_usd_m"}
YESNO = {"hsr_required", "financing_condition", "shareholder_vote", "other_approvals"}


def _d(s) -> date | None:
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def norm_label(field: str, raw: str):
    """(present, value) from a label cell; None if the cell is blank (unlabelled)."""
    s = (raw or "").strip()
    if not s:
        return None
    low = s.lower()
    if field == "other_approvals":
        if low in ("none", "no"):
            return (True, "no")
        if low in ABSENT:
            return (False, None)
        return (True, "yes")
    if low in ABSENT or (field == "go_shop_days" and low in ("0", "no")):
        return (False, None)
    if field in YESNO:
        return (True, "yes" if low in ("yes", "y", "true", "1") else "no")
    if field in MONEY or field == "go_shop_days":
        try:
            return (True, float(re.sub(r"[$,\s]", "", s)))
        except ValueError:
            return (True, s)
    if field == "outside_date":
        d = _d(s)
        return (True, d.isoformat() if d else s)
    return (True, low.replace(" ", "_").replace("-", "_"))


def agent_value(field: str, f: dict):
    """The agent's answer in label space (None = not stated)."""
    v = lambda n: (f.get(n) or {}).get("value")                     # noqa: E731
    if field == "offer_price":
        x = v("offer_price_per_share")
        return float(x) if x is not None else None
    if field in ("consideration_type", "structure"):
        return v(field)
    if field == "target_fee_usd_m":
        x = v("target_termination_fee_usd")
        return float(x) / 1e6 if x is not None else None
    if field == "reverse_fee_usd_m":
        x = v("reverse_termination_fee_usd")
        return float(x) / 1e6 if x is not None else None
    if field == "outside_date":
        x = v("outside_date")
        if x is None:
            return None
        d = _d(x)
        if d:
            return d.isoformat()
        m = re.search(r"(\d+)\s+months", str(x))
        a = _d(v("agreement_date"))
        return _add_months(a, int(m.group(1))).isoformat() if m and a else str(x)
    if field == "hsr_required":
        x = v("hsr_required")
        return None if x is None else ("yes" if x else "no")
    if field == "financing_condition":
        x = v("financing_condition")
        return None if x is None else ("yes" if x else "no")
    if field == "shareholder_vote":
        x = v("target_shareholder_vote")
        return None if x is None else ("yes" if x else "no")
    if field == "other_approvals":
        fo, cf, sr = v("other_antitrust_or_foreign_approvals"), v("cfius_required"), v("sector_regulators")
        if (fo and len(fo)) or cf or (sr and len(sr)):
            return "yes"
        if fo is not None or cf is not None or sr is not None:
            return "no"
        return None
    if field == "go_shop_days":
        x = v("go_shop_days")
        if x is None:
            return None
        d, a = _d(x), _d(v("agreement_date"))
        return float((d - a).days) if d and a else float(x) if not d else None
    return None


def same(field: str, a, b) -> bool:
    if a is None or b is None:
        return False
    if field in MONEY:
        try:
            return abs(float(a) - float(b)) <= 0.01 * abs(float(b))
        except (TypeError, ValueError):
            return False
    if field == "go_shop_days":
        try:
            return abs(float(a) - float(b)) < 0.5
        except (TypeError, ValueError):
            return False
    return str(a).lower() == str(b).lower()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default=str(ROOT / "eval" / "labels.csv"))
    versions = sorted(p.name for p in (ROOT / "eval" / "runs").iterdir() if p.is_dir())
    ap.add_argument("--pipeline", default=versions[-1] if versions else "1.1", help=f"frozen pipeline version ({', '.join(versions)})")
    ap.add_argument("--runs", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    a.runs = a.runs or str(ROOT / "eval" / "runs" / a.pipeline)
    default_out = str(ROOT / "results" / f"eval_scores_{a.pipeline}")
    a.out = a.out or default_out
    deals = {r["deal_id"]: r for r in csv.DictReader(open(ROOT / "eval" / "deals.csv"))}
    label_free = not Path(a.labels).exists()
    if label_free:                       # before the hand labels exist: only the metrics that need no label
        labels = {d: {} for d in deals}
        if a.out == default_out:
            a.out = str(ROOT / "results" / f"eval_label_free_{a.pipeline}")
    else:
        labels = {r["deal_id"]: r for r in csv.DictReader(open(a.labels))}
    runs = Path(a.runs)
    res, per_field, timing = {}, {}, {}
    stated_err, median_err = [], []
    for v in VERSIONS:
        acc, acc_ver, cite, abst, hall, cost, secs, terr, given, nst = [], [], [], [], [], [], [], [], [], []
        pf = {f: [] for f in LABEL_FIELDS}
        n_deals = 0
        for did, lab in labels.items():
            p = runs / did / f"{v}.json"
            if not p.exists():
                continue
            n_deals += 1
            run = json.loads(p.read_text())
            fields = run["fields"]
            cost.append(run["usage"]["cost_usd"])
            given.append(sum(1 for f in fields.values() if f["status"] != "not stated" and f.get("value") is not None))
            nst.append(sum(1 for f in fields.values() if f["status"] == "not stated"))
            secs.append(run["usage"]["llm_seconds"])
            for fl in LABEL_FIELDS:
                L = norm_label(fl, lab.get(fl, ""))
                if L is None:
                    continue
                present, lv = L
                av = agent_value(fl, fields)
                if present:
                    ok = same(fl, av, lv)
                    acc.append(ok)
                    pf[fl].append(ok)
                else:
                    hall.append(av is not None)
                if av is None:
                    abst.append(not present)
            for n, f in fields.items():
                if f["status"] != "not stated" and f.get("value") is not None:
                    cite.append(f["status"] == "pass")
            for fl in LABEL_FIELDS:                                        # accuracy among verified values
                L = norm_label(fl, lab.get(fl, ""))
                src = {"offer_price": "offer_price_per_share", "target_fee_usd_m": "target_termination_fee_usd",
                       "reverse_fee_usd_m": "reverse_termination_fee_usd", "shareholder_vote": "target_shareholder_vote"}.get(fl, fl)
                if L and L[0] and src in fields and fields[src]["status"] == "pass":
                    acc_ver.append(same(fl, agent_value(fl, fields), L[1]))
            d = deals.get(did, {})
            if d.get("status") == "closed" and run.get("timing", {}).get("date"):
                actual = _d(d["closing_date"])
                terr.append(abs((_d(run["timing"]["date"]) - actual).days))
                if v == "v3":
                    g = run.get("stated_closing")
                    if g:
                        stated_err.append(abs((_d(g["mid"]) - actual).days))
                    st = norm_label("structure", lab.get("structure", "")) or (True, (fields.get("structure") or {}).get("value"))
                    key = "tender_offer" if st[1] == "tender_offer" else "one_step_merger"
                    median_err.append(abs((_d(d["announce_date"]) + timedelta(days=P1["median_days_by_structure"][key]) - actual).days))
        mean = lambda x: (sum(x) / len(x)) if x else None                 # noqa: E731
        res[v] = {"deals": n_deals, "given_per_deal": mean(given), "not_stated_per_deal": mean(nst), "field_accuracy": mean(acc), "n_fields": len(acc), "verified_accuracy": mean(acc_ver),
                  "citation_validity": mean(cite), "abstention_precision": mean(abst), "n_abstentions": len(abst),
                  "hallucination_rate": mean(hall), "n_label_absent": len(hall), "cost_per_deal": mean(cost),
                  "seconds_per_deal": mean(secs), "timing_mae_days": mean(terr), "timing_deals": len(terr)}
        per_field[v] = {f: mean(x) for f, x in pf.items()}
    timing = {"stated_date_mae_days": (sum(stated_err) / len(stated_err)) if stated_err else None, "stated_deals": len(stated_err),
              "median_by_type_mae_days": (sum(median_err) / len(median_err)) if median_err else None, "median_deals": len(median_err)}
    f = lambda x, p=True: "n/a" if x is None else (f"{x:.0%}" if p else f"{x:.1f}")  # noqa: E731
    L = [f"# Evaluation of frozen pipeline {a.pipeline}: extraction versions against blind hand labels", "",
         (f"Labels: `{Path(a.labels).name}` ({len(labels)} deals). " if not label_free else
          f"**No hand labels yet** (`eval/labels.csv` missing): only the metrics that need no label are filled in "
          f"({len(labels)} deals); accuracy, abstention precision and hallucination rate wait for the labels. ") +
         f"Agent runs: `eval/runs/{a.pipeline}/`. Script: `eval/score.py --pipeline {a.pipeline}`.", "",
         "| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | "
         "Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for v in VERSIONS:
        r = res[v]
        gv = "n/a" if r["given_per_deal"] is None else f"{r['given_per_deal']:.1f} / {r['not_stated_per_deal']:.1f}"
        L.append(f"| {v} | {r['deals']} | {gv} | {f(r['field_accuracy'])} ({r['n_fields']}) | {f(r['verified_accuracy'])} | {f(r['citation_validity'])} | "
                 f"{f(r['abstention_precision'])} ({r['n_abstentions']}) | {f(r['hallucination_rate'])} ({r['n_label_absent']}) | "
                 f"{'n/a' if r['cost_per_deal'] is None else '$' + format(r['cost_per_deal'], '.4f')} | {f(r['seconds_per_deal'], False)} | "
                 f"{f(r['timing_mae_days'], False)} ({r['timing_deals']}) |")
    L += ["", f"Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) "
              f"{f(timing['stated_date_mae_days'], False)} days ({timing['stated_deals']} deals with a stated date); P1's median by deal type "
              f"{f(timing['median_by_type_mae_days'], False)} days ({timing['median_deals']} deals).", "",
          "Per-field accuracy:", "", "| Field | " + " | ".join(VERSIONS) + " |", "|---|" + "---:|" * len(VERSIONS)]
    for fl in LABEL_FIELDS:
        L.append(f"| {fl} | " + " | ".join(f(per_field[v][fl]) for v in VERSIONS) + " |")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    Path(a.out + ".md").write_text("\n".join(L) + "\n")            # not with_suffix: "1.0" would lose its ".0"
    Path(a.out + ".json").write_text(json.dumps({"versions": res, "per_field": per_field, "timing_benchmarks": timing}, indent=1) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
