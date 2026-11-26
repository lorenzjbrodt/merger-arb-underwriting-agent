# Model ablation: v3 with claude-sonnet-5-5 instead of claude-haiku-5-5 (pipeline 1.1)

Pre-registered and run once: the same 20 held-out deals, the same agent, prompts, tools, verifier and effort (low); only the model changes. Runs in `eval/runs/1.1-sonnet/`, scored by `eval/score.py` (`results/eval_scores_1.1-sonnet.md`); intervals and the paired test as in `eval/stats.py` (10,000 deal-level resamples, seed 15071). The headline result stays Haiku on pipeline 1.1.

| v3 on pipeline 1.1 | Field accuracy [95% CI] | Accuracy of verified values [95% CI] | Citation validity [95% CI] | Abstention precision | Hallucination rate | Cost per deal | LLM seconds per deal |
|---|---|---|---|---:|---:|---:|---:|
| claude-haiku-5-5 (headline) | 89.6% [85.9%, 93.3%] | 98.1% [95.2%, 100.0%] | 97.0% [95.5%, 98.5%] | 65.0% | 3.7% | $0.020 | 96 |
| claude-sonnet-5-5 | 91.2% [87.5%, 94.8%] | 99.4% [98.2%, 100.0%] | 98.8% [97.6%, 99.7%] | 62.8% | 0.0% | $0.199 | 53 |

Paired on the same 193 label cells: Sonnet minus Haiku +1.6 points of field accuracy [-2.6, +5.8]; discordant cells 8 (only Sonnet right) / 5 (only Haiku right), McNemar exact p = 0.58. Not significant.

**Reading.** Sonnet is slightly ahead on field accuracy, verified values and citation validity, gives no value where the label says none, and is about twice as fast; its abstention precision is slightly lower. None of the differences is distinguishable from noise on 20 deals (the paired test above; the other intervals overlap), and it costs about 10 times as much per deal ($3.97 for the 20 deals against $0.41). At the fund's volume both are cheap next to an analyst's hour; the case for Sonnet would be speed and a lower review load, and it needs a larger sample to show it.

