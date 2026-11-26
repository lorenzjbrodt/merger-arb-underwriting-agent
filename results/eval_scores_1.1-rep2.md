# Evaluation of frozen pipeline 1.1-rep2: extraction versions against blind hand labels

Labels: `labels.csv` (20 deals). Agent runs: `eval/runs/1.1-rep2/`. Script: `eval/score.py --pipeline 1.1-rep2`.

| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 0 | n/a | n/a (0) | n/a | n/a | n/a (0) | n/a (0) | n/a | n/a | n/a (0) |
| v1 | 0 | n/a | n/a (0) | n/a | n/a | n/a (0) | n/a (0) | n/a | n/a | n/a (0) |
| v2 | 0 | n/a | n/a (0) | n/a | n/a | n/a (0) | n/a (0) | n/a | n/a | n/a (0) |
| v3 | 20 | 16.6 / 9.3 | 89% (193) | 100% | 98% | 58% (43) | 7% (27) | $0.0202 | 93.1 | 28.1 (18) |

Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) 37.5 days (13 deals with a stated date); P1's median by deal type 34.2 days (18 deals).

Per-field accuracy:

| Field | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| offer_price | n/a | n/a | n/a | 89% |
| consideration_type | n/a | n/a | n/a | 100% |
| structure | n/a | n/a | n/a | 100% |
| target_fee_usd_m | n/a | n/a | n/a | 100% |
| reverse_fee_usd_m | n/a | n/a | n/a | 85% |
| outside_date | n/a | n/a | n/a | 100% |
| hsr_required | n/a | n/a | n/a | 90% |
| other_approvals | n/a | n/a | n/a | 65% |
| financing_condition | n/a | n/a | n/a | 60% |
| go_shop_days | n/a | n/a | n/a | 100% |
| shareholder_vote | n/a | n/a | n/a | 100% |
