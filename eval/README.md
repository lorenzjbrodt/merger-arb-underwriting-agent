# Evaluation: held-out deals, labels and results

20 US public-target deals announced 2024-2025 with a merger agreement (EX-2.x) on EDGAR, chosen by
`eval/select_deals.py` (fixed seed) from the public filings available locally, stratified by a keyword heuristic:
6 one-step merger / cash, 5 one-step merger / stock, 3 one-step merger / mixed, 6 tender offer / cash. 18 of the 20
closed according to EDGAR (completion 8-K, else Form 25 or 15), so the timing tool can be checked on them. The three
development deals (EA, Cidara, Kenvue) are excluded. `deals.csv` holds public identifiers only; its `stratum_hint`
comes from keywords and is **not** a label.

**Held-out test set.** Nothing is developed or debugged on these deals: prompts, tools and verifier rules change only
on the demo and dev deals. The pipeline is frozen and tagged before an evaluation run, and each frozen version runs the
20 deals once into `eval/runs/<pipeline version>/<deal_id>/<extraction version>.json` (1.0, 1.1, 1.2, 1.3). Three
pre-registered extra runs of v3 on 1.1 measure stability (`1.1-rep2`, `1.1-rep3`, without the response cache) and the
model (`1.1-sonnet`). DECISIONS.md 29-30 and 33-39.

**Labels.** `eval/labels.csv` (sha256 `1b096ef7…d4fc`) was made blind by a separate reviewer model (Claude in the
planning chat, not the session that built the agent) from the packets and the filings, without seeing any agent
output. `eval/labels_evidence.md` gives a verbatim passage for every label and the conventions. A second, independent
labeler (Claude, separate session) agreed on 220 of 220 cells (`eval/labels_model2.csv`,
[label_agreement](../results/label_agreement.md)). `eval/spotcheck.py` compares any label file in the format of
`eval/spotcheck_template.csv` (or of `labels.csv`) with `eval/labels.csv` under the scorer's rules; it produced that
comparison.

**Hand review.** "I worked through five deals (E02, E03, E07, E08, E09) by hand. For each of the 11 terms I searched
the merger agreement and the press release, read the passages and decided the value myself (about 15 minutes per
deal). I then pasted individual passages into an AI chat to clarify legal wording I was unsure about (about 5 minutes)
and finished by double-checking every value against the text (5 to 7 minutes). In total this took about 25 to 27
minutes per deal. The review was not blind, and no agreement rate was recorded."

## Results: frozen pipeline 1.1

| Extraction version | Field accuracy [95% CI] | Verified values right [95% CI] | Citation validity [95% CI] | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal |
|---|---|---|---|---:|---:|---:|---:|
| v0 model alone | 25.4% [13.8, 37.8] | n/a | 0.0% | 16.5% | 0.0% | $0.0009 | 9 |
| v1 long context | 86.5% [75.5, 93.8] | 99.4% [98.0, 100] | 93.8% [91.7, 96.0] | 54.3% | 7.4% | $0.1040 | 42 |
| v2 retrieval | 76.7% [71.6, 81.9] | 99.3% [97.8, 100] | 93.7% [91.0, 96.1] | 37.1% | 3.7% | $0.0065 | 22 |
| **v3 agent** | **89.6% [85.9, 93.3]** | 98.1% [95.2, 100] | 97.0% [95.5, 98.5] | 65.0% | 3.7% | $0.0204 | 96 |

193 labelled values and 27 "not stated"/"none" cells in 20 deals; claude-haiku-5-5 at low effort. Intervals from
10,000 deal-level bootstrap draws (seed 15071). Scores: [eval_scores_1.1](../results/eval_scores_1.1.md).

- **Significance** ([eval_stats_1.1](../results/eval_stats_1.1.md)). v3 beats v2 by 13.0 points [6.2, 19.6]
  (exact McNemar on the same cells, 31 against 6, p = 4e-5). Against v1 the gain of 3.1 points [-4.1, 14.3] is not
  significant (14 against 8, p = 0.29): v1 does well when its whole-document reply is usable and scores 0% on one deal.
- **Stability and ladder** ([eval_stability_1.1](../results/eval_stability_1.1.md),
  [eval_ladder_1.1](../results/eval_ladder_1.1.md)). Two repeats of every version without the response cache (spread
  only; the original run stays the result): field accuracy ranges over 1.0 points for v0, 5.2 for v1, 4.7 for v2 and
  3.6 for v3 (89.1% to 92.7%). v1's 0% on E19 came from its 8,000-token output limit and did not recur; without E19,
  v1 and v3 are level (original run 91.3% against 89.6%, McNemar p = 0.58). Five v3 cells changed between two verified
  values (consideration type, a reverse fee, other approvals); those fields go to a person ([deployment](../docs/deployment.md)).
- **Model** ([eval_ablation_sonnet_1.1](../results/eval_ablation_sonnet_1.1.md), pre-registered, run once). Sonnet 5.5
  instead of Haiku 5.5: 91.2% against 89.6%, +1.6 points [-2.6, 5.8], p = 0.58; $0.199 against $0.020 per deal; 53
  against 96 LLM seconds. The headline stays Haiku.
- **Errors** ([eval_error_analysis_1.1](../results/eval_error_analysis_1.1.md)). Of the 21 disagreements in the 20
  deals, 14 come from conventions (an implicit "no", approvals named only in a non-public schedule), 1 from a
  definition the schema leaves open (which step of a stepped reverse fee counts), 3 are misses (E17; E07 and E20,
  whose press release never reached the agent) and 3 are wrong values with genuine quotes (E01, E08, E18).
- **Timing** on the 18 closed deals: 27.3 days mean absolute error for the timing tool against 34.2 for Project 1's
  median by deal type; the midpoint of the closing window stated in the documents is 37.5 days off (13 deals).
- **Other frozen versions** ([1.0](../results/eval_scores_1.0.md), [1.2](../results/eval_scores_1.2.md),
  [1.3](../results/eval_scores_1.3.md), [1.4](../results/eval_scores_1.4.md)). 1.0, with the verifier before calibration,
  scored 90.2% for v3 at 96.4% citation validity. 1.2 (live quotes), 1.3 (memo) and 1.4 (monitor) leave extraction
  alone; all 80 of their run files equal 1.1's (`eval/compare_runs.py`).
- **Monitor backtest** ([monitor_backtest_1.4](../results/monitor_backtest_1.4.md), `eval/monitor_backtest.py`, run once
  on the 18 closed deals, ground truth from EDGAR metadata): 87% of events detected, 99% of updated values verified.
- **Deck numbers** ([deck_numbers](../results/deck_numbers.md), `scripts/deck_numbers.py`): every number on my slide deck recomputed from these result files, with its formula and a check against the deck.

## Labeling a new sample (do this before opening any agent output)

1. List the deals in `eval/deals.csv`, run `python eval/make_packets.py` and open `eval/packets/<deal_id>.html`. Each
   packet shows the press release opening and, per field, the passages found by plain keyword search (no AI) with
   their section numbers, plus links to the filing on EDGAR.
2. Fill one row per deal in a copy of `eval/labels_template.csv`. Leave a cell blank only if you did not label it
   (blank cells are skipped, not scored).
3. Run `python eval/score.py --pipeline <version>` → `results/eval_scores_<version>.md` and `.json`;
   `python eval/stats.py --pipeline <version>` adds the intervals and paired tests.

| Column | Value |
|---|---|
| `offer_price` | headline value per target share in USD as stated (cash price; for stock or mixed deals the per-share value the press release states), e.g. `56.50`; `not stated` |
| `consideration_type` | `cash`, `stock` or `mixed` |
| `structure` | `one_step_merger` or `tender_offer` |
| `target_fee_usd_m` | termination fee payable by the target, USD millions (the standard fee, not a reduced go-shop fee); `not stated` |
| `reverse_fee_usd_m` | fee payable by the buyer, USD millions; `none` if the agreement has none |
| `outside_date` | outside / end date before extensions, `YYYY-MM-DD`; `not stated` |
| `hsr_required` | `yes` / `no` (HSR waiting period is a closing condition); `not stated` |
| `other_approvals` | names of other required approvals separated by `;` (foreign antitrust, CFIUS, FCC, Federal Reserve, …), or `none` |
| `financing_condition` | `yes` if closing depends on the buyer's financing, `no` if the agreement says it does not; `not stated` |
| `go_shop_days` | length of the go-shop in days; `none` if there is no go-shop |
| `shareholder_vote` | `yes` / `no`: is a vote of the target's shareholders required (no for a Section 251(h) merger after a tender offer) |

## What is scored (`eval/score.py`)

Per extraction version (v0 model alone, v1 long context, v2 retrieval, v3 agent): field accuracy (exact for
categories and yes/no, money within 1%, same date, same number of days), accuracy of the values that passed the
verifier, citation validity (quote verbatim in the cited section), abstention precision (the agent's "not stated" is
right), hallucination rate (a value where the label says not stated / none), cost and LLM seconds per deal, and the
timing error on closed deals against the stated date and P1's median by deal type.

`eval/run_eval.py` produced the agent runs before any label existed. The scorer was tested on three deals with dummy
labels, which were then deleted.
