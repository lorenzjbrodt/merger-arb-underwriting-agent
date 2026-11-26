# Timing tool: evaluation on Project 1's test period

Time to closing for completed core deals, trained on deals announced 2001-2018 and tested on 2019-2025 exactly as in Project 1 (3,148 / 1,026 completed deals). Inputs: only what the agent can obtain at announcement from public sources (the terms P1's LLM read from EDGAR, the stated expected closing, structure, consideration, deal size, industry, FRED market context; no Capital IQ financials). Prediction in days = exp(predicted log days). Computed locally from licensed data; only these aggregates are stored. Script: `scripts/train_timing.py`.

| Forecast (same 1,026 deals) | MAE, days |
|---|---:|
| This timing tool (public inputs) | **50.43** |
| P1 final product model (also uses Capital IQ / Compustat features) | 47.10 (published 47.10) |
| P1 final model without the stated date | 52.68 |
| Median by deal type (tender offer / merger) | 63.52 (published 63.52) |

Difference to P1's product model: +3.33 days, 95% bootstrap interval over deals [+1.95, +4.78]. Against the median by deal type: -13.09 [-15.76, -10.40].

**Deals with a stated expected closing** (807): this tool 40.15 days, the parties' stated date 46.43, P1's product model 39.82; this tool minus the stated date -6.28 [-8.99, -3.72].

Median absolute error 25.7 days; 55% of deals within 30 days; R2 on log days 0.487. 80% interval (conformal): covers 78% of test deals (9% closed faster, 13% slower), median width 112 days.

Model: LightGBM, 12 leaves x 400 trees, chosen by time-ordered CV on 2015-2018. Most important inputs (gain): tender, guide_days, guide_hi_days, log_value, target_vote, guide_lo_days, mkt_vix, mkt_equity_ret_3m, reg_hsr, mkt_vix_chg_30d.

The public repo ships a stand-in with the same inputs trained on P1's synthetic sample (156 made-up deals); its forecasts are not meaningful, and the app says which model is loaded.
