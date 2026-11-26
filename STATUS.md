# Status (2026-11-25)

## What works

- **Pipeline (Milestone 1), frozen as version 1.3** (git tag `pipeline-1.3`; 1.3 = 1.2 plus the memo's break-risk
  rules; 1.2 = 1.1 plus the live-quote fix). `python -m mua.run` and `streamlit run app/app.py` go from a ticker or
  CIK to a memo: EDGAR filings (8-K Item 1.01 with EX-2.1 and EX-99.1, tender-offer filings as links), section chunking
  (checked on 302 agreements), extraction v0-v3 on claude-haiku-5-5 through Parley (v3 with native tool use and one
  verifier retry), the deterministic verifier (with one meaning rule), the timing tool, the return calculator with
  P1's coefficients, and a Sonnet 5.5 memo behind a numbers check and, since 1.3, three break-risk rules. Replay mode
  (CLI `--replay`, app toggle) works without a key or network. 12 offline tests pass (`python -m pytest -q`),
  including the memo rules and the app in replay mode with its default deal.
- **Demo deals (Milestone 2):** EA, Cidara, Kenvue, all four versions plus memo, recorded again with pipeline 1.3
  (extraction unchanged, memos rewritten under the new rules) in `replays/`, memos in `results/memos/`, report and five
  failure examples in `results/prototype_runs.md`. v3 verified every value it gave on all three (52 of 52); v0 verified
  none. One extra dev deal (Couchbase) checked the go-shop rule.
- **Live Demo Day deal:** PTC Inc. (Schneider Electric, $205 in cash, announced 2026-10-05, pending), recorded live
  again with pipeline 1.3 after the close on 2026-11-25: price $196.00 (close of 2026-11-25), spread 4.59% (8.9%
  annualized), calibrated P(break) 2.6% against a 12.8% break-even, expected annualized return 7.3%, forecast close
  2027-06-02 (80% interval 2027-01-17 to 2027-08-12; stated "by Q3 2027"). v3 verified 15 of 15 values; the memo
  shipped on its first draft. It is the app's default replay (`replays/default.txt`). The memo's conclusion now reads:
  "P1's calibrated break probability (2.6%) is below the break-even (12.8%) by 10.2 percentage points, so the spread
  pays for the modelled break risk."
- **Timing tool:** MAE 50.43 days on P1's 1,026 test deals with public inputs only (median by deal type 63.52; P1's
  model with licensed inputs 47.10); 6.28 days better than the parties' stated date on deals that state one
  (`results/timing_eval.md`).
- **Held-out evaluation (Milestone 3):** 20 stratified deals (`eval/deals.csv`, 18 closed), keyword-only packets,
  labels in `eval/labels.csv` (sha256 `1b096ef7…d4fc`, unchanged), made blind by a separate reviewer model with a quote
  per label (`eval/labels_evidence.md`). Each frozen pipeline ran the 20 deals once (1.0, 1.1, 1.2, 1.3; 1.2 and 1.3
  are identical to 1.1 in all 80 run files). Headline, v3 on 1.1 (details and links in `eval/README.md`):

  | Version | Field accuracy [95% CI] | Verified values right | Citation validity | Hallucination rate | Cost per deal |
  |---|---|---:|---:|---:|---:|
  | v0 model alone | 25.4% [13.8, 37.8] | n/a | 0.0% | 0.0% | $0.001 |
  | v1 long context | 86.5% [75.5, 93.8] | 99.4% | 93.8% | 7.4% | $0.104 |
  | v2 retrieval | 76.7% [71.6, 81.9] | 99.3% | 93.7% | 3.7% | $0.006 |
  | v3 agent | 89.6% [85.9, 93.3] | 98.1% | 97.0% | 3.7% | $0.020 |

  - *Significance* (`results/eval_stats_1.1.md`, 10,000 deal-level bootstrap draws, exact McNemar): v3 beats v2
    (+13.0 points [6.2, 19.6], p = 4e-5); v3 against v1 is not significant (+3.1 [-4.1, 14.3], p = 0.29).
  - *Stability* (`results/eval_stability_1.1.md`, two repeats without the cache): field accuracy 89.6%, 89.1%, 92.7%;
    92.3% of the scored answers and 86.9% of all raw values identical in the three runs; 14 of 193 labelled cells flip
    between right and wrong; 5 cells changed between two verified values.
  - *Model ablation* (`results/eval_ablation_sonnet_1.1.md`, pre-registered, once): Sonnet 5.5 91.2% against Haiku
    89.6% (+1.6 [-2.6, 5.8], p = 0.58) at $0.199 against $0.020 per deal and 53 against 96 seconds. Headline stays Haiku.
  - *Errors* (`results/eval_error_analysis_1.1.md`): of the 17 disagreements in the 15 open deals, 13 come from
    conventions (implicit "no", approvals in a non-public schedule), 2 are misses (E17, E20), 2 wrong values with
    genuine quotes (E01, E18); 4 sit in the spot-check deals and stay hidden. No label is disputed.
  - *Timing* on the 18 closed deals: 27.3 days off, against 34.2 for P1's median by deal type and 37.5 for the stated
    date (13 deals).
- **Licence and secret scan** (`python scripts/license_scan.py --p1-deals ../merger-arb/data/interim/deals.parquet
  --worktree`): all 10 earlier commits on all refs (376 blobs, 334 paths ever committed, every commit message) and
  the 492 files this commit records. **Nothing found:** no blocked path (.env, data/, models/local/, parquet, pickle, Excel, PDF,
  notebooks), no key and none of the local `.env` values, no Capital IQ identifier (none of Project 1's 9,278 deal and
  company IDs, no other ID in that format) or mnemonic, no header or records with Capital IQ, CRSP or Compustat column
  names, no list of Project 1 targets (at most 11 in one file: the evaluation deals that Project 1's table also
  holds), no CSV over 100 rows, no blob over 2 MB. The one hit, the placeholder `sk-parley-your-key-here` in
  `.env.example`, is excepted. The repository stays private.
- **Deployment plan:** `docs/deployment.md` (shadow mode, first draft with sign-off, default; field rules; EDGAR
  trigger; deal sheet; monitoring; governance; risks).

## Evaluation discipline

The 20 evaluation deals are a held-out test set (the PM's rule, set mid-session). Every pipeline change came from the
demo and dev deals (EA, Cidara, Kenvue, Couchbase, PTC), so there is no "v3.1 (after seeing test failures)" run;
versions 1.0 to 1.3 sit in separate folders and were each run once. The repeats and the Sonnet run are pre-registered
measurements of 1.1, not versions, and nothing was tuned on them. What was visible before the rule is listed in
DECISIONS.md, decision 30.

## What does not work yet

- **What the evaluation found** (no fix applied: held-out rule): condition fields have no rule for an implicit "no";
  schedule-only approvals cannot be named; the press-release search window is two days; the verifier cannot tell
  whether a quote supports a category or a yes/no value (E18, and `cfius_required = false` with quotes that do not
  mention CFIUS); the window-shop rule keys on words and missed E01.
- **Run-to-run variation:** 5 of 220 scored cells changed between two verified values across three runs (consideration
  type, a reverse fee, other approvals). Handled by the field rules in `docs/deployment.md`, not in the pipeline.
- **Foreign approvals (seen on PTC):** v3 left them "not stated" although closing depends on Foreign Investment Law
  approvals whose jurisdictions sit in the non-public disclosure letter; the memo sends the field to review.
- **Prices are the last complete close**, not an intraday quote (pipeline 1.2 skips today's unfinished bar).
- Fixed in 1.3: the memo no longer weighs the raw market-implied probability against the break-even or compares a
  spread with a probability.

## Spend

LLM spend for the whole project (ledger `data/logs/llm_calls.jsonl`, estimated from token usage at list prices):
**$8.40**. This round $4.94: the Sonnet ablation $3.97, the two stability repeats $0.83, memo development and the
1.3 re-recordings $0.14; the 1.3 evaluation pass was all cache hits. Earlier ($3.45): v1 (whole agreements) $2.48,
v3 $0.59, v2 $0.17, memos $0.17, v0 and the model probe $0.03. Estimated Parley balance: about **$20.85** ($26.70 when the ledger
stood at $2.55); the $8 reserve is intact and the budget guard stops at $20 in total.

## Open questions

1. Should v1 stay in the ladder? It costs about $0.10 per deal (whole agreements exceed 100K tokens), and its 3-point
   gap to v3 is not significant; v3 is the more reliable of the two (worst deal 77.8% against 0%).
2. Is agreement between two runs worth a second call per deal as a gate for automatic fields? It would be a new
   version, developed on the dev deals and tested once on the held-out set.

## Next steps

1. Lorenz's blind spot check of E02, E03, E07, E08, E09 (`eval/spotcheck_template.csv` -> `eval/spotcheck_lorenz.csv`,
   then `python eval/spotcheck.py`), then the error analysis of those five deals.
2. Slides (5-10, on the agentic workflow) and the 2-minute video, from the app's replay mode (PTC first) and the
   evaluation tables.
3. Any fix that the evaluation motivates (implicit "no" for condition fields, a wider press-release search, a check
   that a quote supports a category or yes/no, a go-shop rule based on solicitation language) is "after seeing test
   failures" by the held-out rule: develop it on the demo and dev deals, freeze it under that name, run the 20 deals
   once, and report it next to 1.1, never instead of it.
