# Run-to-run stability: v3 on pipeline 1.1

The same v3 agent run three times on the 20 held-out deals with the same settings (claude-haiku-5-5, effort low, same prompts, tools and verifier): the original held-out run (`eval/runs/1.1/`) and two repeats that bypassed the response cache (`eval/runs/1.1-rep2/`, `1.1-rep3/`, `eval/run_eval.py --fresh`). Nothing was tuned between the runs. The repeats record code version 1.2 because they started before 1.3 was tagged; the extraction code is identical to tag pipeline-1.1 (1.2 changed only the live-quote path, which the eval runner does not use; 1.3 only the memo). Script: `eval/stability.py`.

## Identical values across the three runs

| Scope | Identical in all three runs |
|---|---:|
| Raw values, all 26 fields (520 cells) | 86.9% |
| Verifier status (pass / fail / not stated), all 26 fields | 93.5% |
| Scored answers, 11 labelled fields (220 cells) | 92.3% |
| Right or wrong, cells with a labelled value (193) | 92.7% (right in all three 167, wrong in all three 12, mixed 14) |
| Deals with all 11 scored answers identical | 8 of 20 |

## Accuracy per run

| Run | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.1 (original held-out run) | 89.6% (173/193) | 98.1% | 97.0% | 65.0% | 3.7% | $0.0204 | 96 |
| 1.1-rep2 (repeat, no cache) | 89.1% (172/193) | 100.0% | 97.9% | 58.1% | 7.4% | $0.0202 | 93 |
| 1.1-rep3 (repeat, no cache) | 92.7% (179/193) | 100.0% | 96.8% | 70.3% | 3.7% | $0.0212 | 102 |

Range of field accuracy: 89.1% to 92.7%, a spread of 3.6 points (7 of 193 label cells).

## By field

| Field | Same scored answer in all three runs | Differs: a value vs not stated | Differs: two different values |
|---|---:|---:|---:|
| offer_price | 20 of 20 | 0 | 0 |
| consideration_type | 18 of 20 | 0 | 2 |
| structure | 20 of 20 | 0 | 0 |
| target_fee_usd_m | 20 of 20 | 0 | 0 |
| reverse_fee_usd_m | 17 of 20 | 2 | 1 |
| outside_date | 20 of 20 | 0 | 0 |
| hsr_required | 19 of 20 | 1 | 0 |
| other_approvals | 13 of 20 | 5 | 2 |
| financing_condition | 16 of 20 | 4 | 0 |
| go_shop_days | 20 of 20 | 0 | 0 |
| shareholder_vote | 20 of 20 | 0 | 0 |

## Reading

- Run-to-run noise is real but smaller than sampling noise: field accuracy moves within 3.6 points across the three runs, while the 95% bootstrap interval of the headline run over deals is 85.9% to 93.3% (7.4 points wide). All three runs fall inside it.
- 14 of 193 labelled cells flip between right and wrong. The headline run (89.6%) is the middle of the three, so the reported result is not a lucky draw.
- Of the 17 scored cells that differ, 12 differ only between a value and "not stated", mostly on the judgement fields (approvals, financing, HSR) where the agent may abstain. 5 differ between two values that each passed the verifier: consideration_type (2), reverse_fee_usd_m (1), other_approvals (2). The verifier proves that a quote is genuine, not which of two grounded readings is right, so consideration type and the reverse fee join the approvals with a person (docs/deployment.md).
- Accuracy of verified values stays at 98.1% or higher in every run, and offer price, structure, target fee, outside date, go-shop days and shareholder vote gave the same answer in all three runs on every deal.
- Nothing was tuned on these runs. A majority over repeated runs would be a new version: developed on the dev deals and tested once as its own frozen version.

