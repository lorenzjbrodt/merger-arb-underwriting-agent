# Status (2026-12-02)

## What works

- **Pipeline (Milestone 1), frozen as version 1.3** (git tag `pipeline-1.3`; 1.3 = 1.2 plus the memo's break-risk
  rules; 1.2 = 1.1 plus the live-quote fix). `python -m mua.run` and `streamlit run app/app.py` go from a ticker or
  CIK to a memo: EDGAR filings (8-K Item 1.01 with EX-2.1 and EX-99.1, tender-offer filings as links), section chunking
  (checked on 302 agreements), extraction v0-v3 on claude-haiku-5-5 through Parley (v3 with native tool use and one
  verifier retry), the deterministic verifier (with one meaning rule), the timing tool, the return calculator with
  P1's coefficients, and a Sonnet 5.5 memo behind a numbers check and, since 1.3, three break-risk rules. Replay mode
  (CLI `--replay`, app toggle) works without a key or network. 21 offline tests pass (`python -m pytest -q`),
  including the memo rules, the monitor's triage rules, diff and urgency, and the app in replay mode with both tabs.
- **Monitoring mode, frozen as pipeline 1.4** (tag `pipeline-1.4`; `mua/monitor.py`, `docs/monitoring.md`).
  `python -m mua.monitor --deal PTC [--replay]` and the app's "Monitor" tab follow a deal from the announcement to the
  closing: watchlist, `list_new_filings`, form rules plus Haiku triage (never given the 8-K item numbers), updates of the
  changed fields through search and read tools with verified quotes, diff, timing and returns in code, a Sonnet note
  only on a verified change or an action item, deterministic urgency, and a preliminary card ("agreement pending")
  when a press release comes before the agreement. The base run is 1.3 unchanged: the 1.4 pass of the base extraction
  on the 20 held-out deals equals 1.1 in all 80 run files, every call from the cache (`eval/compare_runs.py 1.1 1.4`).
  Developed on EA, Cidara (the card: Merck's press release 76 minutes before the agreement), Kenvue, Couchbase and PTC.
- **PTC monitored live** from 2026-10-05 to 2026-11-26 and recorded (`replays/monitor/PTC.json`; the app opens on it):
  25 filings, 19 skipped by rule (Forms 4 and 144, a 13G/A, the 10-K), 6 read by the model. The agreement 8-K started
  the base run; the PTC press release (DEFA14A) was relevant but nothing new; the employee DEFA14A and the earnings 8-K
  were irrelevant; the preliminary proxy (PREM14A) changed no field; the definitive proxy (DEFM14A, 2026-11-13) set the
  special meeting for **2026-12-17** (info; one note). No action item. Monitor LLM cost $0.019; Schneider Electric's CIK
  has filed nothing since 2019.
- **Monitor backtest** (`results/monitor_backtest_1.4.md`, 18 closed held-out deals, 1,158 filings, run once):
  87% of 87 metadata events detected (closing 18/18, vote 9/14, tender amendment 47/51, amendment 2/3, termination
  0/1); 2 of 12 earnings 8-Ks flagged (both carry deal news); 99% of 404 updated values verified; $2.30 ($0.13 per
  deal, $0.005 per filing read by the model). Failures: a switch of buyer (E19) breaks the one-deal state, an old rival
  bid in a proxy supplement raised an action item (E13), a parse failure counted as irrelevant (E16).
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
  per label (`eval/labels_evidence.md`); a second, independent labeler agreed on 220 of 220 cells
  (`results/label_agreement.md`). Each frozen pipeline ran the 20 deals once (1.0, 1.1, 1.2, 1.3; 1.2 and 1.3
  are identical to 1.1 in all 80 run files). Headline, v3 on 1.1 (details and links in `eval/README.md`):

  | Version | Field accuracy [95% CI] | Verified values right | Citation validity | Hallucination rate | Cost per deal |
  |---|---|---:|---:|---:|---:|
  | v0 model alone | 25.4% [13.8, 37.8] | n/a | 0.0% | 0.0% | $0.001 |
  | v1 long context | 86.5% [75.5, 93.8] | 99.4% | 93.8% | 7.4% | $0.104 |
  | v2 retrieval | 76.7% [71.6, 81.9] | 99.3% | 93.7% | 3.7% | $0.006 |
  | v3 agent | 89.6% [85.9, 93.3] | 98.1% | 97.0% | 3.7% | $0.020 |

  - *Significance* (`results/eval_stats_1.1.md`, 10,000 deal-level bootstrap draws, exact McNemar): v3 beats v2
    (+13.0 points [6.2, 19.6], p = 4e-5); v3 against v1 is not significant (+3.1 [-4.1, 14.3], p = 0.29).
  - *Stability* (`results/eval_stability_1.1.md`, two repeats of every version without the response cache; the
    original run stays the reported result, the repeats give spread only). Field accuracy over the three runs: v0 25.4%
    to 26.4% (1.0 points), v1 86.5% to 91.7% (5.2), v2 72.0% to 76.7% (4.7), v3 89.1% to 92.7% (3.6); 34, 18, 12 and 14
    of 193 labelled cells flip between right and wrong. v3: 92.3% of the scored answers identical in the three runs, 5
    cells changed between two verified values.
  - *Agent ladder* (`results/eval_ladder_1.1.md`): criteria in rows, v0 to v3 and the Sonnet ablation in columns.
  - *Sensitivity without E19:* v1's 0% on E19 in the original run came from its 8,000-token output limit (the JSON was
    cut off at 378,014 input tokens). I left the limit as it was set before the labels existed; the truncation did not
    recur in rep2 or rep3 (v2 hit its own cap once, rep3 on E07). Without E19, v1 scores 91.3%, 91.8%, 89.1% and v3
    89.6%, 89.1%, 92.3%; McNemar v3 vs v1 on the original run without E19: 5 against 8, p = 0.58. v3's lead over v1 on
    accuracy rests on that one deal; its advantage is reliability, citation validity and cost.
  - *Model ablation* (`results/eval_ablation_sonnet_1.1.md`, pre-registered, once): Sonnet 5.5 91.2% against Haiku
    89.6% (+1.6 [-2.6, 5.8], p = 0.58) at $0.199 against $0.020 per deal and 53 against 96 seconds. Headline stays Haiku.
  - *Errors* (`results/eval_error_analysis_1.1.md`, all 20 deals): of the 21 disagreements, 14 come from
    conventions (implicit "no", approvals in a non-public schedule), 1 from a definition the schema leaves open (E08:
    which step of a stepped reverse fee), 3 are misses (E17; E07 and E20, whose press release never reached the
    agent), 3 wrong values with genuine quotes (E01, E08, E18). No label is disputed.
  - *Hand review:* "I worked through five deals (E02, E03, E07, E08, E09) by hand. For each of the 11 terms I searched
    the merger agreement and the press release, read the passages and decided the value myself (about 15 minutes per
    deal). I then pasted individual passages into an AI chat to clarify legal wording I was unsure about (about 5
    minutes) and finished by double-checking every value against the text (5 to 7 minutes). In total this took about
    25 to 27 minutes per deal. The review was not blind, and no agreement rate was recorded."
  - *Timing* on the 18 closed deals: 27.3 days off, against 34.2 for P1's median by deal type and 37.5 for the stated
    date (13 deals).
- **Licence and secret scan** (`python scripts/license_scan.py --p1-deals ../merger-arb/data/interim/deals.parquet
  --worktree`): all 17 earlier commits on all refs (832 blobs, 730 paths ever committed, every commit message) and
  the 730 files this commit records. **Nothing found:** no blocked path (.env, data/, models/local/, parquet, pickle,
  Excel, PDF, notebooks), no key and none of the local `.env` values, no Capital IQ identifier (none of Project 1's 9,278 deal and
  company IDs, no other ID in that format) or mnemonic, no header or records with Capital IQ, CRSP or Compustat column
  names, no list of Project 1 targets (at most 11 in one file: the evaluation deals that Project 1's table also
  holds), no CSV over 100 rows, no blob over 2 MB. The one hit, the placeholder `sk-parley-your-key-here` in
  `.env.example`, is excepted. The repository stays private.
- **Deck numbers:** `scripts/deck_numbers.py` recomputes every deck number from the result files
  (`results/deck_numbers.md`); 143 of 148 match, the 5 others differ only by rounding an intermediate figure.
- **Deployment plan:** `docs/deployment.md` (shadow mode, first draft with sign-off, default; field rules; EDGAR
  trigger; deal sheet; monitoring; governance; risks).

## Evaluation discipline

The 20 evaluation deals are a held-out test set (my rule, set mid-session). Every pipeline change came from the
demo and dev deals (EA, Cidara, Kenvue, Couchbase, PTC), so there is no "v3.1 (after seeing test failures)" run;
versions 1.0 to 1.3 sit in separate folders and were each run once. The repeats and the Sonnet run are pre-registered
measurements of 1.1, not versions, and nothing was tuned on them. What was visible before the rule is listed in
DECISIONS.md, decision 30.

**Stage 0 and E20, said openly:** the preliminary card addresses the error class of E20 (no press release within the
base run's two-day window, so no expected closing) and was designed after seeing that held-out result. The headline
numbers stay those of 1.1. In the backtest the card fired on three deals and filled nothing, because E20's press release
is not under the target's CIK before the agreement; the monitor did supply E20's expected closing later, from the
approvals 8-K.

## What does not work yet

- **Monitor** (found in the backtest, not fixed: held-out rule): one watched deal is one agreement with one buyer, so a
  switch of buyer mixes the bidders' terms and the first agreement's termination stops the updates; an election
  between two considerations flips the price; restated history reads as news; each contested tender amendment raises
  a new action item; an unparseable triage reply counts as irrelevant.

- **What the evaluation found** (no fix applied: held-out rule): condition fields have no rule for an implicit "no";
  schedule-only approvals cannot be named; the press-release search window is two days, and the first EX-99 that
  mentions the merger counts as the press release (E07: a support agreement); the verifier cannot tell
  whether a quote supports a category or a yes/no value (E08, E18, and `cfius_required = false` with quotes that do not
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
**$14.68**. This round (repeats of v0, v1 and v2 for the ladder) $3.43 against an estimate of $4.45 and a hard stop at
$6.00 (guard set to a ledger of $17.00); it came in lower because rep2 and rep3 ran in parallel and shared the API's
prompt cache. Earlier rounds: $2.85 (monitor, pipeline 1.4), $4.94 (ablation, repeats, memo 1.3) and $3.45 (v0 to v3,
memos). Estimated Parley balance: about **$14.57** ($26.70 when the ledger stood at $2.55); the $8 reserve is intact
and the budget guard stops at $20 in total.

## Open questions

1. Should v1 stay in the ladder? It costs about $0.10 per deal (whole agreements exceed 100K tokens) and is as accurate
   as v3 once E19 is left out; it is the stronger AI baseline (it would also replace
   the analyst's search by hand), and its single call can lose a whole deal
   (E19 in the original run), while v3's worst deal stayed at 77.8% in all three runs.
2. Is agreement between two runs worth a second call per deal as a gate for automatic fields? It would be a new
   version, developed on the dev deals and tested once on the held-out set.

## Next steps

1. Slides (5-10, on the agentic workflow) and the 2-minute video, from the app's replay mode (PTC first) and the
   evaluation tables.
2. Any fix that the evaluation motivates (implicit "no" for condition fields, a wider press-release search that skips
   exhibits other than press releases, a rule for stepped fees, a check
   that a quote supports a category or yes/no, a go-shop rule based on solicitation language) is "after seeing test
   failures" by the held-out rule: develop it on the demo and dev deals, freeze it under that name, run the 20 deals
   once, and report it next to 1.1, never instead of it. The same holds for the monitor's backtest findings (a
   buyer-switch transition, structured election values, a "new or restated" date check, one alert per change of terms,
   parse failures to review), reported next to 1.4.
