# Agent ladder: pipeline 1.1 on the 20 held-out deals

Criteria in rows, extraction versions in columns. Every row except the range is the original held-out run (`eval/runs/1.1/`), the reported primary result; 95% intervals from 10,000 deal-level bootstrap draws (`results/eval_stats_1.1.md`). The range comes from that run plus two repeats without the response cache (`results/eval_stability_1.1.md`) and measures spread only. The Sonnet column is the pre-registered model ablation of v3 (`results/eval_ablation_sonnet_1.1.md`), run once. claude-haiku-5-5 at effort low unless noted; 193 label cells with a value, 27 labelled "not stated" or "none". Script: `eval/ladder.py`.

| Criterion | v0 model alone | v1 long context | v2 retrieval | v3 agent (Haiku) | v3 agent (Sonnet, ablation) |
|---|---:|---:|---:|---:|---:|
| Field accuracy (primary run) [95% CI] | **25.4%** [13.8, 37.8] | **86.5%** [75.5, 93.8] | **76.7%** [71.6, 81.9] | **89.6%** [85.9, 93.3] | **91.2%** [87.5, 94.8] |
| Range of field accuracy over 3 runs | 25.4% to 26.4% (1.0 points) | 86.5% to 91.7% (5.2 points) | 72.0% to 76.7% (4.7 points) | 89.1% to 92.7% (3.6 points) | n/a (one run) |
| Verified values right | n/a | 99.4% | 99.3% | 98.1% | 99.4% |
| Citation validity | 0.0% | 93.8% | 93.7% | 97.0% | 98.8% |
| Abstention precision | 16.5% | 54.3% | 37.1% | 65.0% | 62.8% |
| Hallucination rate | 0.0% | 7.4% | 3.7% | 3.7% | 0.0% |
| Cost per deal | $0.0009 | $0.1040 | $0.0065 | $0.0204 | $0.1987 |
| LLM seconds per deal | 9 | 42 | 22 | 96 | 53 |

**Sensitivity without E19** (19 deals; original, rep2, rep3): v1 91.3%, 91.8%, 89.1%; v3 89.6%, 89.1%, 92.3%. McNemar v3 vs v1 on the original run without E19: 5 against 8, p = 0.58. v1's 0% on E19 in the original run came from its 8,000-token output limit (the JSON was cut off at about 378,000 input tokens); I left the limit unchanged because it was set before the labels existed. The truncation did not recur in rep2 or rep3. Details: `results/eval_stability_1.1.md`.

n/a: the criterion does not apply. v0 returns no verified value, so the accuracy of verified values is undefined; the Sonnet ablation ran once, so it has no range.

**Definitions** (`eval/score.py`). Field accuracy: share of label cells with a value that the version got right (money within 1%, same date, same go-shop days, categories exact). Verified values right: the same, counted only over values that passed the verifier. Citation validity: share of given values whose quote is verbatim in the cited section. Abstention precision: share of the version's "not stated" answers that the label confirms. Hallucination rate: share of cells labelled "not stated" or "none" where the version gave a value. Cost and LLM seconds per deal: the extraction calls of the run (the original run's figures as recorded when each call was first made).

