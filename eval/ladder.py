"""The agent ladder on pipeline 1.1: criteria in rows, extraction versions in columns.

    python eval/ladder.py        -> results/eval_ladder_1.1.md and .json

Reads only finished results, no LLM call: the original held-out run (results/eval_scores_1.1.json, intervals from
results/eval_stats_1.1.json) is the primary result in every row; the range over three runs comes from
results/eval_stability_1.1.json (eval/stability.py); the Sonnet column is the pre-registered model ablation
(results/eval_ablation_sonnet_1.1.json), run once, so it has no range.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
COLS = ["v0", "v1", "v2", "v3", "v3-sonnet"]
HEAD = {"v0": "v0 model alone", "v1": "v1 long context", "v2": "v2 retrieval", "v3": "v3 agent (Haiku)",
        "v3-sonnet": "v3 agent (Sonnet, ablation)"}
METRICS = [("verified_accuracy", "Verified values right"), ("citation_validity", "Citation validity"),
           ("abstention_precision", "Abstention precision"), ("hallucination_rate", "Hallucination rate")]


def main() -> None:
    sc = json.loads((R / "eval_scores_1.1.json").read_text())["versions"]
    boot = json.loads((R / "eval_stats_1.1.json").read_text())["bootstrap"]
    stab = json.loads((R / "eval_stability_1.1.json").read_text())["versions"]
    abl = json.loads((R / "eval_ablation_sonnet_1.1.json").read_text())
    data = {v: dict(sc[v]) for v in COLS[:4]}
    data["v3-sonnet"] = dict(abl["sonnet_v3"])
    for v in COLS[:4]:
        b = boot.get(f"{v} | field_accuracy")
        data[v]["field_accuracy_ci95"] = b["ci95"] if b else None
        s = stab[v]
        data[v]["range_3_runs"] = {"min": s["min"], "median": s["median"], "max": s["max"], "points": s["range"] * 100}
    data["v3-sonnet"]["field_accuracy_ci95"] = abl["bootstrap"]["sonnet | field_accuracy"]["ci95"]
    data["v3-sonnet"]["range_3_runs"] = None
    (R / "eval_ladder_1.1.json").write_text(json.dumps({"primary_run": "1.1", "columns": COLS, "values": data}, indent=1) + "\n")

    pc = lambda x: "n/a" if x is None else f"{x * 100:.1f}%"                 # noqa: E731
    row = lambda name, cells: f"| {name} | " + " | ".join(cells) + " |"         # noqa: E731
    acc = [f"**{pc(data[v]['field_accuracy'])}** [{data[v]['field_accuracy_ci95'][0] * 100:.1f}, "
           f"{data[v]['field_accuracy_ci95'][1] * 100:.1f}]" for v in COLS]
    rng = [("n/a (one run)" if data[v]["range_3_runs"] is None else
            f"{pc(data[v]['range_3_runs']['min'])} to {pc(data[v]['range_3_runs']['max'])} "
            f"({data[v]['range_3_runs']['points']:.1f} points)") for v in COLS]
    L = ["# Agent ladder: pipeline 1.1 on the 20 held-out deals", "",
         "Criteria in rows, extraction versions in columns. Every row except the range is the original held-out run "
         "(`eval/runs/1.1/`), the reported primary result; 95% intervals from 10,000 deal-level bootstrap draws "
         "(`results/eval_stats_1.1.md`). The range comes from that run plus two repeats without the response cache "
         "(`results/eval_stability_1.1.md`) and measures spread only. The Sonnet column is the pre-registered model "
         "ablation of v3 (`results/eval_ablation_sonnet_1.1.md`), run once. claude-haiku-5-5 at effort low unless noted; "
         f"{data['v3']['n_fields']} label cells with a value, {data['v3']['n_label_absent']} labelled \"not stated\" or "
         "\"none\". Script: `eval/ladder.py`.", "",
         "| Criterion | " + " | ".join(HEAD[v] for v in COLS) + " |", "|---|" + "---:|" * len(COLS),
         row("Field accuracy (primary run) [95% CI]", acc),
         row("Range of field accuracy over 3 runs", rng)]
    for k, name in METRICS:
        L.append(row(name, [pc(data[v].get(k)) for v in COLS]))
    L.append(row("Cost per deal", [f"${data[v]['cost_per_deal']:.4f}" for v in COLS]))
    L.append(row("LLM seconds per deal", [f"{data[v]['seconds_per_deal']:.0f}" for v in COLS]))
    sens = json.loads((R / "eval_stability_1.1.json").read_text())["sensitivity_without_E19"]
    fa, mc = sens["field_accuracy"], sens["mcnemar_v3_vs_v1_original"]
    runs = ["1.1", "1.1-rep2", "1.1-rep3"]
    rec = [r.split("-")[-1] for r in runs[1:] if "E19" in sens["v1_output_cap_hit"][r]]
    data["sensitivity_without_E19"] = sens
    (R / "eval_ladder_1.1.json").write_text(json.dumps({"primary_run": "1.1", "columns": COLS, "values": data}, indent=1) + "\n")
    L += ["", f"**Sensitivity without E19** (19 deals; original, rep2, rep3): v1 " +
          ", ".join(pc(fa["v1"][r]) for r in runs) + "; v3 " + ", ".join(pc(fa["v3"][r]) for r in runs) +
          f". McNemar v3 vs v1 on the original run without E19: {mc['first_right_second_wrong']} against "
          f"{mc['first_wrong_second_right']}, p = {mc['p_exact']:.2f}. v1's 0% on E19 in the original run came from its "
          f"{sens['v1_output_cap']:,}-token output limit (the JSON was cut off at about 378,000 input tokens); I left the limit "
          "unchanged because it was set before the labels existed. "
          + (f"The truncation recurred in {' and '.join(rec)}." if rec else "The truncation did not recur in rep2 or rep3.")
          + " Details: `results/eval_stability_1.1.md`."]
    L += ["", "n/a: the criterion does not apply. v0 returns no verified value, so the accuracy of verified values is "
          "undefined; the Sonnet ablation ran once, so it has no range.", "",
          "**Definitions** (`eval/score.py`). Field accuracy: share of label cells with a value that the version got right "
          "(money within 1%, same date, same go-shop days, categories exact). Verified values right: the same, counted only "
          "over values that passed the verifier. Citation validity: share of given values whose quote is verbatim in the cited "
          "section. Abstention precision: share of the version's \"not stated\" answers that the label confirms. Hallucination "
          "rate: share of cells labelled \"not stated\" or \"none\" where the version gave a value. Cost and LLM seconds per "
          "deal: the extraction calls of the run (the original run's figures as recorded when each call was first made).", ""]
    (R / "eval_ladder_1.1.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
