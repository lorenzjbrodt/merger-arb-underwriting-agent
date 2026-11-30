# Evaluation of frozen pipeline 1.1-rep3: extraction versions against blind labels

Labels: `labels.csv` (20 deals). Agent runs: `eval/runs/1.1-rep3/`. Script: `eval/score.py --pipeline 1.1-rep3`.

| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 20 | 5.3 / 11.6 | 26% (193) | n/a | 0% | 17% (160) | 0% (27) | $0.0009 | 9.2 | 45.8 (18) |
| v1 | 20 | 16.8 / 9.2 | 89% (193) | 100% | 93% | 58% (43) | 7% (27) | $0.0916 | 42.1 | 26.8 (18) |
| v2 | 20 | 13.4 / 11.2 | 72% (193) | 99% | 94% | 33% (79) | 4% (27) | $0.0060 | 23.2 | 26.4 (18) |
| v3 | 20 | 17.1 / 8.9 | 93% (193) | 100% | 97% | 70% (37) | 4% (27) | $0.0212 | 101.5 | 28.7 (18) |

Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) 37.5 days (13 deals with a stated date); P1's median by deal type 34.2 days (18 deals).

Per-field accuracy:

| Field | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| offer_price | 21% | 89% | 89% | 89% |
| consideration_type | 50% | 100% | 95% | 100% |
| structure | 45% | 100% | 95% | 100% |
| target_fee_usd_m | 5% | 100% | 65% | 100% |
| reverse_fee_usd_m | 8% | 92% | 46% | 100% |
| outside_date | 0% | 100% | 75% | 100% |
| hsr_required | 40% | 75% | 55% | 90% |
| other_approvals | 10% | 60% | 45% | 80% |
| financing_condition | 30% | 75% | 55% | 70% |
| go_shop_days | 0% | 100% | 0% | 100% |
| shareholder_vote | 45% | 100% | 95% | 100% |
