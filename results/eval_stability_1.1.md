# Run-to-run stability: v0 to v3 on pipeline 1.1

Each extraction version ran three times on the 20 held-out deals with the same settings (claude-haiku-5-5, effort low, same prompts, tools and verifier): the original held-out run (`eval/runs/1.1/`) and two repeats that bypassed the response cache (`eval/runs/1.1-rep2/`, `1.1-rep3/`, `eval/run_eval.py --fresh`). The original run stays the reported result (accuracy, intervals, McNemar tests in `results/eval_stats_1.1.md`); the repeats measure spread only, and nothing was tuned on them. The v3 repeats ran on 2026-11-25 (code version 1.2), the v0, v1 and v2 repeats on 2026-11-30 (code version 1.4); the extraction code is identical to tag pipeline-1.1 in both (later versions changed the live-quote path, the memo and the monitor). Script: `eval/stability.py`.

## Field accuracy per run

Field accuracy on the 193 label cells with a value; same rules as `eval/score.py`.

| Version | Original | Rep2 | Rep3 | Min | Median | Max | Range | Cells that flip |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 model alone | 25.4% (49) | 26.4% (51) | 25.9% (50) | 25.4% | 25.9% | 26.4% | 1.0 points | 34 of 193 |
| v1 long context | 86.5% (167) | 91.7% (177) | 89.1% (172) | 86.5% | 89.1% | 91.7% | 5.2 points | 18 of 193 |
| v2 retrieval | 76.7% (148) | 76.2% (147) | 72.0% (139) | 72.0% | 76.2% | 76.7% | 4.7 points | 12 of 193 |
| v3 agent | 89.6% (173) | 89.1% (172) | 92.7% (179) | 89.1% | 89.6% | 92.7% | 3.6 points | 14 of 193 |

A cell flips when it is right in one run and wrong in another.

## Lowest per-deal accuracy in each run

| Version | Run | Deal | Accuracy | Reason (from the run record) |
|---|---|---|---:|---|
| v0 model alone | original | E04 Terran Orbital Corp | 0.0% | no usable reply: no JSON in the reply (no JSON object in the reply) |
| v0 model alone | rep2 | E01 Apartment Income REIT Corp. | 0.0% | no usable reply: no JSON in the reply (no JSON object in the reply) |
| v0 model alone | rep3 | E01 Apartment Income REIT Corp. | 0.0% | every field returned as not stated |
| v1 long context | original | E19 Warner Bros. Discovery, Inc. | 0.0% | reply cut off at the 8,000-token output cap at 378,014 input tokens; no field could be read |
| v1 long context | rep2 | E20 HERITAGE COMMERCE CORP | 60.0% | 11 values passed, 1 failed, 14 not stated |
| v1 long context | rep3 | E20 HERITAGE COMMERCE CORP | 60.0% | 11 values passed, 1 failed, 14 not stated |
| v2 retrieval | original | E01 Apartment Income REIT Corp. | 60.0% | 15 values passed, 0 failed, 11 not stated |
| v2 retrieval | rep2 | E01 Apartment Income REIT Corp. | 60.0% | 15 values passed, 0 failed, 11 not stated |
| v2 retrieval | rep3 | E07 Enfusion, Inc. | 0.0% | reply cut off at the 8,000-token output cap at 36,748 input tokens; no field could be read |
| v3 agent | original | E13 GUARANTY BANCSHARES INC /TX/ | 77.8% | 13 values passed, 1 failed, 12 not stated |
| v3 agent | rep2 | E13 GUARANTY BANCSHARES INC /TX/ | 77.8% | 13 values passed, 1 failed, 12 not stated |
| v3 agent | rep3 | E13 GUARANTY BANCSHARES INC /TX/ | 77.8% | 14 values passed, 1 failed, 11 not stated |

## Sensitivity: v1 and v3 without E19

In the original run v1 scored 0% on E19 (Warner Bros. Discovery) because its single reply hit the 8,000-token output limit: the agreement and press release came to about 378,000 input tokens, and the JSON was cut off before any field could be parsed. I left the limit unchanged: it was set in the first prototype commit (bf10018, 2026-11-25 20:23), before the labels existed (eval/labels.csv, 21:20 the same day), and changing it now would be tuning on the test set. It did not recur: in rep2 and rep3 v1's reply on E19 stayed under the cap. No other v1 reply used the whole cap in any run.

| Version | Original | Rep2 | Rep3 |
|---|---:|---:|---:|
| v1 long context, 19 deals without E19 | 91.3% | 91.8% | 89.1% |
| v3 agent, 19 deals without E19 | 89.6% | 89.1% | 92.3% |

McNemar v3 vs v1 on the original run without E19 (183 label cells): v3 right and v1 wrong 5, v1 right and v3 wrong 8, exact p = 0.58 (all 20 deals: 14 against 8, p = 0.29). This is a sensitivity check; the reported result stays the original run on all 20 deals.

## Cost and LLM seconds per deal

| Version | Cost per deal (original, rep2, rep3) | LLM seconds per deal (original, rep2, rep3) |
|---|---|---|
| v0 model alone | $0.0009, $0.0009, $0.0009 | 9, 9, 9 |
| v1 long context | $0.1040, $0.0681, $0.0916 | 42, 42, 42 |
| v2 retrieval | $0.0065, $0.0041, $0.0060 | 22, 23, 23 |
| v3 agent | $0.0204, $0.0202, $0.0212 | 96, 93, 102 |

The original run's figures are those recorded when each call was first made: its v0, v1 and v2 replies came from the response cache of the 1.0 run (same prompts; 1.1 only re-checked them with the calibrated verifier). The repeats made every call anew (no response cache hit). Their lower v1 and v2 cost comes from the API's prompt cache: rep2 and rep3 ran at the same time with identical prompts, so one often read the long prompt from the other's cache, which is billed at a fraction of the input price. The prompt cache does not change the reply; the original run's cost is the reference for a single run.

## Other metrics per run

| Version | Run | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate |
|---|---|---:|---:|---:|---:|
| v0 model alone | original | n/a | 0.0% | 16.5% | 0.0% |
| v0 model alone | rep2 | n/a | 0.0% | 17.2% | 0.0% |
| v0 model alone | rep3 | n/a | 0.0% | 16.9% | 0.0% |
| v1 long context | original | 99.4% | 93.8% | 54.3% | 7.4% |
| v1 long context | rep2 | 100.0% | 93.9% | 69.4% | 7.4% |
| v1 long context | rep3 | 100.0% | 93.1% | 58.1% | 7.4% |
| v2 retrieval | original | 99.3% | 93.7% | 37.1% | 3.7% |
| v2 retrieval | rep2 | 99.3% | 94.5% | 37.1% | 3.7% |
| v2 retrieval | rep3 | 99.2% | 94.4% | 32.9% | 3.7% |
| v3 agent | original | 98.1% | 97.0% | 65.0% | 3.7% |
| v3 agent | rep2 | 100.0% | 97.9% | 58.1% | 7.4% |
| v3 agent | rep3 | 100.0% | 96.8% | 70.3% | 3.7% |

## Identical values across the three runs

| Scope | v0 model alone | v1 long context | v2 retrieval | v3 agent |
|---|---:|---:|---:|---:|
| Raw values, all 26 fields | 81.2% | 86.7% | 89.2% | 86.9% |
| Verifier status (pass, fail, not stated), all 26 fields | 53.7% | 89.4% | 89.4% | 93.5% |
| Scored answers, 11 labelled fields (220 cells) | 78.2% | 90.0% | 94.1% | 92.3% |
| Right in all three, of 193 | 32 | 161 | 137 | 167 |
| Wrong in all three, of 193 | 127 | 14 | 44 | 12 |
| Deals with all 11 scored answers identical | 7 of 20 | 11 of 20 | 12 of 20 | 8 of 20 |

## By field: deals with the same scored answer in all three runs

| Field | v0 model alone | v1 long context | v2 retrieval | v3 agent |
|---|---:|---:|---:|---:|
| offer_price | 11 | 18 | 20 | 20 |
| consideration_type | 15 | 19 | 19 | 18 |
| structure | 13 | 19 | 19 | 20 |
| target_fee_usd_m | 19 | 19 | 20 | 20 |
| reverse_fee_usd_m | 20 | 19 | 18 | 17 |
| outside_date | 20 | 19 | 20 | 20 |
| hsr_required | 15 | 15 | 19 | 19 |
| other_approvals | 11 | 14 | 14 | 13 |
| financing_condition | 13 | 17 | 19 | 16 |
| go_shop_days | 20 | 20 | 20 | 20 |
| shareholder_vote | 15 | 19 | 19 | 20 |

## Reading

- **The lower rungs hold in every run:** v0 below v2, v2 below both v1 and v3. v1 and v3 overlap: v1 runs from 86.5% to 91.7%, v3 from 89.1% to 92.7%. The 95% bootstrap interval of v3's original run over deals is 85.9% to 93.3%.
- **v3's lead over v1 rests on E19.** Without E19, v1 scores 91.3% against v3's 89.6% in the original run (McNemar p = 0.58), and v1 is ahead in two of the three runs. On accuracy the two are not distinguishable; what separates them is that v1's single call can fail on a whole deal, while v3's worst deal stays at 77.8% in every run, plus v3's citation validity and cost.
- **Truncation is a failure mode of the single-call versions, not of very long inputs only.** Replies that used the whole output cap: v1 original E19 (378,014 input tokens); v2 rep3 E07 (36,748 input tokens). v3 reads the agreement in short passages over many turns and submits through a tool call, so no single reply has to carry the whole extraction; it never lost a deal in the three runs, though its loop has no guard against a reply cut off at its own 12,000-token cap.
- **Spread by version:** v0 1.0 points, v1 5.2 points, v2 4.7 points, v3 3.6 points (smallest v0, largest v1).
- **v1's lowest deal per run:** original E19 0.0% (reply cut off at the 8,000-token output cap at 378,014 input tokens; no field could be read); rep2 E20 60.0% (11 values passed, 1 failed, 14 not stated); rep3 E20 60.0% (11 values passed, 1 failed, 14 not stated).
- **v3 detail:** of the 17 scored v3 cells that differ, 12 differ only between a value and "not stated"; 5 differ between two values that each passed the verifier: consideration_type (2), reverse_fee_usd_m (1), other_approvals (2). The verifier proves that a quote is genuine, not which of two grounded readings is right, so those fields stay with a person (docs/deployment.md).
- Nothing was tuned on these runs. A majority over repeated runs would be a new version: developed on the dev deals and tested once as its own frozen version.

