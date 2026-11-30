"""Run-to-run stability of every ladder version (v0, v1, v2, v3) on pipeline 1.1.

    python eval/stability.py        -> results/eval_stability_1.1.md and .json

Three runs of each extraction version on the 20 held-out deals with the same settings: the original run
(eval/runs/1.1, the reported primary result) and two repeats that bypass the response cache (eval/runs/1.1-rep2,
1.1-rep3; eval/run_eval.py --fresh). The repeats measure spread only. Identity is measured on the raw values of all 26
fields and, for the 11 labelled fields, on the scorer's answer (eval/score.py: agent_value; money within 1%, go-shop
days within half a day). Accuracy per run uses the same rules as eval/score.py.
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from score import agent_value, norm_label, same  # noqa: E402
from stats import cells as stat_cells, mcnemar  # noqa: E402

from mua.schema import LABEL_FIELDS  # noqa: E402

RUNS = ["1.1", "1.1-rep2", "1.1-rep3"]
VERSIONS = ["v0", "v1", "v2", "v3"]
NAMES = {"v0": "v0 model alone", "v1": "v1 long context", "v2": "v2 retrieval", "v3": "v3 agent"}
OUTPUT_CAP = {"v0": 6000, "v1": 8000, "v2": 8000}     # max_tokens of the single call (mua/extract.py); v3 makes many calls
RUN_NAME = {"1.1": "original", "1.1-rep2": "rep2", "1.1-rep3": "rep3"}
DROP = "E19"                                          # sensitivity: v1's reply hit its output cap on E19 in the original run


def agree(field: str, xs: list) -> bool:
    if all(x is None for x in xs):
        return True
    return all(x is not None for x in xs) and all(same(field, x, xs[0]) and same(field, xs[0], x) for x in xs[1:])


def why_low(v: str, rec: dict) -> str:
    """A short, mechanical reason for a deal's low score, from the run record."""
    s, u = rec["summary"], rec["usage"]
    cap = OUTPUT_CAP.get(v)
    if s["given"] == 0 and cap and (u.get("output_tokens") or 0) >= cap:
        return (f"reply cut off at the {cap:,}-token output cap at {u.get('input_tokens', 0):,} input tokens; no field "
                "could be read")
    if rec.get("error"):
        return f"no usable reply: {rec['error']}"
    if s["given"] == 0:
        return "every field returned as not stated"
    return f"{s['pass']} values passed, {s['fail']} failed, {s['not_stated']} not stated"


def capped(v: str, run: str, deals: list[str]) -> list[str]:
    """Deals where the single extraction call used the whole output cap (the reply was cut off)."""
    out = []
    for d in deals:
        u = json.loads((ROOT / "eval" / "runs" / run / d / f"{v}.json").read_text())["usage"]
        if (u.get("output_tokens") or 0) >= OUTPUT_CAP[v]:
            out.append(d)
    return out


def sensitivity(res: dict, labels: dict, deals: list[str]) -> dict:
    """v1 and v3 without E19, per run, and McNemar v3 vs v1 on the original run without E19."""
    keep = [d for d in deals if d != DROP]
    acc = {}
    for v in ("v1", "v3"):
        acc[v] = {}
        for r in RUNS:
            pd_ = res[v]["per_deal_cells"][r]
            n = sum(len(pd_[d]) for d in keep)
            acc[v][r] = sum(sum(pd_[d]) for d in keep) / n
    per = {v: stat_cells(ROOT / "eval" / "runs" / "1.1", labels, v) for v in ("v1", "v3")}
    return {"dropped": DROP, "deals": len(keep), "field_accuracy": acc,
            "mcnemar_v3_vs_v1_original": mcnemar(per["v3"], per["v1"], keep),
            "mcnemar_v3_vs_v1_original_all_deals": mcnemar(per["v3"], per["v1"], deals),
            "v1_output_cap_hit": {r: capped("v1", r, deals) for r in RUNS},
            "v1_output_cap": OUTPUT_CAP["v1"]}


def analyse(v: str, labels: dict, deals: list[str]) -> dict:
    runs = {r: {d: json.loads((ROOT / "eval" / "runs" / r / d / f"{v}.json").read_text()) for d in deals} for r in RUNS}
    raw = status = scored = n_raw = n_scored = deals_same = all_right = all_wrong = mixed = 0
    per_field = {f: 0 for f in LABEL_FIELDS}
    kinds = {f: [0, 0] for f in LABEL_FIELDS}       # differing cells: [a value vs not stated, two different values]
    correct = {r: [] for r in RUNS}
    per_deal = {r: {} for r in RUNS}
    per_deal_cells = {r: {} for r in RUNS}
    for d in deals:
        F = [runs[r][d]["fields"] or {} for r in RUNS]
        for name in set().union(*F):
            n_raw += 1
            vals = [json.dumps((f.get(name) or {}).get("value"), sort_keys=True) for f in F]
            raw += len(set(vals)) == 1
            status += len({(f.get(name) or {}).get("status") for f in F}) == 1
        deal_same = True
        hits = {r: [] for r in RUNS}
        for fl in LABEL_FIELDS:
            ans = [agent_value(fl, f) for f in F]
            ok = agree(fl, ans)
            n_scored += 1
            scored += ok
            per_field[fl] += ok
            deal_same &= ok
            if not ok:
                given = [a for a in ans if a is not None]
                kinds[fl][int(not agree(fl, given))] += 1
            L = norm_label(fl, labels[d].get(fl, ""))
            if L is None or not L[0]:
                continue
            right = [same(fl, a, L[1]) for a in ans]
            for r, x in zip(RUNS, right):
                correct[r].append(x)
                hits[r].append(x)
            all_right += all(right)
            all_wrong += not any(right)
            mixed += 0 < sum(right) < len(right)
        for r in RUNS:
            per_deal[r][d] = sum(hits[r]) / len(hits[r]) if hits[r] else None
            per_deal_cells[r][d] = hits[r]
        deals_same += deal_same
    acc = {r: sum(correct[r]) / len(correct[r]) for r in RUNS}
    worst = {}
    for r in RUNS:
        d = min((x for x in deals if per_deal[r][x] is not None), key=lambda x: per_deal[r][x])
        worst[r] = {"deal": d, "company": runs[r][d]["company"], "accuracy": per_deal[r][d], "why": why_low(v, runs[r][d])}
    usage = {r: {"cost_per_deal": sum(runs[r][d]["usage"]["cost_usd"] for d in deals) / len(deals),
                 "seconds_per_deal": sum(runs[r][d]["usage"]["llm_seconds"] for d in deals) / len(deals),
                 "cache_hits": sum(int(runs[r][d]["usage"].get("cached_calls", 0) or 0) for d in deals)} for r in RUNS}
    vals = list(acc.values())
    return {"field_accuracy": acc, "min": min(vals), "median": statistics.median(vals), "max": max(vals),
            "range": max(vals) - min(vals), "label_cells": len(correct[RUNS[0]]), "correct": {r: sum(correct[r]) for r in RUNS},
            "correct_in_all": all_right, "wrong_in_all": all_wrong, "flip": mixed,
            "raw_values_identical": raw / n_raw, "raw_cells": n_raw, "status_identical": status / n_raw,
            "scored_answers_identical": scored / n_scored, "scored_cells": n_scored, "deals_all_scored_identical": deals_same,
            "per_field_deals_identical": per_field, "per_field_differing_value_vs_not_stated_and_two_values": kinds,
            "per_deal_accuracy": per_deal, "per_deal_cells": per_deal_cells, "worst_deal": worst, "usage": usage}


def main() -> None:
    labels = {r["deal_id"]: r for r in csv.DictReader(open(ROOT / "eval" / "labels.csv"))}
    deals = sorted(labels)
    res = {v: analyse(v, labels, deals) for v in VERSIONS}
    scores = {r: json.loads((ROOT / "results" / f"eval_scores_{r}.json").read_text())["versions"] for r in RUNS}
    for v in VERSIONS:
        res[v]["per_run_scores"] = {r: {k: scores[r][v][k] for k in ("field_accuracy", "verified_accuracy", "citation_validity",
                                                                     "abstention_precision", "hallucination_rate")} for r in RUNS}
    stats = json.loads((ROOT / "results" / "eval_stats_1.1.json").read_text())["bootstrap"]
    sens = sensitivity(res, labels, deals)
    out = {"runs": RUNS, "deals": len(deals), "primary_run": "1.1", "versions": res, "sensitivity_without_E19": sens}
    (ROOT / "results" / "eval_stability_1.1.json").write_text(json.dumps(out, indent=1) + "\n")

    pc = lambda x: "n/a" if x is None else f"{x * 100:.1f}%"                 # noqa: E731
    cells = res["v3"]["label_cells"]
    L = ["# Run-to-run stability: v0 to v3 on pipeline 1.1", "",
         "Each extraction version ran three times on the 20 held-out deals with the same settings (claude-haiku-5-5, effort "
         "low, same prompts, tools and verifier): the original held-out run (`eval/runs/1.1/`) and two repeats that bypassed "
         "the response cache (`eval/runs/1.1-rep2/`, `1.1-rep3/`, `eval/run_eval.py --fresh`). The original run stays the "
         "reported result (accuracy, intervals, McNemar tests in `results/eval_stats_1.1.md`); the repeats measure spread "
         "only, and nothing was tuned on them. The v3 repeats ran on 2026-11-25 (code version 1.2), the v0, v1 and v2 "
         "repeats on 2026-11-30 (code version 1.4); the extraction code is identical to tag pipeline-1.1 in both (later "
         "versions changed the live-quote path, the memo and the monitor). Script: `eval/stability.py`.", "",
         "## Field accuracy per run", "",
         f"Field accuracy on the {cells} label cells with a value; same rules as `eval/score.py`.", "",
         "| Version | Original | Rep2 | Rep3 | Min | Median | Max | Range | Cells that flip |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for v in VERSIONS:
        x = res[v]
        L.append(f"| {NAMES[v]} | " + " | ".join(f"{pc(x['field_accuracy'][r])} ({x['correct'][r]})" for r in RUNS) +
                 f" | {pc(x['min'])} | {pc(x['median'])} | {pc(x['max'])} | {x['range'] * 100:.1f} points | "
                 f"{x['flip']} of {x['label_cells']} |")
    L += ["", "A cell flips when it is right in one run and wrong in another.", "",
          "## Lowest per-deal accuracy in each run", "",
          "| Version | Run | Deal | Accuracy | Reason (from the run record) |", "|---|---|---|---:|---|"]
    for v in VERSIONS:
        for r in RUNS:
            w = res[v]["worst_deal"][r]
            L.append(f"| {NAMES[v]} | {RUN_NAME[r]} | {w['deal']} {w['company']} | {pc(w['accuracy'])} | {w['why']} |")
    mc, mc_all = sens["mcnemar_v3_vs_v1_original"], sens["mcnemar_v3_vs_v1_original_all_deals"]
    hit = sens["v1_output_cap_hit"]
    rec = [RUN_NAME[r] for r in RUNS[1:] if DROP in hit[r]]
    recur = (f"It recurred in {' and '.join(rec)}." if rec else "It did not recur: in rep2 and rep3 v1's reply on E19 stayed "
             "under the cap.")
    other = sorted({d for r in RUNS for d in hit[r] if d != DROP})
    L += ["", "## Sensitivity: v1 and v3 without E19", "",
          f"In the original run v1 scored 0% on E19 (Warner Bros. Discovery) because its single reply hit the "
          f"{sens['v1_output_cap']:,}-token output limit: the agreement and press release came to about 378,000 input tokens, "
          "and the JSON was cut off before any field could be parsed. I left the limit unchanged: it was set in the first "
          "prototype commit (bf10018, 2026-11-25 20:23), before the labels existed (eval/labels.csv, 21:20 the same day), and "
          "changing it now would be tuning on the test set. " + recur +
          (f" Other v1 replies that used the whole cap: {', '.join(other)}." if other else
           " No other v1 reply used the whole cap in any run."), "",
          "| Version | Original | Rep2 | Rep3 |", "|---|---:|---:|---:|"]
    for v in ("v1", "v3"):
        L.append(f"| {NAMES[v]}, 19 deals without E19 | " + " | ".join(pc(sens["field_accuracy"][v][r]) for r in RUNS) + " |")
    L += ["", f"McNemar v3 vs v1 on the original run without E19 ({mc['cells']} label cells): v3 right and v1 wrong "
          f"{mc['first_right_second_wrong']}, v1 right and v3 wrong {mc['first_wrong_second_right']}, exact p = {mc['p_exact']:.2f} "
          f"(all 20 deals: {mc_all['first_right_second_wrong']} against {mc_all['first_wrong_second_right']}, p = "
          f"{mc_all['p_exact']:.2f}). This is a sensitivity check; the reported result stays the original run on all 20 deals.",
          "", "## Cost and LLM seconds per deal", "",
          "| Version | Cost per deal (original, rep2, rep3) | LLM seconds per deal (original, rep2, rep3) |", "|---|---|---|"]
    for v in VERSIONS:
        u = res[v]["usage"]
        L.append(f"| {NAMES[v]} | " + ", ".join(f"${u[r]['cost_per_deal']:.4f}" for r in RUNS) + " | " +
                 ", ".join(f"{u[r]['seconds_per_deal']:.0f}" for r in RUNS) + " |")
    L += ["", "The original run's figures are those recorded when each call was first made: its v0, v1 and v2 replies came "
          "from the response cache of the 1.0 run (same prompts; 1.1 only re-checked them with the calibrated verifier). The "
          "repeats made every call anew (no response cache hit). Their lower v1 and v2 cost comes from the API's prompt cache: "
          "rep2 and rep3 ran at the same time with identical prompts, so one often read the long prompt from the other's "
          "cache, which is billed at a fraction of the input price. The prompt cache does not change the reply; the original "
          "run's cost is the reference for a single run.", "",
          "## Other metrics per run", "",
          "| Version | Run | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate |",
          "|---|---|---:|---:|---:|---:|"]
    for v in VERSIONS:
        for r in RUNS:
            s = res[v]["per_run_scores"][r]
            L.append(f"| {NAMES[v]} | {RUN_NAME[r]} | {pc(s['verified_accuracy'])} | {pc(s['citation_validity'])} | "
                     f"{pc(s['abstention_precision'])} | {pc(s['hallucination_rate'])} |")
    L += ["", "## Identical values across the three runs", "",
          "| Scope | " + " | ".join(NAMES[v] for v in VERSIONS) + " |", "|---|" + "---:|" * len(VERSIONS),
          "| Raw values, all 26 fields | " + " | ".join(pc(res[v]["raw_values_identical"]) for v in VERSIONS) + " |",
          "| Verifier status (pass, fail, not stated), all 26 fields | " + " | ".join(pc(res[v]["status_identical"]) for v in VERSIONS) + " |",
          "| Scored answers, 11 labelled fields (220 cells) | " + " | ".join(pc(res[v]["scored_answers_identical"]) for v in VERSIONS) + " |",
          f"| Right in all three, of {cells} | " + " | ".join(str(res[v]["correct_in_all"]) for v in VERSIONS) + " |",
          f"| Wrong in all three, of {cells} | " + " | ".join(str(res[v]["wrong_in_all"]) for v in VERSIONS) + " |",
          "| Deals with all 11 scored answers identical | " + " | ".join(f"{res[v]['deals_all_scored_identical']} of {len(deals)}" for v in VERSIONS) + " |",
          "", "## By field: deals with the same scored answer in all three runs", "",
          "| Field | " + " | ".join(NAMES[v] for v in VERSIONS) + " |", "|---|" + "---:|" * len(VERSIONS)]
    L += [f"| {fl} | " + " | ".join(str(res[v]["per_field_deals_identical"][fl]) for v in VERSIONS) + " |" for fl in LABEL_FIELDS]
    k3 = res["v3"]["per_field_differing_value_vs_not_stated_and_two_values"]
    one, two = sum(k[0] for k in k3.values()), sum(k[1] for k in k3.values())
    twos = ", ".join(f"{fl} ({k[1]})" for fl, k in k3.items() if k[1])
    ci = stats["v3 | field_accuracy"]["ci95"]
    v1w = [res["v1"]["worst_deal"][r] for r in RUNS]
    v1w_txt = "; ".join(f"{RUN_NAME[r]} {w['deal']} {pc(w['accuracy'])} ({w['why']})" for r, w in zip(RUNS, v1w))
    order = sorted(VERSIONS, key=lambda v: res[v]["range"])
    holds = all(res["v0"]["field_accuracy"][r] < res["v2"]["field_accuracy"][r] < min(res["v1"]["field_accuracy"][r],
                                                                                    res["v3"]["field_accuracy"][r]) for r in RUNS)
    fa = sens["field_accuracy"]
    ahead = ["none", "one", "two", "all three"][sum(fa["v1"][r] > fa["v3"][r] for r in RUNS)]
    tok = lambda v, r, d: json.loads((ROOT / "eval" / "runs" / r / d / f"{v}.json").read_text())["usage"]["input_tokens"]  # noqa: E731
    caps = [(v, r, d) for v in ("v0", "v1", "v2") for r in RUNS for d in capped(v, r, deals)]
    L += ["", "## Reading", "",
          (f"- **The lower rungs hold in every run:** v0 below v2, v2 below both v1 and v3. " if holds else
           "- **The lower rungs do not hold in every run.** ") +
          f"v1 and v3 overlap: v1 runs from {pc(res['v1']['min'])} to {pc(res['v1']['max'])}, v3 from {pc(res['v3']['min'])} "
          f"to {pc(res['v3']['max'])}. The 95% bootstrap interval of v3's original run over deals is {pc(ci[0])} to {pc(ci[1])}.",
          f"- **v3's lead over v1 rests on E19.** Without E19, v1 scores {pc(fa['v1']['1.1'])} against v3's {pc(fa['v3']['1.1'])} "
          f"in the original run (McNemar p = {mc['p_exact']:.2f}), and v1 is ahead in {ahead} of the three runs. On accuracy the two "
          "are not distinguishable; what separates them is that v1's single call can fail on a whole deal, while v3's worst "
          "deal stays at " + pc(min(res['v3']['worst_deal'][r]['accuracy'] for r in RUNS)) + " in every run, plus v3's "
          "citation validity and cost.",
          "- **Truncation is a failure mode of the single-call versions, not of very long inputs only.** Replies that used the "
          "whole output cap: " + "; ".join(f"{v} {RUN_NAME[r]} {d} ({tok(v, r, d):,} input tokens)" for v, r, d in caps
                                            if v != "v0") + ". v3 reads the agreement in short passages over many turns and "
          "submits through a tool call, so no single reply has to carry the whole extraction; it never lost a deal in the "
          "three runs, though its loop has no guard against a reply cut off at its own 12,000-token cap.",
          f"- **Spread by version:** " + ", ".join(f"{v} {res[v]['range'] * 100:.1f} points" for v in VERSIONS) +
          f" (smallest {order[0]}, largest {order[-1]}).",
          f"- **v1's lowest deal per run:** {v1w_txt}.",
          f"- **v3 detail:** of the {one + two} scored v3 cells that differ, {one} differ only between a value and \"not "
          f"stated\"; {two} differ between two values that each passed the verifier: {twos}. The verifier proves that a quote "
          "is genuine, not which of two grounded readings is right, so those fields stay with a person (docs/deployment.md).",
          "- Nothing was tuned on these runs. A majority over repeated runs would be a new version: developed on the dev deals "
          "and tested once as its own frozen version.", ""]
    (ROOT / "results" / "eval_stability_1.1.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
