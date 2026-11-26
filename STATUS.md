# Status (2026-11-25)

## What works

- **Pipeline (Milestone 1), frozen as version 1.2** (git tag `pipeline-1.2`; 1.2 = 1.1 plus the live-quote fix). `python -m mua.run` and
  `streamlit run app/app.py` go from a ticker or CIK to a memo: EDGAR filings (8-K Item 1.01 with EX-2.1 and EX-99.1,
  tender-offer filings as links), section chunking (checked on 302 agreements), extraction v0-v3 on claude-haiku-5-5
  through Parley (v3 with native tool use and one verifier retry), the deterministic verifier (with one meaning rule),
  the timing tool, the return calculator with P1's coefficients, and a Sonnet 5.5 memo behind a numbers check. Replay
  mode (CLI `--replay`, app toggle) works without a key or network. 11 offline tests pass (`python -m pytest -q`),
  including the app in replay mode and its default deal. Live EDGAR downloads work now that `SEC_USER_AGENT` is set.
- **Demo deals (Milestone 2):** EA, Cidara, Kenvue, all four versions plus memo, recorded with pipeline 1.1 in
  `replays/`, memos in `results/memos/`, report and five failure examples in `results/prototype_runs.md`. v3 verified
  every value it gave on all three (52 of 52); v0 verified none. One extra dev deal (Couchbase) checked the go-shop rule.
- **Live Demo Day deal:** PTC Inc. (Schneider Electric, $205 in cash, announced 2026-10-05, pending), run live on
  2026-11-25 with pipeline 1.2: filings from `www.sec.gov`, price $196.00 (last complete close, 2026-11-24), spread
  4.59% (8.9% annualized), calibrated P(break) 2.6% against a 12.8% break-even, expected annualized return 7.3%,
  forecast close 2027-06-02 (80% interval 2027-01-17 to 2027-08-12; stated "by Q3 2027"). v3 verified 15 of 15 values,
  memo shipped; the whole run cost $0.15. It is the app's default replay (`replays/default.txt`).
- **Timing tool:** MAE 50.43 days on P1's 1,026 test deals with public inputs only (median by deal type 63.52; P1's
  model with licensed inputs 47.10); 6.28 days better than the parties' stated date on deals that state one
  (`results/timing_eval.md`).
- **Held-out evaluation (Milestone 3), now labelled:** 20 stratified deals (`eval/deals.csv`, 18 closed), keyword-only
  packets (`eval/packets/`), labels in `eval/labels.csv` (sha256 `1b096ef7…d4fc`, unchanged), `eval/score.py`. Each frozen
  pipeline ran the 20 deals once: 1.0 (before the demo-deal verifier calibration), 1.1 and 1.2 (identical to 1.1: the
  evaluation never uses market prices). **Labeling method:** a separate reviewer model (not the session that built the
  agent) labelled all 20 deals blind, from the packets and the cached filings only, with one verbatim quote (or an
  explicit "evidence by absence" line) per label; conventions and the judgment calls most open to dispute are in
  `eval/labels_evidence.md`. **Pending:** Lorenz's blind hand spot check of E02, E03, E07, E08, E09
  (`eval/spotcheck_template.csv` -> `eval/spotcheck_lorenz.csv`, then `python eval/spotcheck.py`). Results for pipeline 1.1
  (`results/eval_scores_1.1.md`; 1.0 and 1.2 in their own files; all three reproduce exactly from `eval/runs/`):

  | Version | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal |
  |---|---:|---:|---:|---:|---:|---:|
  | v0 model alone | 25.4% | n/a | 0.0% | 16.5% | 0.0% | $0.001 |
  | v1 long context | 86.5% | 99.4% | 93.8% | 54.3% | 7.4% | $0.104 |
  | v2 retrieval | 76.7% | 99.3% | 93.7% | 37.1% | 3.7% | $0.006 |
  | v3 agent | 89.6% | 98.1% | 97.0% | 65.0% | 3.7% | $0.020 |

  193 labelled values and 27 "not stated"/"none" cells. Timing on the 18 closed deals: v3's terms 27.3 days off,
  P1's median by deal type 34.2, the stated date 37.5 (13 deals). **Error analysis**
  (`results/eval_error_analysis_1.1.md`): v3 disagrees with 21 of 220 label cells; of the 17 in the 15 open deals,
  9 are abstentions on an implicit "no", 4 approvals only in a non-public schedule, 2 real errors (E17 missed an
  explicit "financing is not a condition"; E20's press release sat outside the two-day search window) and 2 wrong
  values that passed the verifier (E01 read a window-shop as a 35-day go-shop; E18 called cash plus a cash CVR
  "mixed"); 0 definitional questions; 4 are in the spot-check deals and stay hidden until the spot check is done.
  No label is disputed.

## Evaluation discipline

The 20 evaluation deals are a held-out test set (the PM's rule, set mid-session). Every change so far came from the
demo and dev deals, so there is no "v3.1 (after seeing test failures)" run; versions 1.0, 1.1 and 1.2 sit in separate
folders and were each run once. What was visible before the rule (progress counts, label-free aggregates of partial runs, a scorer
test with three dummy rows that partly held real offer prices from memory, one in-place re-check of E01 that changed
no status) is listed in DECISIONS.md, decision 30. Next changes: develop on the demo and dev deals only (five used:
EA, Cidara, Kenvue, Couchbase, PTC; up to eight allowed), freeze as 1.3, run the 20 deals once.

## What does not work yet

- **What the evaluation found** (no fix applied: held-out rule): condition fields have no rule for an implicit "no";
  schedule-only approvals cannot be named; the press-release search window is two days; the verifier cannot tell
  whether a quote supports a category or a yes/no value (E18, and `cfius_required = false` with quotes that do not
  mention CFIUS); the window-shop rule keys on words and missed E01.
- **Memo framing (seen on PTC):** the summary weighs the raw market-implied p_mkt (14.8%) against the 12.8% break-even
  and omits the calibrated P(break) of 2.6% that the memo's own table shows; one thesis breaker compares a spread with
  a probability. The numbers check cannot catch this, since every number is right.
- **Foreign approvals (seen on PTC):** v3 left them "not stated" although closing depends on Foreign Investment Law
  approvals whose jurisdictions sit in the non-public disclosure letter; the memo sends the field to review.
- **Prices are the last complete close**, not an intraday quote (pipeline 1.2 skips today's unfinished bar).

## Spend

LLM spend for the whole session (ledger `data/logs/llm_calls.jsonl`, estimated from token usage at list prices):
**$3.45**. By stage: v1 (whole agreements) $2.48, v3 agent $0.59, v2 $0.17, memos $0.17, v0 $0.02, model probe $0.01; the live PTC run
cost $0.15, and the 1.1 and 1.2 evaluation passes about $0.01 together because almost every request was a cache hit. The $4 cap was lifted mid-session; the guard now stops at $20 in total so that
at least $8 of the Parley balance (about $26.70 when the rule changed) stays unspent. Reruns cost nothing (disk cache).

## Open questions

1. Which terms must a person sign off before the memo goes to the investment committee? The verifier proves
   grounding and one meaning rule; other misreadings of the same kind (e.g. a target fee read from the buyer's fee
   definition) are not yet ruled out.
2. Should v1 stay in the ladder? It costs about $0.10 per deal (whole agreements exceed 100K tokens) and is not more
   often verified than v3.
3. Should the memo state the comparison itself (code writes "model P(break) 2.6% vs break-even 12.8%") so the prose
   cannot pick the raw p_mkt instead? That would be pipeline 1.3, developed on the demo and dev deals.

## Next steps

1. Lorenz's blind spot check of E02, E03, E07, E08, E09, then `python eval/spotcheck.py` and the error analysis of
   those five deals.
2. Slides (5-10, on the agentic workflow) and the 2-minute video, from the app's replay mode (PTC first) and the
   evaluation tables.
3. Any fix that the evaluation motivates (implicit "no" for condition fields, a wider press-release search, a check
   that a quote supports a category or yes/no, a go-shop rule based on solicitation language) is "after seeing test
   failures" by the held-out rule: develop it on the demo and dev deals, freeze it under that name, run the 20 deals
   once, and report it next to 1.1, never instead of it. The memo's break-risk comparison (seen on PTC) can go in the
   same version.
