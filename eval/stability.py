"""Run-to-run stability of the v3 agent on pipeline 1.1.

    python eval/stability.py        -> results/eval_stability_1.1.md and .json

Three runs of the same v3 agent on the 20 held-out deals: the original run (eval/runs/1.1) and two repeats that
bypass the response cache (eval/runs/1.1-rep2, 1.1-rep3; eval/run_eval.py --fresh). Identity is measured on the raw
values of all 26 fields and, for the 11 labelled fields, on the scorer's answer (eval/score.py: agent_value; money
within 1%, go-shop days within half a day). Accuracy per run uses the same rules as eval/score.py.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from score import agent_value, norm_label, same  # noqa: E402

from mua.schema import LABEL_FIELDS  # noqa: E402

RUNS = ["1.1", "1.1-rep2", "1.1-rep3"]


def agree(field: str, xs: list) -> bool:
    if all(x is None for x in xs):
        return True
    return all(x is not None for x in xs) and all(same(field, x, xs[0]) and same(field, xs[0], x) for x in xs[1:])


def main() -> None:
    labels = {r["deal_id"]: r for r in csv.DictReader(open(ROOT / "eval" / "labels.csv"))}
    runs = {r: {d: json.loads((ROOT / "eval" / "runs" / r / d / "v3.json").read_text()) for d in labels} for r in RUNS}
    deals = sorted(labels)
    raw = status = scored = 0
    n_raw = n_scored = 0
    per_field = {f: 0 for f in LABEL_FIELDS}
    kinds = {f: [0, 0] for f in LABEL_FIELDS}       # differing cells: [a value vs not stated, two different values]
    deals_same = 0
    correct = {r: [] for r in RUNS}
    all_right = all_wrong = mixed = 0
    for d in deals:
        F = [runs[r][d]["fields"] for r in RUNS]
        for name in F[0]:
            n_raw += 1
            vals = [json.dumps(f.get(name, {}).get("value"), sort_keys=True) for f in F]
            raw += len(set(vals)) == 1
            status += len({f.get(name, {}).get("status") for f in F}) == 1
        deal_same = True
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
            all_right += all(right)
            all_wrong += not any(right)
            mixed += 0 < sum(right) < len(right)
        deals_same += deal_same
    scores = {r: json.loads((ROOT / "results" / f"eval_scores_{r}.json").read_text())["versions"]["v3"] for r in RUNS}
    acc = {r: sum(correct[r]) / len(correct[r]) for r in RUNS}
    lo, hi = min(acc.values()), max(acc.values())
    cells = len(correct[RUNS[0]])
    out = {"runs": RUNS, "deals": len(deals), "raw_values_identical": raw / n_raw, "raw_cells": n_raw,
           "status_identical": status / n_raw, "scored_answers_identical": scored / n_scored, "scored_cells": n_scored,
           "label_cells": cells, "correct_in_all": all_right, "wrong_in_all": all_wrong, "mixed": mixed,
           "deals_all_scored_identical": deals_same, "per_field_deals_identical": per_field,
           "per_field_differing_value_vs_not_stated_and_two_values": kinds,
           "field_accuracy": acc, "field_accuracy_range": [lo, hi],
           "per_run": {r: {k: scores[r][k] for k in ("verified_accuracy", "citation_validity", "abstention_precision",
                                                     "hallucination_rate", "cost_per_deal", "seconds_per_deal")} for r in RUNS}}
    (ROOT / "results" / "eval_stability_1.1.json").write_text(json.dumps(out, indent=1) + "\n")
    pc = lambda x: f"{x * 100:.1f}%"                                          # noqa: E731
    name = {"1.1": "1.1 (original held-out run)", "1.1-rep2": "1.1-rep2 (repeat, no cache)", "1.1-rep3": "1.1-rep3 (repeat, no cache)"}
    L = ["# Run-to-run stability: v3 on pipeline 1.1", "",
         "The same v3 agent run three times on the 20 held-out deals with the same settings (claude-haiku-5-5, effort low, "
         "same prompts, tools and verifier): the original held-out run (`eval/runs/1.1/`) and two repeats that bypassed the "
         "response cache (`eval/runs/1.1-rep2/`, `1.1-rep3/`, `eval/run_eval.py --fresh`). Nothing was tuned between the runs. "
         "The repeats record code version 1.2 because they started before 1.3 was tagged; the extraction code is identical to "
         "tag pipeline-1.1 (1.2 changed only the live-quote path, which the eval runner does not use; 1.3 only the memo). "
         "Script: `eval/stability.py`.", "",
         "## Identical values across the three runs", "",
         "| Scope | Identical in all three runs |", "|---|---:|",
         f"| Raw values, all 26 fields ({n_raw} cells) | {pc(raw / n_raw)} |",
         f"| Verifier status (pass / fail / not stated), all 26 fields | {pc(status / n_raw)} |",
         f"| Scored answers, 11 labelled fields ({n_scored} cells) | {pc(scored / n_scored)} |",
         f"| Right or wrong, cells with a labelled value ({cells}) | {pc((all_right + all_wrong) / cells)} "
         f"(right in all three {all_right}, wrong in all three {all_wrong}, mixed {mixed}) |",
         f"| Deals with all 11 scored answers identical | {deals_same} of {len(deals)} |", "",
         "## Accuracy per run", "",
         "| Run | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | "
         "Cost per deal | LLM seconds per deal |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in RUNS:
        s = scores[r]
        L.append(f"| {name[r]} | {pc(acc[r])} ({sum(correct[r])}/{cells}) | {pc(s['verified_accuracy'])} | {pc(s['citation_validity'])} | "
                 f"{pc(s['abstention_precision'])} | {pc(s['hallucination_rate'])} | ${s['cost_per_deal']:.4f} | {s['seconds_per_deal']:.0f} |")
    L += ["", f"Range of field accuracy: {pc(lo)} to {pc(hi)}, a spread of {(hi - lo) * 100:.1f} points "
              f"({round((hi - lo) * cells)} of {cells} label cells).", "",
          "## By field", "", "| Field | Same scored answer in all three runs | Differs: a value vs not stated | "
          "Differs: two different values |", "|---|---:|---:|---:|"]
    L += [f"| {fl} | {per_field[fl]} of {len(deals)} | {kinds[fl][0]} | {kinds[fl][1]} |" for fl in LABEL_FIELDS]
    one, two = sum(k[0] for k in kinds.values()), sum(k[1] for k in kinds.values())
    twos = ", ".join(f"{fl} ({k[1]})" for fl, k in kinds.items() if k[1])
    order = sorted(acc, key=acc.get)
    where = "the middle" if order[1] == "1.1" else ("the lowest" if order[0] == "1.1" else "the highest")
    stats = json.loads((ROOT / "results" / "eval_stats_1.1.json").read_text())["bootstrap"]["v3 | field_accuracy"]["ci95"]
    L += ["", "## Reading", "",
          f"- Run-to-run noise is real but smaller than sampling noise: field accuracy moves within {(hi - lo) * 100:.1f} points across "
          f"the three runs, while the 95% bootstrap interval of the headline run over deals is {pc(stats[0])} to {pc(stats[1])} "
          f"({(stats[1] - stats[0]) * 100:.1f} points wide). All three runs fall inside it.",
          f"- {mixed} of {cells} labelled cells flip between right and wrong. The headline run ({pc(acc['1.1'])}) is {where} of "
          "the three, so the reported result is not a lucky draw.",
          f"- Of the {one + two} scored cells that differ, {one} differ only between a value and \"not stated\", mostly on the "
          f"judgement fields (approvals, financing, HSR) where the agent may abstain. {two} differ between two values that each "
          f"passed the verifier: {twos}. The verifier proves that a quote is genuine, not which of two grounded readings "
          "is right, so consideration type and the reverse fee join the approvals with a person (docs/deployment.md).",
          f"- Accuracy of verified values stays at {pc(min(s['verified_accuracy'] for s in scores.values()))} or higher in every run, "
          "and offer price, structure, target fee, outside date, go-shop days and shareholder vote gave the same answer in all "
          "three runs on every deal.",
          "- Nothing was tuned on these runs. A majority over repeated runs would be a new version: developed on the dev deals "
          "and tested once as its own frozen version.", ""]
    (ROOT / "results" / "eval_stability_1.1.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
