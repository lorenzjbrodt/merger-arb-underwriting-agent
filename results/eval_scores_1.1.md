# Evaluation of frozen pipeline 1.1: extraction versions against blind hand labels

Labels: `labels.csv` (20 deals). Agent runs: `eval/runs/1.1/`. Script: `eval/score.py --pipeline 1.1`.

| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 20 | 5.2 / 12.2 | 25% (193) | n/a | 0% | 16% (164) | 0% (27) | $0.0009 | 9.0 | 45.8 (18) |
| v1 | 20 | 16.2 / 8.4 | 87% (193) | 99% | 94% | 54% (46) | 7% (27) | $0.1040 | 42.1 | 37.7 (18) |
| v2 | 20 | 14.2 / 11.8 | 77% (193) | 99% | 94% | 37% (70) | 4% (27) | $0.0065 | 22.4 | 25.0 (18) |
| v3 | 20 | 16.9 / 9.2 | 90% (193) | 98% | 97% | 65% (40) | 4% (27) | $0.0204 | 95.9 | 27.3 (18) |

Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) 37.5 days (13 deals with a stated date); P1's median by deal type 34.2 days (18 deals).

Per-field accuracy:

| Field | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| offer_price | 26% | 79% | 89% | 89% |
| consideration_type | 50% | 95% | 100% | 90% |
| structure | 50% | 95% | 100% | 100% |
| target_fee_usd_m | 5% | 95% | 65% | 100% |
| reverse_fee_usd_m | 8% | 85% | 54% | 92% |
| outside_date | 0% | 95% | 75% | 100% |
| hsr_required | 35% | 80% | 60% | 85% |
| other_approvals | 5% | 65% | 60% | 75% |
| financing_condition | 25% | 80% | 60% | 65% |
| go_shop_days | 0% | 100% | 0% | 100% |
| shareholder_vote | 45% | 95% | 100% | 100% |
