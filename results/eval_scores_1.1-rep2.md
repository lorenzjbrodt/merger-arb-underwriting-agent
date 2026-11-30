# Evaluation of frozen pipeline 1.1-rep2: extraction versions against blind labels

Labels: `labels.csv` (20 deals). Agent runs: `eval/runs/1.1-rep2/`. Script: `eval/score.py --pipeline 1.1-rep2`.

| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 20 | 5.5 / 10.1 | 26% (193) | n/a | 0% | 17% (157) | 0% (27) | $0.0009 | 9.4 | 45.8 (18) |
| v1 | 20 | 17.2 / 8.8 | 92% (193) | 100% | 94% | 69% (36) | 7% (27) | $0.0681 | 42.1 | 27.9 (18) |
| v2 | 20 | 14.4 / 11.6 | 76% (193) | 99% | 94% | 37% (70) | 4% (27) | $0.0041 | 23.2 | 25.4 (18) |
| v3 | 20 | 16.6 / 9.3 | 89% (193) | 100% | 98% | 58% (43) | 7% (27) | $0.0202 | 93.1 | 28.1 (18) |

Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) 37.5 days (13 deals with a stated date); P1's median by deal type 34.2 days (18 deals).

Per-field accuracy:

| Field | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| offer_price | 21% | 89% | 89% | 89% |
| consideration_type | 50% | 100% | 100% | 100% |
| structure | 50% | 100% | 100% | 100% |
| target_fee_usd_m | 5% | 100% | 65% | 100% |
| reverse_fee_usd_m | 8% | 92% | 62% | 85% |
| outside_date | 0% | 100% | 75% | 100% |
| hsr_required | 35% | 85% | 60% | 90% |
| other_approvals | 10% | 70% | 50% | 65% |
| financing_condition | 40% | 80% | 60% | 60% |
| go_shop_days | 0% | 100% | 0% | 100% |
| shareholder_vote | 40% | 100% | 100% | 100% |
