# Evaluation of frozen pipeline 1.0: extraction versions against blind hand labels

**No hand labels yet** (`eval/labels.csv` missing): only the metrics that need no label are filled in (20 deals); accuracy, abstention precision and hallucination rate wait for the labels. Agent runs: `eval/runs/1.0/`. Script: `eval/score.py --pipeline 1.0`.

| Version | Deals | Values given / not stated per deal | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal | Timing MAE, days (closed deals) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 | 20 | 5.2 / 12.2 | n/a (0) | n/a | 0% | n/a (0) | n/a (0) | $0.0009 | 9.0 | 45.8 (18) |
| v1 | 20 | 16.2 / 8.4 | n/a (0) | n/a | 93% | n/a (0) | n/a (0) | $0.1040 | 42.1 | 37.7 (18) |
| v2 | 20 | 14.2 / 11.8 | n/a (0) | n/a | 92% | n/a (0) | n/a (0) | $0.0065 | 22.4 | 25.0 (18) |
| v3 | 20 | 16.9 / 9.2 | n/a (0) | n/a | 96% | n/a (0) | n/a (0) | $0.0206 | 97.2 | 26.6 (18) |

Timing benchmarks on the same closed deals: stated date (midpoint of the window read by v3) 37.5 days (13 deals with a stated date); P1's median by deal type 34.2 days (18 deals).

Per-field accuracy:

| Field | v0 | v1 | v2 | v3 |
|---|---:|---:|---:|---:|
| offer_price | n/a | n/a | n/a | n/a |
| consideration_type | n/a | n/a | n/a | n/a |
| structure | n/a | n/a | n/a | n/a |
| target_fee_usd_m | n/a | n/a | n/a | n/a |
| reverse_fee_usd_m | n/a | n/a | n/a | n/a |
| outside_date | n/a | n/a | n/a | n/a |
| hsr_required | n/a | n/a | n/a | n/a |
| other_approvals | n/a | n/a | n/a | n/a |
| financing_condition | n/a | n/a | n/a | n/a |
| go_shop_days | n/a | n/a | n/a | n/a |
| shareholder_vote | n/a | n/a | n/a | n/a |
