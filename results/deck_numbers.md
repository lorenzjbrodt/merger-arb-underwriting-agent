# Deck numbers

Every number on my slide deck, recomputed by `scripts/deck_numbers.py` from finished result files only (no model call, no new run). Values are computed at full precision and shown with two decimals (dollar amounts under $1 with three); the comparison rounds each computed value to the decimals the deck shows. Primary results are the original held-out run of pipeline 1.1; the monitor figures come from the one backtest of pipeline 1.4.

**Impact assumptions.** These are not measurements. By hand: 15.00 minutes to search, read and decide, 5.00 minutes of AI chat on legal wording, 6.00 minutes to double-check (the midpoint of 5 to 7), from my hand review of five deals (`eval/README.md`). With the agent: v3's LLM seconds per deal / 60 plus 6.00 minutes of review, assumed equal to the double-check by hand; the review break-even is the time the review may take before the agent saves nothing (by hand minus LLM minutes). Model bill per deal: about 5 cents for the day-one run (reading, 2.04 cents, plus the memo; rounded) plus the monitor's cost per deal.

## Ladder (original run 1.1)

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Terms read correctly, v0 | 25.39 | % | `right label cells / label cells with a value (193)` | eval_ladder_1.1.json values.v0.field_accuracy |
| Terms read correctly, v1 | 86.53 | % | `right label cells / label cells with a value (193)` | eval_ladder_1.1.json values.v1.field_accuracy |
| Terms read correctly, v2 | 76.68 | % | `right label cells / label cells with a value (193)` | eval_ladder_1.1.json values.v2.field_accuracy |
| Terms read correctly, v3 | 89.64 | % | `right label cells / label cells with a value (193)` | eval_ladder_1.1.json values.v3.field_accuracy |
| Terms read correctly, sonnet | 91.19 | % | `right label cells / label cells with a value (193)` | eval_ladder_1.1.json values.v3-sonnet.field_accuracy |
| Terms read correctly, v3 minus v1 | 3.11 | points | `acc(v3) - acc(v1)` | eval_ladder_1.1.json |
| Range over 3 runs, v0 min | 25.39 | % | `min(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v0.min |
| Range over 3 runs, v0 max | 26.42 | % | `max(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v0.max |
| Range over 3 runs, v1 min | 86.53 | % | `min(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v1.min |
| Range over 3 runs, v1 max | 91.71 | % | `max(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v1.max |
| Range over 3 runs, v2 min | 72.02 | % | `min(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v2.min |
| Range over 3 runs, v2 max | 76.68 | % | `max(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v2.max |
| Range over 3 runs, v3 min | 89.12 | % | `min(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v3.min |
| Range over 3 runs, v3 max | 92.75 | % | `max(field accuracy over runs 1.1, 1.1-rep2, 1.1-rep3)` | eval_stability_1.1.json versions.v3.max |
| Verified values right, v1 | 99.35 | % | `verified_accuracy` (definitions in eval/score.py) | eval_ladder_1.1.json values.v1.verified_accuracy |
| Verified values right, v2 | 99.26 | % | `verified_accuracy` (definitions in eval/score.py) | eval_ladder_1.1.json values.v2.verified_accuracy |
| Verified values right, v3 | 98.14 | % | `verified_accuracy` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3.verified_accuracy |
| Verified values right, sonnet | 99.39 | % | `verified_accuracy` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3-sonnet.verified_accuracy |
| Quotes that pass the check, v0 | 0.00 | % | `citation_validity` (definitions in eval/score.py) | eval_ladder_1.1.json values.v0.citation_validity |
| Quotes that pass the check, v1 | 93.85 | % | `citation_validity` (definitions in eval/score.py) | eval_ladder_1.1.json values.v1.citation_validity |
| Quotes that pass the check, v2 | 93.68 | % | `citation_validity` (definitions in eval/score.py) | eval_ladder_1.1.json values.v2.citation_validity |
| Quotes that pass the check, v3 | 97.03 | % | `citation_validity` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3.citation_validity |
| Quotes that pass the check, sonnet | 98.82 | % | `citation_validity` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3-sonnet.citation_validity |
| Not-stated answers right, v0 | 16.46 | % | `abstention_precision` (definitions in eval/score.py) | eval_ladder_1.1.json values.v0.abstention_precision |
| Not-stated answers right, v1 | 54.35 | % | `abstention_precision` (definitions in eval/score.py) | eval_ladder_1.1.json values.v1.abstention_precision |
| Not-stated answers right, v2 | 37.14 | % | `abstention_precision` (definitions in eval/score.py) | eval_ladder_1.1.json values.v2.abstention_precision |
| Not-stated answers right, v3 | 65.00 | % | `abstention_precision` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3.abstention_precision |
| Not-stated answers right, sonnet | 62.79 | % | `abstention_precision` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3-sonnet.abstention_precision |
| Values given where the label has none, v0 | 0.00 | % | `hallucination_rate` (definitions in eval/score.py) | eval_ladder_1.1.json values.v0.hallucination_rate |
| Values given where the label has none, v1 | 7.41 | % | `hallucination_rate` (definitions in eval/score.py) | eval_ladder_1.1.json values.v1.hallucination_rate |
| Values given where the label has none, v2 | 3.70 | % | `hallucination_rate` (definitions in eval/score.py) | eval_ladder_1.1.json values.v2.hallucination_rate |
| Values given where the label has none, v3 | 3.70 | % | `hallucination_rate` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3.hallucination_rate |
| Values given where the label has none, sonnet | 0.00 | % | `hallucination_rate` (definitions in eval/score.py) | eval_ladder_1.1.json values.v3-sonnet.hallucination_rate |
| Cost per deal, v0 | 0.09 | US cents | `100 * cost_per_deal (USD)` | eval_ladder_1.1.json values.v0.cost_per_deal |
| Cost per deal, v1 | 10.40 | US cents | `100 * cost_per_deal (USD)` | eval_ladder_1.1.json values.v1.cost_per_deal |
| Cost per deal, v2 | 0.65 | US cents | `100 * cost_per_deal (USD)` | eval_ladder_1.1.json values.v2.cost_per_deal |
| Cost per deal, v3 | 2.04 | US cents | `100 * cost_per_deal (USD)` | eval_ladder_1.1.json values.v3.cost_per_deal |
| Cost per deal, sonnet | 19.87 | US cents | `100 * cost_per_deal (USD)` | eval_ladder_1.1.json values.v3-sonnet.cost_per_deal |
| Cost per deal, v1 minus v3 | 8.36 | US cents | `cents(v1) - cents(v3)` | eval_ladder_1.1.json |
| Cost per deal, Sonnet over Haiku (v3) | 9.76 | times | `cost_per_deal(v3 Sonnet) / cost_per_deal(v3 Haiku)` | eval_ladder_1.1.json |
| Cost per deal, Sonnet over Haiku, from cents rounded first | 9.74 | times | `19.87 / 2.04` (each cost rounded to cents first) | eval_ladder_1.1.json |
| Cost per deal, Sonnet over Haiku, as words ("about ten times") | 9.76 | times | unrounded ratio, compared at whole numbers | eval_ladder_1.1.json |
| Verified values right, v3: right | 158 | values | `verified_accuracy * n`; n is the only count up to 193 that gives a whole number | eval_ladder_1.1.json |
| Verified values right, v3: values scored | 161 | values | only n up to 193 with `verified_accuracy * n` whole; checked against the error analysis below | eval_ladder_1.1.json |
| LLM seconds per deal, v0 | 9.04 | s | `sum of LLM seconds / 20 deals` | eval_ladder_1.1.json values.v0.seconds_per_deal |
| LLM seconds per deal, v1 | 42.10 | s | `sum of LLM seconds / 20 deals` | eval_ladder_1.1.json values.v1.seconds_per_deal |
| LLM seconds per deal, v2 | 22.38 | s | `sum of LLM seconds / 20 deals` | eval_ladder_1.1.json values.v2.seconds_per_deal |
| LLM seconds per deal, v3 | 95.89 | s | `sum of LLM seconds / 20 deals` | eval_ladder_1.1.json values.v3.seconds_per_deal |
| LLM seconds per deal, sonnet | 53.04 | s | `sum of LLM seconds / 20 deals` | eval_ladder_1.1.json values.v3-sonnet.seconds_per_deal |
| 95% interval, v0 lower | 13.76 | % | `2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v0 upper | 37.82 | % | `97.5th percentile of the same draws` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v1 lower | 75.51 | % | `2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v1 upper | 93.85 | % | `97.5th percentile of the same draws` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v2 lower | 71.65 | % | `2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v2 upper | 81.87 | % | `97.5th percentile of the same draws` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v3 lower | 85.94 | % | `2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, v3 upper | 93.33 | % | `97.5th percentile of the same draws` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, sonnet lower | 87.50 | % | `2.5th percentile of 10,000 deal-level bootstrap draws (seed 15071)` | eval_ladder_1.1.json field_accuracy_ci95 |
| 95% interval, sonnet upper | 94.79 | % | `97.5th percentile of the same draws` | eval_ladder_1.1.json field_accuracy_ci95 |

## Without E19 and paired cells

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Without E19, v1 run 1.1 | 91.26 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Without E19, v1 run 1.1-rep2 | 91.80 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Without E19, v1 run 1.1-rep3 | 89.07 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Without E19, v3 run 1.1 | 89.62 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Without E19, v3 run 1.1-rep2 | 89.07 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Without E19, v3 run 1.1-rep3 | 92.35 | % | `right cells / label cells with a value in the 19 deals other than E19 (183)` | eval_stability_1.1.json sensitivity_without_E19 |
| Paired cells v3 vs v2: only the first right | 31 | cells | count of cells the first gets right and the second wrong | eval_stats_1.1.json mcnemar |
| Paired cells v3 vs v2: only the second right | 6 | cells | count of the reverse; exact McNemar p = 0.00 | eval_stats_1.1.json mcnemar |
| Paired cells v3 vs v1: only the first right | 14 | cells | count of cells the first gets right and the second wrong | eval_stats_1.1.json mcnemar |
| Paired cells v3 vs v1: only the second right | 8 | cells | count of the reverse; exact McNemar p = 0.29 | eval_stats_1.1.json mcnemar |
| Paired cells v3 vs v1 without E19: only the first right | 5 | cells | count of cells the first gets right and the second wrong | eval_stability_1.1.json |
| Paired cells v3 vs v1 without E19: only the second right | 8 | cells | count of the reverse; exact McNemar p = 0.58 | eval_stability_1.1.json |
| Paired cells Sonnet vs Haiku (v3): only the first right | 8 | cells | count of cells the first gets right and the second wrong | eval_ablation_sonnet_1.1.json mcnemar |
| Paired cells Sonnet vs Haiku (v3): only the second right | 5 | cells | count of the reverse; exact McNemar p = 0.58 | eval_ablation_sonnet_1.1.json mcnemar |

## v3 by term

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| v3 accuracy, structure | 100.00 | % | `right / labelled deals (20 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, structure | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, target fee | 100.00 | % | `right / labelled deals (20 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, target fee | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, outside date | 100.00 | % | `right / labelled deals (20 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, outside date | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, shareholder vote | 100.00 | % | `right / labelled deals (20 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, shareholder vote | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, offer price | 89.47 | % | `right / labelled deals (17 / 19)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, offer price | 19 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, go-shop | 100.00 | % | `right / labelled deals (1 / 1)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, go-shop | 1 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, reverse fee | 92.31 | % | `right / labelled deals (12 / 13)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, reverse fee | 13 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, consideration type | 90.00 | % | `right / labelled deals (18 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, consideration type | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, HSR | 85.00 | % | `right / labelled deals (17 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, HSR | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, other approvals | 75.00 | % | `right / labelled deals (15 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, other approvals | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |
| v3 accuracy, financing | 65.00 | % | `right / labelled deals (13 / 20)` | eval_scores_1.1.json per_field.v3 |
| Labelled deals, financing | 20 | deals | smallest n with a whole number of right cells for v0 to v3; the 11 fields sum to 193 | eval_scores_1.1.json per_field |

## Misses by cause

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Misses (a) Abstention on an implicit "no" | 10 | cells | count in the category table | eval_error_analysis_1.1.md |
| Misses (b) Approval only in a non-public schedule | 4 | cells | count in the category table | eval_error_analysis_1.1.md |
| Misses (c) Real error | 3 | cells | count in the category table | eval_error_analysis_1.1.md |
| Misses (e) Wrong value that passed the verifier | 3 | cells | count in the category table | eval_error_analysis_1.1.md |
| Misses (d) Definitional question | 1 | cells | count in the category table | eval_error_analysis_1.1.md |
| Misses in all | 21 | cells | `wrong label cells (193 - 173) + values where the label has none (1)` | eval_error_analysis_1.1.md |
| Label cells | 220 | cells | `20 deals * 11 fields` | eval_scores_1.1.json |
| Labeling-rule sensitivity: right if the (a) abstentions counted | 183 | cells | `right cells (173) + abstentions on an implicit no (10)` | eval_scores_1.1.json; eval_error_analysis_1.1.md |
| Labeling-rule sensitivity: label cells with a value | 193 | cells | count | eval_scores_1.1.json |
| Labeling-rule sensitivity: field accuracy | 94.82 | % | `(173 + 10) / 193`; all (a) labels are "no" or "none", which the scorer counts as values | derived |

## Five automatic terms (v3)

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Five automatic terms: right | 97 | cells | `sum of right cells over structure, target fee, outside date, shareholder vote, offer price` | eval_scores_1.1.json per_field.v3 |
| Five automatic terms: label cells | 99 | cells | `20 + 20 + 20 + 20 + 19` | derived above |
| Five automatic terms: accuracy | 97.98 | % | `97 / 99` | derived |
| Five automatic terms: wrong values that passed the check | 0 | cells | cells of categories (d) and (e) in these five fields; the two offer price misses (E07, E20) are "not stated" | eval_error_analysis_1.1.md |

## Closing date error

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Closing date error, v0 | 45.78 | days | `mean |forecast - actual closing| over 18 closed deals` | eval_scores_1.1.json versions.v0.timing_mae_days |
| Closing date error, v1 | 37.72 | days | `mean |forecast - actual closing| over 18 closed deals` | eval_scores_1.1.json versions.v1.timing_mae_days |
| Closing date error, v2 | 25.00 | days | `mean |forecast - actual closing| over 18 closed deals` | eval_scores_1.1.json versions.v2.timing_mae_days |
| Closing date error, v3 | 27.28 | days | `mean |forecast - actual closing| over 18 closed deals` | eval_scores_1.1.json versions.v3.timing_mae_days |
| Closing date error, v3 Sonnet | 27.33 | days | same, Sonnet ablation | eval_ablation_sonnet_1.1.json |
| Closing date error, P1 median by deal type | 34.22 | days | same, P1's median duration by deal type | eval_scores_1.1.json timing_benchmarks |
| Closing date error, stated date | 37.54 | days | same, midpoint of the stated window | eval_scores_1.1.json timing_benchmarks |
| Deals with a stated date | 13 | deals | count | eval_scores_1.1.json |
| Median by type minus v3 | 6.94 | days | `MAE(median by type) - MAE(v3)` | eval_scores_1.1.json |

## Monitor backtest

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Filings | 1,158 | filings | sum over deals | monitor_backtest_1.4.json cost.*.filings |
| Filings read by the model | 479 | filings | sum over deals | monitor_backtest_1.4.json cost.*.to_model |
| Events detected | 76 | events | sum of hits over event types | monitor_backtest_1.4.json gt |
| Events in the ground truth | 87 | events | sum over event types | monitor_backtest_1.4.json gt |
| Detection rate | 87.36 | % | `detected / events` | monitor_backtest_1.4.json gt |
| Detected, tender amendment | 47 | events | count | monitor_backtest_1.4.json gt |
| Events, tender amendment | 51 | events | count | monitor_backtest_1.4.json gt |
| Detected, closing | 18 | events | count | monitor_backtest_1.4.json gt |
| Events, closing | 18 | events | count | monitor_backtest_1.4.json gt |
| Detected, vote | 9 | events | count | monitor_backtest_1.4.json gt |
| Events, vote | 14 | events | count | monitor_backtest_1.4.json gt |
| Detected, amendment | 2 | events | count | monitor_backtest_1.4.json gt |
| Events, amendment | 3 | events | count | monitor_backtest_1.4.json gt |
| Detected, termination | 0 | events | count | monitor_backtest_1.4.json gt |
| Events, termination | 1 | events | count | monitor_backtest_1.4.json gt |
| Updated values verified | 399 | values | count | monitor_backtest_1.4.json cite.update |
| Updated values | 404 | values | `pass + fail` | monitor_backtest_1.4.json cite.update |
| Updated values verified, rate | 98.76 | % | `pass / (pass + fail)` | monitor_backtest_1.4.json cite.update |
| Earnings 8-Ks flagged | 2 | filings | count | monitor_backtest_1.4.json fa |
| Earnings 8-Ks | 12 | filings | count | monitor_backtest_1.4.json fa |
| Monitor LLM spend | $2.30 | USD | sum of cost_usd over deals | monitor_backtest_1.4.json cost |
| Deals | 18 | deals | count | monitor_backtest_1.4.json cost |
| Monitor cost per deal | $0.128 | USD | `spend / 18 deals` | monitor_backtest_1.4.json cost |
| Filings per deal, median | 46.50 | filings | median over deals | monitor_backtest_1.4.json |
| Filings per deal, max | 312 | filings | max over deals | monitor_backtest_1.4.json |
| Filings per deal, min | 18 | filings | min over deals | monitor_backtest_1.4.json |

## Impact (assumptions from my hand review)

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Minutes per deal by hand | 26.00 | min | `15.00 + 5.00 + 6.00` (assumption) | eval/README.md, Hand review |
| Agent LLM minutes per deal | 1.60 | min | `LLM seconds per deal (v3) / 60` | eval_ladder_1.1.json |
| Minutes per deal with the agent | 7.60 | min | `LLM minutes + 6.00 review` (review assumed equal to the double-check by hand, not measured) | derived |
| Minutes saved per deal | 18.40 | min | `hand - agent` | derived |
| Minutes saved per deal, percent | 70.78 | % | `saving / hand` | derived |
| Hours saved per 100 deals | 30.67 | hours | `saving * 100 / 60` | derived |
| Review break-even, minutes | 24.40 | min | `hand - agent LLM minutes` (the review may take this long before the agent saves no time) | derived |
| Model bill: reading (v3 extraction) per deal | 2.04 | US cents | `100 * cost_per_deal (v3)`; part of the day-one run | eval_ladder_1.1.json |
| Model bill: day-one run (reading plus memo) per deal | 5.00 | US cents | about 5 cents, rounded (assumption, docs/deployment.md) | constant |
| Model bill: monitoring per deal | 12.76 | US cents | `100 * monitor spend / 18 deals` | monitor_backtest_1.4.json cost |
| Model bill per deal | 17.76 | US cents | `day-one run + monitoring` | derived |
| Model bill per 100 deals | $17.76 | USD | `bill per deal in cents * 100 / 100` | derived |
| Monitoring per deal, with the spend rounded to $2.30 first | 12.78 | US cents | `100 * 2.30 / 18` | derived |
| Model bill per deal, with the monitoring rounded first | 17.78 | US cents | `5.00 + 12.78` | derived |
| Model bill per 100 deals, with the monitoring rounded first | $17.78 | USD | `(5.00 + 12.78) * 100 / 100` | derived |
| Minutes saved, percent, with the saving rounded first | 70.77 | % | `18.40 / 26.00` | derived |

## PTC memo

| Figure | Value | Unit | Formula | Source |
|---|---:|---|---|---|
| Spread | 4.59 | % | `offer / price - 1 = 205.00 / 196.00 - 1` | memos/PTC_2026-10-05.md |
| Loss if it breaks | 31.21 | % | as stated in the memo (P1 sizing value) | memos/PTC_2026-10-05.md |
| Break-even break probability | 12.83 | % | `spread / (spread + loss)`, spread unrounded | memos/PTC_2026-10-05.md |
| Break-even with the spread rounded first | 12.82 | % | `4.59 / (4.59 + 31.21)` | memos/PTC_2026-10-05.md |

## Comparison with the deck

148 deck values, 143 match, 5 do not. Mismatches first.

| Figure | Deck value | Computed value | Match |
|---|---:|---:|---|
| Minutes saved per deal, percent | 70.77 | 70.78 | **no** |
| Model bill: monitoring per deal | 12.78 | 12.76 | **no** |
| Model bill per deal | 17.78 | 17.76 | **no** |
| Model bill per 100 deals | 17.78 | 17.76 | **no** |
| Break-even break probability | 12.82 | 12.83 | **no** |
| Terms read correctly, v0 | 25.39 | 25.39 | yes |
| Terms read correctly, v1 | 86.53 | 86.53 | yes |
| Terms read correctly, v2 | 76.68 | 76.68 | yes |
| Terms read correctly, v3 | 89.64 | 89.64 | yes |
| Terms read correctly, sonnet | 91.19 | 91.19 | yes |
| Terms read correctly, v3 minus v1 | 3.11 | 3.11 | yes |
| Range over 3 runs, v0 min | 25.39 | 25.39 | yes |
| Range over 3 runs, v0 max | 26.42 | 26.42 | yes |
| Range over 3 runs, v1 min | 86.53 | 86.53 | yes |
| Range over 3 runs, v1 max | 91.71 | 91.71 | yes |
| Range over 3 runs, v2 min | 72.02 | 72.02 | yes |
| Range over 3 runs, v2 max | 76.68 | 76.68 | yes |
| Range over 3 runs, v3 min | 89.12 | 89.12 | yes |
| Range over 3 runs, v3 max | 92.75 | 92.75 | yes |
| Verified values right, v1 | 99.35 | 99.35 | yes |
| Verified values right, v2 | 99.26 | 99.26 | yes |
| Verified values right, v3 | 98.14 | 98.14 | yes |
| Verified values right, sonnet | 99.39 | 99.39 | yes |
| Quotes that pass the check, v1 | 93.85 | 93.85 | yes |
| Quotes that pass the check, v2 | 93.68 | 93.68 | yes |
| Quotes that pass the check, v3 | 97.03 | 97.03 | yes |
| Quotes that pass the check, sonnet | 98.82 | 98.82 | yes |
| Not-stated answers right, v0 | 16.46 | 16.46 | yes |
| Not-stated answers right, v1 | 54.35 | 54.35 | yes |
| Not-stated answers right, v2 | 37.14 | 37.14 | yes |
| Not-stated answers right, v3 | 65.00 | 65.00 | yes |
| Not-stated answers right, sonnet | 62.79 | 62.79 | yes |
| Values given where the label has none, v0 | 0.00 | 0.00 | yes |
| Values given where the label has none, v1 | 7.41 | 7.41 | yes |
| Values given where the label has none, v2 | 3.70 | 3.70 | yes |
| Values given where the label has none, v3 | 3.70 | 3.70 | yes |
| Values given where the label has none, sonnet | 0.00 | 0.00 | yes |
| Cost per deal, v0 | 0.09 | 0.09 | yes |
| Cost per deal, v1 | 10.40 | 10.40 | yes |
| Cost per deal, v2 | 0.65 | 0.65 | yes |
| Cost per deal, v3 | 2.04 | 2.04 | yes |
| Cost per deal, sonnet | 19.87 | 19.87 | yes |
| Cost per deal, v1 minus v3 | 8.36 | 8.36 | yes |
| Cost per deal, Sonnet over Haiku (v3) | 9.76 | 9.76 | yes |
| Cost per deal, Sonnet over Haiku, from cents rounded first | 9.74 | 9.74 | yes |
| Cost per deal, Sonnet over Haiku, as words ("about ten times") | 10 | 10 | yes |
| Verified values right, v3: right | 158 | 158 | yes |
| Verified values right, v3: values scored | 161 | 161 | yes |
| LLM seconds per deal, v0 | 9.04 | 9.04 | yes |
| LLM seconds per deal, v1 | 42.10 | 42.10 | yes |
| LLM seconds per deal, v2 | 22.38 | 22.38 | yes |
| LLM seconds per deal, v3 | 95.89 | 95.89 | yes |
| LLM seconds per deal, sonnet | 53.04 | 53.04 | yes |
| 95% interval, v0 lower | 13.76 | 13.76 | yes |
| 95% interval, v0 upper | 37.82 | 37.82 | yes |
| 95% interval, v1 lower | 75.51 | 75.51 | yes |
| 95% interval, v1 upper | 93.85 | 93.85 | yes |
| 95% interval, v2 lower | 71.65 | 71.65 | yes |
| 95% interval, v2 upper | 81.87 | 81.87 | yes |
| 95% interval, v3 lower | 85.94 | 85.94 | yes |
| 95% interval, v3 upper | 93.33 | 93.33 | yes |
| 95% interval, sonnet lower | 87.50 | 87.50 | yes |
| 95% interval, sonnet upper | 94.79 | 94.79 | yes |
| Without E19, v1 run 1.1 | 91.26 | 91.26 | yes |
| Without E19, v1 run 1.1-rep2 | 91.80 | 91.80 | yes |
| Without E19, v1 run 1.1-rep3 | 89.07 | 89.07 | yes |
| Without E19, v3 run 1.1 | 89.62 | 89.62 | yes |
| Without E19, v3 run 1.1-rep2 | 89.07 | 89.07 | yes |
| Without E19, v3 run 1.1-rep3 | 92.35 | 92.35 | yes |
| Paired cells v3 vs v2: only the first right | 31 | 31 | yes |
| Paired cells v3 vs v2: only the second right | 6 | 6 | yes |
| Paired cells v3 vs v1: only the first right | 14 | 14 | yes |
| Paired cells v3 vs v1: only the second right | 8 | 8 | yes |
| Paired cells v3 vs v1 without E19: only the first right | 5 | 5 | yes |
| Paired cells v3 vs v1 without E19: only the second right | 8 | 8 | yes |
| Paired cells Sonnet vs Haiku (v3): only the first right | 8 | 8 | yes |
| Paired cells Sonnet vs Haiku (v3): only the second right | 5 | 5 | yes |
| v3 accuracy, structure | 100 | 100 | yes |
| v3 accuracy, target fee | 100 | 100 | yes |
| v3 accuracy, outside date | 100 | 100 | yes |
| v3 accuracy, shareholder vote | 100 | 100 | yes |
| v3 accuracy, offer price | 89.47 | 89.47 | yes |
| Labelled deals, offer price | 19 | 19 | yes |
| v3 accuracy, go-shop | 100 | 100 | yes |
| Labelled deals, go-shop | 1 | 1 | yes |
| v3 accuracy, reverse fee | 92.31 | 92.31 | yes |
| Labelled deals, reverse fee | 13 | 13 | yes |
| v3 accuracy, consideration type | 90.00 | 90.00 | yes |
| v3 accuracy, HSR | 85.00 | 85.00 | yes |
| v3 accuracy, other approvals | 75.00 | 75.00 | yes |
| v3 accuracy, financing | 65.00 | 65.00 | yes |
| Misses (a) Abstention on an implicit "no" | 10 | 10 | yes |
| Misses (b) Approval only in a non-public schedule | 4 | 4 | yes |
| Misses (c) Real error | 3 | 3 | yes |
| Misses (e) Wrong value that passed the verifier | 3 | 3 | yes |
| Misses (d) Definitional question | 1 | 1 | yes |
| Misses in all | 21 | 21 | yes |
| Label cells | 220 | 220 | yes |
| Labeling-rule sensitivity: right if the (a) abstentions counted | 183 | 183 | yes |
| Labeling-rule sensitivity: label cells with a value | 193 | 193 | yes |
| Labeling-rule sensitivity: field accuracy | 94.82 | 94.82 | yes |
| Five automatic terms: right | 97 | 97 | yes |
| Five automatic terms: label cells | 99 | 99 | yes |
| Five automatic terms: accuracy | 97.98 | 97.98 | yes |
| Five automatic terms: wrong values that passed the check | 0 | 0 | yes |
| Closing date error, v0 | 45.78 | 45.78 | yes |
| Closing date error, v1 | 37.72 | 37.72 | yes |
| Closing date error, v2 | 25.00 | 25.00 | yes |
| Closing date error, v3 | 27.28 | 27.28 | yes |
| Closing date error, v3 Sonnet | 27.33 | 27.33 | yes |
| Closing date error, P1 median by deal type | 34.22 | 34.22 | yes |
| Closing date error, stated date | 37.54 | 37.54 | yes |
| Deals with a stated date | 13 | 13 | yes |
| Median by type minus v3 | 6.94 | 6.94 | yes |
| Filings | 1158 | 1158 | yes |
| Filings read by the model | 479 | 479 | yes |
| Events detected | 76 | 76 | yes |
| Events in the ground truth | 87 | 87 | yes |
| Detection rate | 87.36 | 87.36 | yes |
| Detected, tender amendment | 47 | 47 | yes |
| Events, tender amendment | 51 | 51 | yes |
| Detected, closing | 18 | 18 | yes |
| Events, closing | 18 | 18 | yes |
| Detected, vote | 9 | 9 | yes |
| Events, vote | 14 | 14 | yes |
| Detected, amendment | 2 | 2 | yes |
| Events, amendment | 3 | 3 | yes |
| Detected, termination | 0 | 0 | yes |
| Events, termination | 1 | 1 | yes |
| Updated values verified | 399 | 399 | yes |
| Updated values | 404 | 404 | yes |
| Updated values verified, rate | 98.76 | 98.76 | yes |
| Earnings 8-Ks flagged | 2 | 2 | yes |
| Earnings 8-Ks | 12 | 12 | yes |
| Monitor LLM spend | 2.30 | 2.30 | yes |
| Deals | 18 | 18 | yes |
| Monitor cost per deal | 0.128 | 0.128 | yes |
| Filings per deal, median | 46.50 | 46.50 | yes |
| Filings per deal, max | 312 | 312 | yes |
| Filings per deal, min | 18 | 18 | yes |
| Agent LLM minutes per deal | 1.60 | 1.60 | yes |
| Minutes per deal with the agent | 7.60 | 7.60 | yes |
| Minutes saved per deal | 18.40 | 18.40 | yes |
| Hours saved per 100 deals | 30.67 | 30.67 | yes |
| Review break-even, minutes | 24.40 | 24.40 | yes |
| Model bill: reading (v3 extraction) per deal | 2.04 | 2.04 | yes |
| Model bill: day-one run (reading plus memo) per deal | 5.00 | 5.00 | yes |
| Spread | 4.59 | 4.59 | yes |

**Mismatches.** I computed every figure from unrounded inputs. For each mismatch, the same formula with the intermediate figure rounded first:
- Minutes saved per deal, percent: 70.77 with rounding first (this is the deck's value, so the gap is rounding).
- Model bill: monitoring per deal: 12.78 with rounding first (this is the deck's value, so the gap is rounding).
- Model bill per deal: 17.78 with rounding first (this is the deck's value, so the gap is rounding).
- Model bill per 100 deals: 17.78 with rounding first (this is the deck's value, so the gap is rounding).
- Break-even break probability: 12.82 with rounding first (this is the deck's value, so the gap is rounding).
