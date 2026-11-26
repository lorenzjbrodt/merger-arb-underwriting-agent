"""Merger arbitrage deal underwriting agent."""

# Frozen pipeline versions are evaluated once on the 20 held-out deals (eval/runs/<version>/).
# 1.0  code as of 2026-11-25 20:19, before the verifier calibration on the demo deals
# 1.1  + verifier: whole cited section, section references exempt, window-shop meaning rule (demo deals only)
# 1.2  + live quotes skip today's unfinished bar (NaN close); found on the dev-deal tickers KMB and MRK
# 1.3  + memo only: P1's break probability against the break-even in code and in the summary; three memo-check rules
PIPELINE_VERSION = "1.3"
