"""Backtest of the monitor (pipeline 1.4) on the 18 closed held-out deals, from the announcement to the closing.

Run once, after the freeze (git tag pipeline-1.4). Nothing is tuned on its output.

    python eval/monitor_backtest.py --estimate      # cost estimate from EDGAR metadata only (no documents, no LLM)
    python eval/monitor_backtest.py --run --cap 6   # the one run; stops when this run's spend reaches the cap (USD)
    python eval/monitor_backtest.py --report        # results/monitor_backtest_1.4.md from the stored timelines

Pre-registered definitions (fixed before the run)
- Window: every filing listed under the target's CIK from the announcement date to the filing date of the completion
  8-K (closing_evidence in eval/deals.csv), in acceptance order. Only the target's CIK: the deal documents of buyers and
  bidders (425, SC TO-T, DFAN14A) are listed under the target as subject company.
- Ground truth from EDGAR metadata only (no hand labels); the triage never receives the item numbers (they are kept out
  of its input and masked in the text):
    vote              8-K with Item 5.07
    closing           8-K with Item 2.01
    termination       8-K with Item 1.02 and without Item 2.01 (completion 8-Ks carry 1.02 for the target's credit
                      agreement, which is not a termination of the deal)
    amendment         8-K with Item 1.01 and an EX-2 exhibit, other than the filing that the base run read
    tender_amendment  SC TO-T/A
  Detected when the triage marks the filing relevant with the event type: vote -> shareholder_vote, closing -> closing,
  termination -> termination, amendment -> agreement_amendment or price_change, tender_amendment -> any event type (the
  types assigned are reported).
- Irrelevant by metadata (false alarms): 8-Ks whose items are only 2.02 and 9.01 (earnings), which reach the model; and,
  reported apart, the forms the triage rules skip (zero false alarms by construction).
- Citation validity of updates: verified values / values submitted (pass / (pass + fail)), over every field an update
  returned with a value; likewise for the preliminary cards and the triage's evidence excerpts.
- Costs: the monitor's live LLM spend per deal and per filing; the base run is reported apart (its extraction is the
  cached 1.1 run).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua import PIPELINE_VERSION, llm, monitor as M  # noqa: E402

OUT = ROOT / "eval" / "runs" / f"monitor-{PIPELINE_VERSION}"
REPORT = ROOT / "results" / f"monitor_backtest_{PIPELINE_VERSION}"
REPORT_JSON = ROOT / "results" / f"monitor_backtest_{PIPELINE_VERSION}.json"
GT_TYPES = ["vote", "closing", "termination", "amendment", "tender_amendment"]
DETECT = {"vote": {"shareholder_vote"}, "closing": {"closing"}, "termination": {"termination"},
          "amendment": {"agreement_amendment", "price_change"}, "tender_amendment": set(M.EVENTS)}


def ground_truth(ev: dict, base_accession: str | None) -> set[str]:
    form, items = ev["form"].upper(), set(ev.get("items") or [])
    out = set()
    if form in ("8-K", "8-K/A"):
        if "5.07" in items:
            out.add("vote")
        if "2.01" in items:
            out.add("closing")
        if "1.02" in items and "2.01" not in items:
            out.add("termination")
        ex = [x.get("type", "") for x in ev.get("exhibits") or []]
        if "1.01" in items and any(t.startswith("EX-2") for t in ex) and ev["accession"] != base_accession:
            out.add("amendment")
    if form == "SC TO-T/A":
        out.add("tender_amendment")
    return out


def irrelevant_by_metadata(ev: dict) -> bool:
    items = set(ev.get("items") or [])
    return ev["form"].upper() in ("8-K", "8-K/A") and "2.02" in items and items <= {"2.02", "9.01"}


def deals() -> list[dict]:
    rows = [r for r in csv.DictReader(open(ROOT / "eval" / "deals.csv")) if r["status"] == "closed"]
    for r in rows:
        m = re.search(r"filed (\d{4}-\d{2}-\d{2})", r["closing_evidence"])
        r["end"] = m.group(1) if m else r["closing_date"]
    return rows


# ------------------------------------------------------------------ estimate (metadata only)
def estimate(per_model_filing: float, per_note: float, note_share: float) -> None:
    tot_n = tot_m = 0
    for r in deals():
        rows = [x for x in M._rows(r["cik"], 24 * 365) if r["announce_date"] <= x["filing_date"] <= r["end"]]
        to_model = [x for x in rows if not M.SKIP_FORMS.match(x["form"].upper()) and x["form"].upper() not in M.DELIST_FORMS]
        tot_n += len(rows); tot_m += len(to_model)
        print(f"{r['deal_id']}: {len(rows)} filings, {len(to_model)} to the model")
    cost = tot_m * per_model_filing + tot_m * note_share * per_note
    print(f"total {tot_n} filings, {tot_m} to the model; estimate ${cost:.2f} "
          f"(${per_model_filing:.4f} per model filing for triage and updates, notes on {note_share:.0%} at ${per_note:.3f})")


# ------------------------------------------------------------------ the run
def run_one(r: dict, stop_at: float) -> dict:
    p = OUT / f"{r['deal_id']}.json"
    if p.exists():
        return json.loads(p.read_text())
    e = M.new_entry(r["deal_id"], r["cik"], r["announce_date"], [], r["company"])
    e["since"] = r["announce_date"]
    t0 = time.monotonic()
    tl = M.run_monitor(e, until=r["end"], notes=True, base_memo=False, quote_live=False, max_age_hours=24 * 365,
                       log=lambda m: None, budget_stop=stop_at)
    out = {"deal_id": r["deal_id"], "company": r["company"], "cik": r["cik"], "announce_date": r["announce_date"], "end": r["end"],
           "pipeline": PIPELINE_VERSION, "complete": llm.spent() < stop_at, "wall_seconds": round(time.monotonic() - t0, 1),
           "entry": {k: v for k, v in e.items() if k not in ("card",)}, "timeline": [_slim(ev) for ev in tl], "totals": M.totals(tl)}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, default=str))
    print(f"{r['deal_id']}: {len(tl)} filings, ${out['totals']['cost_usd']:.4f}, {out['wall_seconds']:.0f}s, ledger ${llm.spent():.3f}", flush=True)
    return out


def _slim(ev: dict) -> dict:
    ev = dict(ev)
    ev.pop("base_sections", None)
    ev.pop("calls", None)                      # per-call logs stay in the ledger; usage totals stay here
    if ev.get("update"):
        ev["update"] = {k: v for k, v in ev["update"].items() if k != "trace"}
    sc = ev.get("stage_change")
    if sc and sc.get("memo"):
        ev["stage_change"] = {**sc, "memo": None}
    return ev


# ------------------------------------------------------------------ the report
def analyse() -> dict:
    res = {"deals": [], "gt": {k: {"n": 0, "hit": 0, "misses": []} for k in GT_TYPES}, "tender_types": Counter(),
           "fa": {"n": 0, "alarms": 0, "examples": []}, "rule_irrelevant": {"n": 0, "alarms": 0},
           "cite": {"update": Counter(), "card": Counter(), "evidence": Counter()}, "events": Counter(), "urgency": Counter(),
           "by_form": defaultdict(lambda: Counter()), "cost": {}, "fails": [], "stage0": [], "notes": Counter()}
    for p in sorted(OUT.glob("E*.json")):
        d = json.loads(p.read_text())
        tl = d["timeline"]
        base_acc = next((ev["accession"] for ev in tl if (ev.get("stage_change") or {}).get("to") == "agreement: base run"), None)
        for ev in tl:
            tri = ev["triage"]
            ev_types = set(tri["events"]) if tri["relevant"] else set()
            res["by_form"][ev["form"]]["filings"] += 1
            res["by_form"][ev["form"]]["model"] += tri["by"].startswith("model")
            res["by_form"][ev["form"]]["relevant"] += bool(tri["relevant"])
            for e in ev_types:
                res["events"][e] += 1
            res["urgency"][ev["urgency"]] += 1
            for g in ground_truth(ev, base_acc):
                res["gt"][g]["n"] += 1
                hit = bool(ev_types & DETECT[g])
                res["gt"][g]["hit"] += hit
                if g == "tender_amendment":
                    for e in ev_types or {"(irrelevant)"}:
                        res["tender_types"][e] += 1
                if not hit:
                    res["gt"][g]["misses"].append({"deal": d["deal_id"], "form": ev["form"], "filed": ev["filing_date"], "url": ev["url"],
                                                   "triage": "relevant: " + ", ".join(tri["events"]) if tri["relevant"] else "irrelevant",
                                                   "summary": tri["summary"]})
            if irrelevant_by_metadata(ev):
                res["fa"]["n"] += 1
                if tri["relevant"]:
                    res["fa"]["alarms"] += 1
                    res["fa"]["examples"].append({"deal": d["deal_id"], "filed": ev["filing_date"], "events": tri["events"], "summary": tri["summary"],
                                                  "urgency": ev["urgency"], "url": ev["url"]})
            elif tri["by"].startswith("rule: form type"):
                res["rule_irrelevant"]["n"] += 1
            for n, f in ((ev.get("update") or {}).get("fields") or {}).items():
                if f["status"] in ("pass", "fail") and not any(x.startswith("missing") for x in f.get("reasons") or []):
                    res["cite"]["update"][f["status"]] += 1
                    if f["status"] == "fail":
                        res["fails"].append({"deal": d["deal_id"], "form": ev["form"], "filed": ev["filing_date"], "field": n,
                                             "value": f["value"], "reasons": f["reasons"], "quote": f["quote"]})
            for n, f in (ev.get("card") or {}).items():
                if f["status"] in ("pass", "fail"):
                    res["cite"]["card"][f["status"]] += 1
            if ev.get("card"):
                res["stage0"].append({"deal": d["deal_id"], "form": ev["form"], "filed": ev["filing_date"],
                                      "card": {n: (f["status"], f["value"]) for n, f in ev["card"].items()}})
            if (ev.get("stage_change") or {}).get("kept_from_card"):
                res["stage0"].append({"deal": d["deal_id"], "kept_from_card": ev["stage_change"]["kept_from_card"]})
            if tri.get("evidence"):
                res["cite"]["evidence"]["valid" if tri.get("evidence_valid") else "invalid"] += 1
            if ev.get("note"):
                res["notes"][ev["note"]["gate"]] += 1
        t = d["totals"]
        res["cost"][d["deal_id"]] = {"filings": t["filings"], "to_model": t["to_model"], "relevant": t["relevant"], "cost_usd": t["cost_usd"],
                                     "by_step": t["by_step"], "base_cost_usd": t["base_cost_usd"], "llm_seconds": t["llm_seconds"],
                                     "wall_seconds": d["wall_seconds"], "complete": d["complete"]}
        res["deals"].append(d["deal_id"])
    return res


def _pct(a: int, b: int) -> str:
    return f"{a / b:.0%} ({a}/{b})" if b else "n/a (0)"


def hidden_deals() -> set[str]:
    """The five deals of the blind hand spot check: their details stay out of the reports until it is filled in."""
    tmpl = ROOT / "eval" / "spotcheck_template.csv"
    done = ROOT / "eval" / "spotcheck_lorenz.csv"
    ids = {r["deal_id"] for r in csv.DictReader(open(tmpl))} if tmpl.exists() else set()
    if done.exists():
        filled = [r for r in csv.DictReader(open(done)) if any(v.strip() for k, v in r.items() if k not in ("deal_id", "company", "notes"))]
        if len(filled) == len(ids):
            return set()
    return ids


def _hide(r: dict, hide: set[str]) -> int:
    n = 0
    for g in GT_TYPES:
        keep = [m for m in r["gt"][g]["misses"] if m["deal"] not in hide]
        n += len(r["gt"][g]["misses"]) - len(keep)
        r["gt"][g]["misses"] = keep
    for key in ("fails", "stage0"):
        keep = [m for m in r[key] if m["deal"] not in hide]
        n += len(r[key]) - len(keep)
        r[key] = keep
    keep = [m for m in r["fa"]["examples"] if m["deal"] not in hide]
    n += len(r["fa"]["examples"]) - len(keep)
    r["fa"]["examples"] = keep
    return n


def report() -> None:
    r = analyse()
    hide = hidden_deals()
    n_hidden = _hide(r, hide)
    r["hidden_deals"], r["hidden_items"] = sorted(hide), n_hidden
    c = r["cost"]
    n_f = sum(x["filings"] for x in c.values()); n_m = sum(x["to_model"] for x in c.values()); cost = sum(x["cost_usd"] for x in c.values())
    steps = defaultdict(lambda: [0, 0.0])
    for x in c.values():
        for k, v in x["by_step"].items():
            steps[k][0] += v["calls"]; steps[k][1] += v["cost_usd"]
    L = [f"# Monitor backtest, pipeline {PIPELINE_VERSION} (held-out, run once)", "",
         f"{len(r['deals'])} closed held-out deals, every filing under the target's CIK from the announcement to the completion 8-K: "
         f"{n_f} filings, {n_m} read by the model (claude-haiku-5-5 triage), the rest skipped by form rules. Ground truth from EDGAR "
         "metadata only (definitions in `eval/monitor_backtest.py`, fixed before the run); the triage never saw the item numbers. "
         "Nothing was changed after the run.", "",
         "## Detection by event type", "", "| Event (ground truth) | Filings | Detected | Rate |", "|---|---:|---:|---:|"]
    for g in GT_TYPES:
        x = r["gt"][g]
        L.append(f"| {g.replace('_', ' ')} | {x['n']} | {x['hit']} | {_pct(x['hit'], x['n'])} |")
    allg = sum(r["gt"][g]["n"] for g in GT_TYPES); allh = sum(r["gt"][g]["hit"] for g in GT_TYPES)
    L += [f"| **all** | {allg} | {allh} | {_pct(allh, allg)} |", "",
          "Tender amendments (SC TO-T/A) by the event type the triage gave: " +
          ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in r["tender_types"].most_common()) + ".", "",
          "## False alarms on irrelevant filings", "",
          f"- Earnings 8-Ks (items 2.02 and 9.01 only), read by the model: {_pct(r['fa']['alarms'], r['fa']['n'])} marked relevant.",
          f"- Forms skipped by rule (Form 4, 144, S-8 POS, 10-Q, 10-K, 13G, ...): {r['rule_irrelevant']['n']} filings, none marked relevant "
          "(by construction).", "",
          "## Citation validity", "",
          f"- Update fields with a value: {_pct(r['cite']['update']['pass'], r['cite']['update']['pass'] + r['cite']['update']['fail'])} verified.",
          f"- Preliminary-card fields: {_pct(r['cite']['card']['pass'], r['cite']['card']['pass'] + r['cite']['card']['fail'])} verified.",
          f"- Triage evidence excerpts found verbatim in the filing text: {_pct(r['cite']['evidence']['valid'], sum(r['cite']['evidence'].values()))}.",
          f"- Notes (Sonnet): " + ", ".join(f"{k} {v}" for k, v in r["notes"].most_common()) + ".", "",
          "## Cost", "",
          f"Monitor LLM spend ${cost:.2f} in total: ${cost / len(c):.3f} per deal, ${cost / n_f:.4f} per filing, ${cost / n_m:.4f} per filing "
          "read by the model. By step: " + "; ".join(f"{k} {v[0]} calls ${v[1]:.3f}" for k, v in steps.items()) +
          f". The base runs came from the response cache (their original calls cost ${sum(x['base_cost_usd'] for x in c.values()):.2f}).", "",
          "| Deal | Filings | Read by model | Relevant | Monitor cost | LLM seconds |", "|---|---:|---:|---:|---:|---:|"]
    for k, x in c.items():
        L.append(f"| {k} | {x['filings']} | {x['to_model']} | {x['relevant']} | ${x['cost_usd']:.4f} | {x['llm_seconds']:.0f} |")
    L += ["", "## Events and urgency", "", "Event types the triage gave: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in r["events"].most_common()) + ".",
          "Urgency: " + ", ".join(f"{k} {v}" for k, v in r["urgency"].most_common()) + ".", "",
          "## Stage 0 (preliminary cards)", ""]
    L += [f"- {s}" for s in r["stage0"]] or ["- none"]
    if hide:
        L += ["", f"Details of the five spot-check deals ({', '.join(sorted(hide))}) are left out of the lists below until the blind "
                  f"hand spot check is in ({n_hidden} items); their counts are in every number above."]
    L += ["", "## Misses", ""]
    for g in GT_TYPES:
        for m in r["gt"][g]["misses"]:
            L.append(f"- {g}: {m['deal']} {m['form']} {m['filed']} ({m['triage']}): {m['summary'][:200]}")
    L += ["", "## False alarms", ""] + [f"- {x['deal']} {x['filed']} ({', '.join(x['events'])}, {x['urgency']}): {x['summary'][:200]}"
                                         for x in r["fa"]["examples"]]
    L += ["", "## Update fields that failed the verifier", ""] + [f"- {x['deal']} {x['form']} {x['filed']} {x['field']}: {'; '.join(x['reasons'])[:200]}"
                                                                  for x in r["fails"]]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT_JSON.write_text(json.dumps(r, indent=1, default=str))
    auto = REPORT.with_name(REPORT.name + "_numbers.md")
    auto.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\nwrote {auto} and {REPORT_JSON}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--estimate", action="store_true")
    ap.add_argument("--per-filing", type=float, default=0.0035)
    ap.add_argument("--per-note", type=float, default=0.012)
    ap.add_argument("--note-share", type=float, default=0.15)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--cap", type=float, default=6.0, help="USD this run may spend")
    ap.add_argument("--only")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.estimate:
        estimate(a.per_filing, a.per_note, a.note_share)
    if a.run:
        rows = deals()
        if a.only:
            rows = [r for r in rows if r["deal_id"] in a.only.split(",")]
        stop_at = llm.spent() + a.cap
        print(f"ledger ${llm.spent():.3f}; this run stops at ${stop_at:.3f}")
        with ThreadPoolExecutor(a.workers) as ex:
            list(ex.map(lambda r: run_one(r, stop_at), rows))
    if a.report:
        report()


if __name__ == "__main__":
    main()
