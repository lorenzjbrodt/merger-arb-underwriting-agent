"""Uncertainty of the held-out results: deal-level bootstrap intervals and paired McNemar tests.

    python eval/stats.py [--pipeline 1.1]        -> results/eval_stats_<pipeline>.md and .json

Same cells and rules as eval/score.py:
  field accuracy       labelled values (label present): the agent's value equals the label
  verified accuracy    the same, restricted to values whose source field passed the verifier
  citation validity    every value the agent gave (all 26 fields): its quote passed the verifier
Bootstrap: 10,000 resamples of the 20 deals with replacement (seed 15071); a metric is pooled over the cells of the
drawn deals; 95% interval = 2.5th and 97.5th percentiles. Differences between versions use the same draws (paired).
McNemar: exact two-sided binomial test on the discordant label cells of two versions (same cells, same deals).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from score import agent_value, norm_label, same  # noqa: E402

from mua.schema import LABEL_FIELDS  # noqa: E402

SEED, DRAWS = 15071, 10_000
SRC = {"offer_price": "offer_price_per_share", "target_fee_usd_m": "target_termination_fee_usd",
       "reverse_fee_usd_m": "reverse_termination_fee_usd", "shareholder_vote": "target_shareholder_vote"}


def cells(runs: Path, labels: dict, version: str) -> dict:
    """Per deal: lists of 0/1 outcomes for each metric, and the field-accuracy outcome per label cell."""
    out = {}
    for did, lab in labels.items():
        p = runs / did / f"{version}.json"
        if not p.exists():
            continue
        F = json.loads(p.read_text())["fields"]
        acc, ver, by_cell = [], [], {}
        for fl in LABEL_FIELDS:
            L = norm_label(fl, lab.get(fl, ""))
            if L is None or not L[0]:
                continue
            ok = int(same(fl, agent_value(fl, F), L[1]))
            acc.append(ok)
            by_cell[fl] = ok
            src = SRC.get(fl, fl)
            if src in F and F[src]["status"] == "pass":
                ver.append(ok)
        cite = [int(f["status"] == "pass") for f in F.values() if f["status"] != "not stated" and f.get("value") is not None]
        out[did] = {"field_accuracy": acc, "verified_accuracy": ver, "citation_validity": cite, "cells": by_cell}
    return out


def pooled(per_deal: dict, deals: list, metric: str) -> float:
    n = sum(len(per_deal[d][metric]) for d in deals)
    return sum(sum(per_deal[d][metric]) for d in deals) / n if n else float("nan")


def bootstrap(per_version: dict, deals: list, metrics: list, pairs: list) -> dict:
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(deals), size=(DRAWS, len(deals)))
    res = {}
    for v, pd_ in per_version.items():
        for m in metrics:
            point = pooled(pd_, deals, m)
            if np.isnan(point):
                continue
            draws = np.array([pooled(pd_, [deals[i] for i in row], m) for row in idx])
            draws = draws[~np.isnan(draws)]
            res[f"{v} | {m}"] = {"point": point, "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]}
    for a, b in pairs:
        pa, pb = per_version[a], per_version[b]
        point = pooled(pa, deals, "field_accuracy") - pooled(pb, deals, "field_accuracy")
        diff = np.array([pooled(pa, [deals[i] for i in row], "field_accuracy") - pooled(pb, [deals[i] for i in row], "field_accuracy")
                         for row in idx])
        res[f"{a} - {b} | field_accuracy"] = {"point": point, "ci95": [float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))],
                                              "share_draws_above_0": float((diff > 0).mean())}
    return res


def mcnemar(pa: dict, pb: dict, deals: list) -> dict:
    both = [(pa[d]["cells"][f], pb[d]["cells"][f]) for d in deals for f in pa[d]["cells"] if f in pb[d]["cells"]]
    b = sum(1 for x, y in both if x == 1 and y == 0)          # first right, second wrong
    c = sum(1 for x, y in both if x == 0 and y == 1)
    p = binomtest(min(b, c), b + c, 0.5).pvalue if b + c else 1.0
    return {"cells": len(both), "first_right_second_wrong": b, "first_wrong_second_right": c, "p_exact": float(p)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pipeline", default="1.1")
    a = ap.parse_args()
    labels = {r["deal_id"]: r for r in csv.DictReader(open(ROOT / "eval" / "labels.csv"))}
    runs = ROOT / "eval" / "runs" / a.pipeline
    per = {v: cells(runs, labels, v) for v in ("v0", "v1", "v2", "v3")}
    deals = sorted(set.intersection(*[set(x) for x in per.values()]))
    metrics = ["field_accuracy", "verified_accuracy", "citation_validity"]
    pairs = [("v3", "v1"), ("v3", "v2")]
    boot = bootstrap(per, deals, metrics, pairs)
    tests = {f"{x} vs {y}": mcnemar(per[x], per[y], deals) for x, y in pairs}
    out = {"pipeline": a.pipeline, "deals": len(deals), "seed": SEED, "draws": DRAWS, "bootstrap": boot, "mcnemar": tests}
    (ROOT / "results" / f"eval_stats_{a.pipeline}.json").write_text(json.dumps(out, indent=1) + "\n")
    pc = lambda x: f"{x * 100:.1f}%"                                         # noqa: E731
    L = [f"# Uncertainty of the held-out results, pipeline {a.pipeline}", "",
         f"{len(deals)} deals; 95% intervals from {DRAWS:,} deal-level bootstrap resamples (seed {SEED}); script `eval/stats.py`. "
         "Each resample draws 20 deals with replacement and pools the cells of the drawn deals, so the intervals reflect that "
         "cells of one deal are not independent.", "",
         "| Version | Field accuracy [95% CI] | Accuracy of verified values [95% CI] | Citation validity [95% CI] |", "|---|---|---|---|"]
    for v in ("v0", "v1", "v2", "v3"):
        row = [v]
        for m in metrics:
            r = boot.get(f"{v} | {m}")
            row.append("n/a" if r is None else f"{pc(r['point'])} [{pc(r['ci95'][0])}, {pc(r['ci95'][1])}]")
        L.append("| " + " | ".join(row) + " |")
    L += ["", "Paired comparisons on the same label cells:", "",
          "| Comparison | Field accuracy difference [95% CI, paired deal bootstrap] | Discordant cells (v3 right / other right) | McNemar exact p |",
          "|---|---|---|---|"]
    for x, y in pairs:
        d, t = boot[f"{x} - {y} | field_accuracy"], tests[f"{x} vs {y}"]
        L.append(f"| {x} vs {y} | {d['point'] * 100:+.1f} points [{d['ci95'][0] * 100:+.1f}, {d['ci95'][1] * 100:+.1f}] | "
                 f"{t['first_right_second_wrong']} / {t['first_wrong_second_right']} (of {t['cells']}) | {t['p_exact']:.3g} |")
    L += ["", "## Reading", ""]
    for x, y in pairs:
        d, t = boot[f"{x} - {y} | field_accuracy"], tests[f"{x} vs {y}"]
        sig = t["p_exact"] < 0.05 and (d["ci95"][0] > 0 or d["ci95"][1] < 0)
        L.append(f"- **{x} vs {y}:** {'significant' if sig else 'not significant'} at the 5% level "
                 f"(McNemar p = {t['p_exact']:.3g}; the paired deal-level interval {'excludes' if sig else 'includes'} zero).")
    v = {k: boot.get(f"{k} | field_accuracy") for k in ("v1", "v2", "v3")}
    acc = {k: sorted(sum(x["field_accuracy"]) / len(x["field_accuracy"]) for x in per[k].values()) for k in ("v1", "v3")}
    width = (boot["v3 - v1 | field_accuracy"]["ci95"][1] - boot["v3 - v1 | field_accuracy"]["ci95"][0]) * 100
    L += [f"- The interval for v1 ({pc(v['v1']['ci95'][0])} to {pc(v['v1']['ci95'][1])}) is about twice as wide as v3's "
          f"({pc(v['v3']['ci95'][0])} to {pc(v['v3']['ci95'][1])}): v1's worst deal scores {pc(acc['v1'][0])} (its whole-document reply "
          f"could not be used), v3's worst {pc(acc['v3'][0])}. Without that one deal v1 and v3 would be close.",
          "- Accuracy of verified values is 98-99% for v1-v3 and its intervals overlap: once a value passes the verifier it is "
          "almost always right, and the versions differ mainly in how many values they give and get verified.",
          "- Citation validity is not compared with a paired test, because each version cites a different set of values.",
          "- McNemar treats the label cells as independent although cells of one deal are correlated; the paired deal "
          "bootstrap does not, and is the more cautious of the two. With 20 deals, the paired interval for v3 vs v1 is "
          f"about {width:.0f} points wide, so differences of a few points cannot be told apart from noise.", ""]
    (ROOT / "results" / f"eval_stats_{a.pipeline}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
