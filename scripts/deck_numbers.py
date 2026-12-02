"""Every number on my slide deck, recomputed from finished result files, with the formula for each derived figure.

    python scripts/deck_numbers.py        -> results/deck_numbers.json and results/deck_numbers.md

No model call and no new run: the script reads only these files and never writes to them.
  results/eval_ladder_1.1.json, eval_scores_1.1.json, eval_stats_1.1.json, eval_stability_1.1.json,
  eval_ablation_sonnet_1.1.json, eval_error_analysis_1.1.md, monitor_backtest_1.4.json, memos/PTC_2026-10-05.md

Every figure is computed at full precision from those files and rounded only for display. The comparison with the
deck rounds the computed value to the number of decimals the deck shows and calls it a match only if the two are
equal; nothing is adjusted to make a figure match.
"""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
VERS = ["v0", "v1", "v2", "v3"]
RUNS = ["1.1", "1.1-rep2", "1.1-rep3"]
FIELD_NAME = {"structure": "structure", "target_fee_usd_m": "target fee", "outside_date": "outside date",
              "shareholder_vote": "shareholder vote", "offer_price": "offer price", "go_shop_days": "go-shop",
              "reverse_fee_usd_m": "reverse fee", "consideration_type": "consideration type",
              "hsr_required": "HSR", "other_approvals": "other approvals", "financing_condition": "financing"}

# Impact inputs: assumptions from my hand review of five deals (eval/README.md, "Hand review"), not measurements.
HAND_SEARCH_MIN = 15.00      # search and read the passages, decide the value (about 15 minutes per deal)
HAND_CHAT_MIN = 5.00         # paste passages into an AI chat to clarify legal wording (about 5 minutes)
HAND_CHECK_MIN = 6.00        # double-check every value against the text (5 to 7 minutes, midpoint)
AGENT_REVIEW_MIN = 6.00      # review of the agent's values, assumed equal to the double-check by hand; not measured
RUN_WITH_MEMO_USD = 0.05     # day-one run per deal: extraction (reading) plus memo, rounded (docs/deployment.md, "about $0.05")
AUTO_FIELDS = ["structure", "target_fee_usd_m", "outside_date", "shareholder_vote", "offer_price"]  # filled automatically

# The values on my slide deck, as written there. Each key is a figure computed below.
DECK = {
    "acc.v0": "25.39", "acc.v1": "86.53", "acc.v2": "76.68", "acc.v3": "89.64", "acc.sonnet": "91.19",
    "acc.v3_minus_v1": "3.11",
    "range.v0.min": "25.39", "range.v0.max": "26.42", "range.v1.min": "86.53", "range.v1.max": "91.71",
    "range.v2.min": "72.02", "range.v2.max": "76.68", "range.v3.min": "89.12", "range.v3.max": "92.75",
    "verified.v1": "99.35", "verified.v2": "99.26", "verified.v3": "98.14", "verified.sonnet": "99.39",
    "cite.v1": "93.85", "cite.v2": "93.68", "cite.v3": "97.03", "cite.sonnet": "98.82",
    "abst.v0": "16.46", "abst.v1": "54.35", "abst.v2": "37.14", "abst.v3": "65.00", "abst.sonnet": "62.79",
    "halluc.v0": "0.00", "halluc.v1": "7.41", "halluc.v2": "3.70", "halluc.v3": "3.70", "halluc.sonnet": "0.00",
    "cents.v0": "0.09", "cents.v1": "10.40", "cents.v2": "0.65", "cents.v3": "2.04", "cents.sonnet": "19.87",
    "cents.v1_minus_v3": "8.36", "cost.sonnet_over_haiku": "9.76", "cost.sonnet_over_haiku_cents_rounded": "9.74",
    "cost.sonnet_over_haiku_about": "10",
    "verified.v3.right": "158", "verified.v3.n": "161",
    "sec.v0": "9.04", "sec.v1": "42.10", "sec.v2": "22.38", "sec.v3": "95.89", "sec.sonnet": "53.04",
    "ci.v0.lo": "13.76", "ci.v0.hi": "37.82", "ci.v1.lo": "75.51", "ci.v1.hi": "93.85",
    "ci.v2.lo": "71.65", "ci.v2.hi": "81.87", "ci.v3.lo": "85.94", "ci.v3.hi": "93.33",
    "ci.sonnet.lo": "87.50", "ci.sonnet.hi": "94.79",
    "noE19.v1.1.1": "91.26", "noE19.v1.1.1-rep2": "91.80", "noE19.v1.1.1-rep3": "89.07",
    "noE19.v3.1.1": "89.62", "noE19.v3.1.1-rep2": "89.07", "noE19.v3.1.1-rep3": "92.35",
    "pair.v3_v2.a": "31", "pair.v3_v2.b": "6", "pair.v3_v1.a": "14", "pair.v3_v1.b": "8",
    "pair.v3_v1_noE19.a": "5", "pair.v3_v1_noE19.b": "8", "pair.sonnet_haiku.a": "8", "pair.sonnet_haiku.b": "5",
    "field.structure": "100", "field.target_fee_usd_m": "100", "field.outside_date": "100",
    "field.shareholder_vote": "100", "field.offer_price": "89.47", "n.offer_price": "19",
    "field.go_shop_days": "100", "n.go_shop_days": "1", "field.reverse_fee_usd_m": "92.31",
    "n.reverse_fee_usd_m": "13", "field.consideration_type": "90.00", "field.hsr_required": "85.00",
    "field.other_approvals": "75.00", "field.financing_condition": "65.00",
    "miss.rank1": "10", "miss.rank2": "4", "miss.rank3": "3", "miss.rank4": "3", "miss.rank5": "1",
    "miss.total": "21", "miss.cells": "220",
    "mae.v0": "45.78", "mae.v1": "37.72", "mae.v2": "25.00", "mae.v3": "27.28", "mae.sonnet": "27.33",
    "mae.median_by_type": "34.22", "mae.stated": "37.54", "mae.stated_deals": "13", "mae.type_minus_v3": "6.94",
    "mon.filings": "1158", "mon.read": "479", "mon.hit": "76", "mon.events": "87", "mon.rate": "87.36",
    "mon.tender.hit": "47", "mon.tender.n": "51", "mon.closing.hit": "18", "mon.closing.n": "18",
    "mon.vote.hit": "9", "mon.vote.n": "14", "mon.amendment.hit": "2", "mon.amendment.n": "3",
    "mon.termination.hit": "0", "mon.termination.n": "1",
    "mon.cite.pass": "399", "mon.cite.n": "404", "mon.cite.rate": "98.76", "mon.fa.alarms": "2", "mon.fa.n": "12",
    "mon.cost": "2.30", "mon.deals": "18", "mon.cost_per_deal": "0.128",
    "mon.filings_median": "46.50", "mon.filings_max": "312", "mon.filings_min": "18",
    "imp.agent_llm_min": "1.60", "imp.agent_min": "7.60", "imp.saving_min": "18.40", "imp.saving_pct": "70.77",
    "imp.saving_hours_100": "30.67", "imp.review_breakeven_min": "24.40",
    "imp.bill_reading_cents": "2.04", "imp.bill_monitor_cents": "12.78", "imp.bill_dayone_cents": "5.00",
    "imp.bill_cents": "17.78", "imp.bill_100": "17.78",
    "auto5.right": "97", "auto5.n": "99", "auto5.rate": "97.98", "auto5.verified_wrong": "0",
    "labelrule.right": "183", "labelrule.n": "193", "labelrule.rate": "94.82",
    "ptc.spread": "4.59", "ptc.breakeven": "12.82",
}


def load(name: str) -> dict:
    return json.loads((R / name).read_text())


def main() -> None:
    lad = load("eval_ladder_1.1.json")["values"]
    sc = load("eval_scores_1.1.json")
    st = load("eval_stats_1.1.json")
    stab = load("eval_stability_1.1.json")
    abl = load("eval_ablation_sonnet_1.1.json")
    mon = load("monitor_backtest_1.4.json")
    err = (R / "eval_error_analysis_1.1.md").read_text()
    memo = (R / "memos" / "PTC_2026-10-05.md").read_text()

    figs: list[dict] = []

    def add(key, section, name, value, unit, formula, source):
        figs.append({"key": key, "section": section, "figure": name, "value": value, "unit": unit,
                     "formula": formula, "source": source, "deck": DECK.get(key)})

    # Ladder: original 1.1 run, criteria per version (the ladder table and its sources)
    col = {"v0": "v0", "v1": "v1", "v2": "v2", "v3": "v3", "sonnet": "v3-sonnet"}
    for k, c in col.items():
        assert abs(lad[c]["field_accuracy"] - (abl["sonnet_v3"] if k == "sonnet" else sc["versions"][k])["field_accuracy"]) < 1e-12
    S1 = "Ladder (original run 1.1)"
    for k, c in col.items():
        add(f"acc.{k}", S1, f"Terms read correctly, {k}", 100 * lad[c]["field_accuracy"], "%",
            "`right label cells / label cells with a value (193)`", f"eval_ladder_1.1.json values.{c}.field_accuracy")
    add("acc.v3_minus_v1", S1, "Terms read correctly, v3 minus v1",
        100 * (lad["v3"]["field_accuracy"] - lad["v1"]["field_accuracy"]), "points",
        "`acc(v3) - acc(v1)`", "eval_ladder_1.1.json")
    for k in VERS:
        r = stab["versions"][k]
        for end in ("min", "max"):
            add(f"range.{k}.{end}", S1, f"Range over 3 runs, {k} {end}", 100 * r[end], "%",
                f"`{end}(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)`", f"eval_stability_1.1.json versions.{k}.{end}")
            assert abs(lad[k]["range_3_runs"][end] - r[end]) < 1e-12
    for key, metric, label in [("verified", "verified_accuracy", "Verified values right"),
                               ("cite", "citation_validity", "Quotes that pass the check"),
                               ("abst", "abstention_precision", "Not-stated answers right"),
                               ("halluc", "hallucination_rate", "Values given where the label has none")]:
        for k, c in col.items():
            v = lad[c].get(metric)
            if v is None:
                continue
            add(f"{key}.{k}", S1, f"{label}, {k}", 100 * v, "%", f"`{metric}` (definitions in eval/score.py)",
                f"eval_ladder_1.1.json values.{c}.{metric}")
    for k, c in col.items():
        add(f"cents.{k}", S1, f"Cost per deal, {k}", 100 * lad[c]["cost_per_deal"], "US cents",
            "`100 * cost_per_deal (USD)`", f"eval_ladder_1.1.json values.{c}.cost_per_deal")
    add("cents.v1_minus_v3", S1, "Cost per deal, v1 minus v3", 100 * (lad["v1"]["cost_per_deal"] - lad["v3"]["cost_per_deal"]),
        "US cents", "`cents(v1) - cents(v3)`", "eval_ladder_1.1.json")
    add("cost.sonnet_over_haiku", S1, "Cost per deal, Sonnet over Haiku (v3)",
        lad["v3-sonnet"]["cost_per_deal"] / lad["v3"]["cost_per_deal"], "times",
        "`cost_per_deal(v3 Sonnet) / cost_per_deal(v3 Haiku)`", "eval_ladder_1.1.json")
    add("cost.sonnet_over_haiku_cents_rounded", S1, "Cost per deal, Sonnet over Haiku, from cents rounded first",
        round(100 * lad["v3-sonnet"]["cost_per_deal"], 2) / round(100 * lad["v3"]["cost_per_deal"], 2), "times",
        "`19.87 / 2.04` (each cost rounded to cents first)", "eval_ladder_1.1.json")
    add("cost.sonnet_over_haiku_about", S1, "Cost per deal, Sonnet over Haiku, as words (\"about ten times\")",
        lad["v3-sonnet"]["cost_per_deal"] / lad["v3"]["cost_per_deal"], "times",
        "unrounded ratio, compared at whole numbers", "eval_ladder_1.1.json")
    v3s = lad["v3"]
    cands = [n for n in range(1, v3s["n_fields"] + 1) if abs(v3s["verified_accuracy"] * n - round(v3s["verified_accuracy"] * n)) < 1e-9]
    assert len(cands) == 1, cands      # only one count of scored verified values up to 193 fits the rate
    nv = cands[0]
    add("verified.v3.right", S1, "Verified values right, v3: right", round(v3s["verified_accuracy"] * nv), "values",
        "`verified_accuracy * n`; n is the only count up to 193 that gives a whole number", "eval_ladder_1.1.json")
    add("verified.v3.n", S1, "Verified values right, v3: values scored", nv, "values",
        "only n up to 193 with `verified_accuracy * n` whole; checked against the error analysis below", "eval_ladder_1.1.json")
    for k, c in col.items():
        add(f"sec.{k}", S1, f"LLM seconds per deal, {k}", lad[c]["seconds_per_deal"], "s",
            "`sum of LLM seconds / 20 deals`", f"eval_ladder_1.1.json values.{c}.seconds_per_deal")
    for k, c in col.items():
        lo, hi = lad[c]["field_accuracy_ci95"]
        add(f"ci.{k}.lo", S1, f"95% interval, {k} lower", 100 * lo, "%",
            "`2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)`", "eval_ladder_1.1.json field_accuracy_ci95")
        add(f"ci.{k}.hi", S1, f"95% interval, {k} upper", 100 * hi, "%",
            "`97.5th percentile of the same draws`", "eval_ladder_1.1.json field_accuracy_ci95")

    # Sensitivity and paired cells
    S2 = "Without E19 and paired cells"
    sens = stab["sensitivity_without_E19"]
    for k in ("v1", "v3"):
        for run in RUNS:
            add(f"noE19.{k}.{run}", S2, f"Without E19, {k} run {run}", 100 * sens["field_accuracy"][k][run], "%",
                "`right cells / label cells with a value in the 19 deals other than E19 (183)`",
                "eval_stability_1.1.json sensitivity_without_E19")
    pairs = [("v3_v2", "v3 vs v2", st["mcnemar"]["v3 vs v2"], "eval_stats_1.1.json mcnemar"),
             ("v3_v1", "v3 vs v1", st["mcnemar"]["v3 vs v1"], "eval_stats_1.1.json mcnemar"),
             ("v3_v1_noE19", "v3 vs v1 without E19", sens["mcnemar_v3_vs_v1_original"], "eval_stability_1.1.json"),
             ("sonnet_haiku", "Sonnet vs Haiku (v3)", abl["mcnemar"], "eval_ablation_sonnet_1.1.json mcnemar")]
    for key, name, m, src in pairs:
        add(f"pair.{key}.a", S2, f"Paired cells {name}: only the first right", m["first_right_second_wrong"], "cells",
            "count of cells the first gets right and the second wrong", src)
        add(f"pair.{key}.b", S2, f"Paired cells {name}: only the second right", m["first_wrong_second_right"], "cells",
            f"count of the reverse; exact McNemar p = {m['p_exact']:.2f}", src)

    # v3 by term. The number of labelled deals per field is not stored; I recover it as the smallest n that makes every
    # version's per-field accuracy a whole number of cells, and check that the fields add up to the 193 label cells.
    S3 = "v3 by term"
    pf = sc["per_field"]
    n_of = {}
    for f in pf["v3"]:
        n_of[f] = next(n for n in range(1, sc["versions"]["v3"]["deals"] + 1)
                       if all(abs(pf[v][f] * n - round(pf[v][f] * n)) < 1e-9 for v in VERS))
    assert sum(n_of.values()) == sc["versions"]["v3"]["n_fields"], n_of
    for f, name in FIELD_NAME.items():
        add(f"field.{f}", S3, f"v3 accuracy, {name}", 100 * pf["v3"][f], "%",
            f"`right / labelled deals ({round(pf['v3'][f] * n_of[f])} / {n_of[f]})`", "eval_scores_1.1.json per_field.v3")
        add(f"n.{f}", S3, f"Labelled deals, {name}", n_of[f], "deals",
            "smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193", "eval_scores_1.1.json per_field")

    # Misses by cause (error analysis table)
    S4 = "Misses by cause"
    cats = re.findall(r"^\| \(([a-e])\) ([^|]+?) \| (\d+) \|", err, re.M)
    total = int(re.search(r"\*\*Total\*\* \| \*\*(\d+)\*\*", err).group(1))
    assert sum(int(c[2]) for c in cats) == total
    v3 = sc["versions"]["v3"]
    assert total == round(v3["n_fields"] * (1 - v3["field_accuracy"])) + round(v3["n_label_absent"] * v3["hallucination_rate"])
    for i, (letter, label, n) in enumerate(sorted(cats, key=lambda c: (-int(c[2]), c[0])), 1):
        add(f"miss.rank{i}", S4, f"Misses ({letter}) {label}", int(n), "cells", "count in the category table",
            "eval_error_analysis_1.1.md")
    add("miss.total", S4, "Misses in all", total, "cells",
        "`wrong label cells (193 - 173) + values where the label has none (1)`", "eval_error_analysis_1.1.md")
    add("miss.cells", S4, "Label cells", v3["deals"] * len(pf["v3"]), "cells", "`20 deals * 11 fields`", "eval_scores_1.1.json")
    cells = {m.group(1): [c.strip() for c in m.group(2).split(",")]
             for m in re.finditer(r"^\| \(([a-e])\) [^|]+ \| \d+ \| ([^|]+) \|", err, re.M)}
    halluc = round(v3["n_label_absent"] * v3["hallucination_rate"])
    # wrong values that passed the verifier, (d) and (e), less the value given where the label has none
    assert len(cells["d"]) + len(cells["e"]) - halluc == nv - round(v3["verified_accuracy"] * nv)
    right = round(v3["n_fields"] * v3["field_accuracy"])
    n_a = len(cells["a"])
    add("labelrule.right", S4, "Labeling-rule sensitivity: right if the (a) abstentions counted", right + n_a, "cells",
        f"`right cells ({right}) + abstentions on an implicit no ({n_a})`", "eval_scores_1.1.json; eval_error_analysis_1.1.md")
    add("labelrule.n", S4, "Labeling-rule sensitivity: label cells with a value", v3["n_fields"], "cells", "count",
        "eval_scores_1.1.json")
    add("labelrule.rate", S4, "Labeling-rule sensitivity: field accuracy", 100 * (right + n_a) / v3["n_fields"], "%",
        f"`({right} + {n_a}) / {v3['n_fields']}`; all (a) labels are \"no\" or \"none\", which the scorer counts as values",
        "derived")

    S4b = "Five automatic terms (v3)"
    r5 = sum(round(pf["v3"][f] * n_of[f]) for f in AUTO_FIELDS)
    n5 = sum(n_of[f] for f in AUTO_FIELDS)
    add("auto5.right", S4b, "Five automatic terms: right", r5, "cells",
        "`sum of right cells over structure, target fee, outside date, shareholder vote, offer price`", "eval_scores_1.1.json per_field.v3")
    add("auto5.n", S4b, "Five automatic terms: label cells", n5, "cells", "`20 + 20 + 20 + 20 + 19`", "derived above")
    add("auto5.rate", S4b, "Five automatic terms: accuracy", 100 * r5 / n5, "%", f"`{r5} / {n5}`", "derived")
    wrong5 = [c for k in ("d", "e") for c in cells[k] if c.split()[-1] in AUTO_FIELDS]
    add("auto5.verified_wrong", S4b, "Five automatic terms: wrong values that passed the check", len(wrong5), "cells",
        "cells of categories (d) and (e) in these five fields; the two offer price misses (E07, E20) are \"not stated\"",
        "eval_error_analysis_1.1.md")

    # Closing date error (mean absolute error in days on the 18 closed deals)
    S5 = "Closing date error"
    for k in VERS:
        add(f"mae.{k}", S5, f"Closing date error, {k}", sc["versions"][k]["timing_mae_days"], "days",
            "`mean |forecast - actual closing| over 18 closed deals`", f"eval_scores_1.1.json versions.{k}.timing_mae_days")
    add("mae.sonnet", S5, "Closing date error, v3 Sonnet", abl["sonnet_v3"]["timing_mae_days"], "days",
        "same, Sonnet ablation", "eval_ablation_sonnet_1.1.json")
    tb = sc["timing_benchmarks"]
    add("mae.median_by_type", S5, "Closing date error, P1 median by deal type", tb["median_by_type_mae_days"], "days",
        "same, P1's median duration by deal type", "eval_scores_1.1.json timing_benchmarks")
    add("mae.stated", S5, "Closing date error, stated date", tb["stated_date_mae_days"], "days",
        "same, midpoint of the stated window", "eval_scores_1.1.json timing_benchmarks")
    add("mae.stated_deals", S5, "Deals with a stated date", tb["stated_deals"], "deals", "count", "eval_scores_1.1.json")
    add("mae.type_minus_v3", S5, "Median by type minus v3", tb["median_by_type_mae_days"] - sc["versions"]["v3"]["timing_mae_days"],
        "days", "`MAE(median by type) - MAE(v3)`", "eval_scores_1.1.json")

    # Monitor backtest (pipeline 1.4, 18 closed deals)
    S6 = "Monitor backtest"
    cost = mon["cost"]
    gt = mon["gt"]
    add("mon.filings", S6, "Filings", sum(c["filings"] for c in cost.values()), "filings", "sum over deals",
        "monitor_backtest_1.4.json cost.*.filings")
    add("mon.read", S6, "Filings read by the model", sum(c["to_model"] for c in cost.values()), "filings", "sum over deals",
        "monitor_backtest_1.4.json cost.*.to_model")
    hit, n = sum(g["hit"] for g in gt.values()), sum(g["n"] for g in gt.values())
    add("mon.hit", S6, "Events detected", hit, "events", "sum of hits over event types", "monitor_backtest_1.4.json gt")
    add("mon.events", S6, "Events in the ground truth", n, "events", "sum over event types", "monitor_backtest_1.4.json gt")
    add("mon.rate", S6, "Detection rate", 100 * hit / n, "%", "`detected / events`", "monitor_backtest_1.4.json gt")
    for t in ("tender_amendment", "closing", "vote", "amendment", "termination"):
        k = "tender" if t == "tender_amendment" else t
        add(f"mon.{k}.hit", S6, f"Detected, {t.replace('_', ' ')}", gt[t]["hit"], "events", "count", "monitor_backtest_1.4.json gt")
        add(f"mon.{k}.n", S6, f"Events, {t.replace('_', ' ')}", gt[t]["n"], "events", "count", "monitor_backtest_1.4.json gt")
    cu = mon["cite"]["update"]
    add("mon.cite.pass", S6, "Updated values verified", cu["pass"], "values", "count", "monitor_backtest_1.4.json cite.update")
    add("mon.cite.n", S6, "Updated values", cu["pass"] + cu["fail"], "values", "`pass + fail`", "monitor_backtest_1.4.json cite.update")
    add("mon.cite.rate", S6, "Updated values verified, rate", 100 * cu["pass"] / (cu["pass"] + cu["fail"]), "%",
        "`pass / (pass + fail)`", "monitor_backtest_1.4.json cite.update")
    add("mon.fa.alarms", S6, "Earnings 8-Ks flagged", mon["fa"]["alarms"], "filings", "count", "monitor_backtest_1.4.json fa")
    add("mon.fa.n", S6, "Earnings 8-Ks", mon["fa"]["n"], "filings", "count", "monitor_backtest_1.4.json fa")
    total_cost = sum(c["cost_usd"] for c in cost.values())
    add("mon.cost", S6, "Monitor LLM spend", total_cost, "USD", "sum of cost_usd over deals", "monitor_backtest_1.4.json cost")
    add("mon.deals", S6, "Deals", len(cost), "deals", "count", "monitor_backtest_1.4.json cost")
    add("mon.cost_per_deal", S6, "Monitor cost per deal", total_cost / len(cost), "USD", "`spend / 18 deals`",
        "monitor_backtest_1.4.json cost")
    fl = [c["filings"] for c in cost.values()]
    add("mon.filings_median", S6, "Filings per deal, median", statistics.median(fl), "filings", "median over deals", "monitor_backtest_1.4.json")
    add("mon.filings_max", S6, "Filings per deal, max", max(fl), "filings", "max over deals", "monitor_backtest_1.4.json")
    add("mon.filings_min", S6, "Filings per deal, min", min(fl), "filings", "min over deals", "monitor_backtest_1.4.json")

    # Impact (assumptions, see the constants at the top)
    S7 = "Impact (assumptions from my hand review)"
    hand = HAND_SEARCH_MIN + HAND_CHAT_MIN + HAND_CHECK_MIN
    llm_min = lad["v3"]["seconds_per_deal"] / 60
    agent = llm_min + AGENT_REVIEW_MIN
    saving = hand - agent
    add("imp.hand_min", S7, "Minutes per deal by hand", hand, "min", "`15.00 + 5.00 + 6.00` (assumption)", "eval/README.md, Hand review")
    add("imp.agent_llm_min", S7, "Agent LLM minutes per deal", llm_min, "min", "`LLM seconds per deal (v3) / 60`", "eval_ladder_1.1.json")
    add("imp.agent_min", S7, "Minutes per deal with the agent", agent, "min",
        "`LLM minutes + 6.00 review` (review assumed equal to the double-check by hand, not measured)", "derived")
    add("imp.saving_min", S7, "Minutes saved per deal", saving, "min", "`hand - agent`", "derived")
    add("imp.saving_pct", S7, "Minutes saved per deal, percent", 100 * saving / hand, "%", "`saving / hand`", "derived")
    add("imp.saving_hours_100", S7, "Hours saved per 100 deals", saving * 100 / 60, "hours", "`saving * 100 / 60`", "derived")
    add("imp.review_breakeven_min", S7, "Review break-even, minutes", hand - llm_min, "min",
        "`hand - agent LLM minutes` (the review may take this long before the agent saves no time)", "derived")
    mon_cents = 100 * total_cost / len(cost)
    bill_cents = 100 * RUN_WITH_MEMO_USD + mon_cents
    add("imp.bill_reading_cents", S7, "Model bill: reading (v3 extraction) per deal", 100 * lad["v3"]["cost_per_deal"], "US cents",
        "`100 * cost_per_deal (v3)`; part of the day-one run", "eval_ladder_1.1.json")
    add("imp.bill_dayone_cents", S7, "Model bill: day-one run (reading plus memo) per deal", 100 * RUN_WITH_MEMO_USD, "US cents",
        "about 5 cents, rounded (assumption, docs/deployment.md)", "constant")
    add("imp.bill_monitor_cents", S7, "Model bill: monitoring per deal", mon_cents, "US cents",
        f"`100 * monitor spend / {len(cost)} deals`", "monitor_backtest_1.4.json cost")
    add("imp.bill_cents", S7, "Model bill per deal", bill_cents, "US cents", "`day-one run + monitoring`", "derived")
    add("imp.bill_100", S7, "Model bill per 100 deals", bill_cents, "USD", "`bill per deal in cents * 100 / 100`", "derived")
    mon_r = 100 * round(total_cost, 2) / len(cost)
    add("imp.bill_monitor_cents_rounded_first", S7, "Monitoring per deal, with the spend rounded to $2.30 first", mon_r,
        "US cents", f"`100 * {round(total_cost, 2):.2f} / {len(cost)}`", "derived")
    add("imp.bill_cents_rounded_first", S7, "Model bill per deal, with the monitoring rounded first",
        100 * RUN_WITH_MEMO_USD + round(mon_r, 2), "US cents", f"`5.00 + {round(mon_r, 2):.2f}`", "derived")
    add("imp.bill_100_rounded_first", S7, "Model bill per 100 deals, with the monitoring rounded first",
        100 * RUN_WITH_MEMO_USD + round(mon_r, 2), "USD", f"`(5.00 + {round(mon_r, 2):.2f}) * 100 / 100`", "derived")
    add("imp.saving_pct_rounded_first", S7, "Minutes saved, percent, with the saving rounded first",
        100 * round(saving, 2) / hand, "%", f"`{round(saving, 2):.2f} / {hand:.2f}`", "derived")

    # PTC memo
    S8 = "PTC memo"
    offer = float(re.search(r"\| Offer value per share \| \$([\d.]+)", memo).group(1))
    price = float(re.search(r"\| Target price \| \$([\d.]+)", memo).group(1))
    loss = float(re.search(r"\| Loss if it breaks \| ([\d.]+)%", memo).group(1)) / 100
    spread = offer / price - 1
    add("ptc.spread", S8, "Spread", 100 * spread, "%", f"`offer / price - 1 = {offer:.2f} / {price:.2f} - 1`",
        "memos/PTC_2026-10-05.md")
    add("ptc.loss", S8, "Loss if it breaks", 100 * loss, "%", "as stated in the memo (P1 sizing value)", "memos/PTC_2026-10-05.md")
    add("ptc.breakeven", S8, "Break-even break probability", 100 * spread / (spread + loss), "%",
        "`spread / (spread + loss)`, spread unrounded", "memos/PTC_2026-10-05.md")
    rs = round(100 * spread, 2)
    add("ptc.breakeven_rounded_first", S8, "Break-even with the spread rounded first", 100 * rs / (rs + 100 * loss), "%",
        f"`{rs:.2f} / ({rs:.2f} + {100 * loss:.2f})`", "memos/PTC_2026-10-05.md")

    # Comparison with the deck
    for f in figs:
        d = f["deck"]
        if d is None:
            f["computed_at_deck_precision"] = f["match"] = None
            continue
        dec = len(d.split(".")[1]) if "." in d else 0
        f["computed_at_deck_precision"] = f"{f['value']:.{dec}f}"
        f["match"] = round(f["value"], dec) == round(float(d), dec)
    missing = sorted(set(DECK) - {f["key"] for f in figs})
    assert not missing, missing
    # For a mismatch, the same formula with the intermediate figure rounded first (as on the deck), if I have it.
    by_key = {f["key"]: f for f in figs}
    for f in figs:
        alt = by_key.get(f["key"] + "_rounded_first")
        if f["match"] is False and alt:
            dec = len(f["deck"].split(".")[1]) if "." in f["deck"] else 0
            f["rounded_first"] = f"{alt['value']:.{dec}f}"
            f["rounded_first_matches_deck"] = round(alt["value"], dec) == round(float(f["deck"]), dec)

    out = {"inputs": ["results/eval_ladder_1.1.json", "results/eval_scores_1.1.json", "results/eval_stats_1.1.json",
                      "results/eval_stability_1.1.json", "results/eval_ablation_sonnet_1.1.json",
                      "results/eval_error_analysis_1.1.md", "results/monitor_backtest_1.4.json",
                      "results/memos/PTC_2026-10-05.md"],
           "assumptions": {"hand_minutes": [HAND_SEARCH_MIN, HAND_CHAT_MIN, HAND_CHECK_MIN],
                           "agent_review_minutes": AGENT_REVIEW_MIN, "run_with_memo_usd": RUN_WITH_MEMO_USD},
           "figures": figs,
           "deck_values": len(DECK), "matches": sum(1 for f in figs if f["match"]),
           "mismatches": [f["key"] for f in figs if f["match"] is False]}
    (R / "deck_numbers.json").write_text(json.dumps(out, indent=1) + "\n")

    def show(f):
        v = f["value"]
        if f["unit"] == "USD" and abs(v) < 1:
            return f"${v:.3f}"
        if f["unit"] == "USD":
            return f"${v:,.2f}"
        if isinstance(v, int):
            return f"{v:,}"
        return f"{v:,.2f}"

    L = ["# Deck numbers", "",
         "Every number on my slide deck, recomputed by `scripts/deck_numbers.py` from finished result files only (no model "
         "call, no new run). Values are computed at full precision and shown with two decimals (dollar amounts under $1 "
         "with three); the comparison rounds each computed value to the decimals the deck shows. Primary results are the "
         "original held-out run of pipeline 1.1; the monitor figures come from the one backtest of pipeline 1.4.", "",
         "**Impact assumptions.** These are not measurements. By hand: 15.00 minutes to search, read and decide, 5.00 "
         "minutes of AI chat on legal wording, 6.00 minutes to double-check (the midpoint of 5 to 7), from my hand review "
         "of five deals (`eval/README.md`). With the agent: v3's LLM seconds per deal / 60 plus 6.00 minutes of review, "
         "assumed equal to the double-check by hand; the review break-even is the time the review may take before the agent "
         "saves nothing (by hand minus LLM minutes). Model bill per deal: about 5 cents for the day-one run (reading, 2.04 "
         "cents, plus the memo; rounded) plus the monitor's cost per deal.", ""]
    for sec in dict.fromkeys(f["section"] for f in figs):
        L += [f"## {sec}", "", "| Figure | Value | Unit | Formula | Source |", "|---|---:|---|---|---|"]
        L += [f"| {f['figure']} | {show(f)} | {f['unit']} | {f['formula']} | {f['source']} |" for f in figs if f["section"] == sec]
        L.append("")
    comp = sorted((f for f in figs if f["deck"] is not None), key=lambda f: f["match"])
    nm = sum(1 for f in comp if not f["match"])
    L += ["## Comparison with the deck", "",
          f"{len(comp)} deck values, {len(comp) - nm} match, {nm} do not. Mismatches first.", "",
          "| Figure | Deck value | Computed value | Match |", "|---|---:|---:|---|"]
    L += [f"| {f['figure']} | {f['deck']} | {f['computed_at_deck_precision']} | {'yes' if f['match'] else '**no**'} |"
          for f in comp]
    expl = [f for f in comp if not f["match"]]
    if expl:
        L += ["", "**Mismatches.** I computed every figure from unrounded inputs. For each mismatch, the same formula with "
              "the intermediate figure rounded first:"]
        for f in expl:
            if "rounded_first" in f:
                L.append(f"- {f['figure']}: {f['rounded_first']} with rounding first "
                         + ("(this is the deck's value, so the gap is rounding)." if f["rounded_first_matches_deck"]
                            else "(still not the deck's value)."))
            else:
                L.append(f"- {f['figure']}: no rounded variant; the gap is unexplained.")
    (R / "deck_numbers.md").write_text("\n".join(L) + "\n")

    print("deck value, computed value, match")
    for f in comp:
        print(f"{'MISMATCH' if not f['match'] else 'ok      '}  {f['figure']}: deck {f['deck']}, computed "
              f"{f['computed_at_deck_precision']} (full {f['value']!r})")
    print(f"{len(comp)} deck values, {len(comp) - nm} match, {nm} mismatches")


if __name__ == "__main__":
    main()
