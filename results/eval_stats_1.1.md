# Uncertainty of the held-out results, pipeline 1.1

20 deals; 95% intervals from 10,000 deal-level bootstrap resamples (seed 15071); script `eval/stats.py`. Each resample draws 20 deals with replacement and pools the cells of the drawn deals, so the intervals reflect that cells of one deal are not independent.

| Version | Field accuracy [95% CI] | Accuracy of verified values [95% CI] | Citation validity [95% CI] |
|---|---|---|---|
| v0 | 25.4% [13.8%, 37.8%] | n/a | 0.0% [0.0%, 0.0%] |
| v1 | 86.5% [75.5%, 93.8%] | 99.4% [98.0%, 100.0%] | 93.8% [91.7%, 96.0%] |
| v2 | 76.7% [71.6%, 81.9%] | 99.3% [97.8%, 100.0%] | 93.7% [91.0%, 96.1%] |
| v3 | 89.6% [85.9%, 93.3%] | 98.1% [95.2%, 100.0%] | 97.0% [95.5%, 98.5%] |

Paired comparisons on the same label cells:

| Comparison | Field accuracy difference [95% CI, paired deal bootstrap] | Discordant cells (v3 right / other right) | McNemar exact p |
|---|---|---|---|
| v3 vs v1 | +3.1 points [-4.1, +14.3] | 14 / 8 (of 193) | 0.286 |
| v3 vs v2 | +13.0 points [+6.2, +19.6] | 31 / 6 (of 193) | 4.13e-05 |

## Reading

- **v3 vs v1:** not significant at the 5% level (McNemar p = 0.286; the paired deal-level interval includes zero).
- **v3 vs v2:** significant at the 5% level (McNemar p = 4.13e-05; the paired deal-level interval excludes zero).
- The interval for v1 (75.5% to 93.8%) is about twice as wide as v3's (85.9% to 93.3%): v1's worst deal scores 0.0% (its whole-document reply could not be used), v3's worst 77.8%. Without that one deal v1 and v3 would be close.
- Accuracy of verified values is 98-99% for v1-v3 and its intervals overlap: once a value passes the verifier it is almost always right, and the versions differ mainly in how many values they give and get verified.
- Citation validity is not compared with a paired test, because each version cites a different set of values.
- McNemar treats the label cells as independent although cells of one deal are correlated; the paired deal bootstrap does not, and is the more cautious of the two. With 20 deals, the paired interval for v3 vs v1 is about 18 points wide, so differences of a few points cannot be told apart from noise.

