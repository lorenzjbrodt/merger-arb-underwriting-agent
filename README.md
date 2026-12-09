# Deal Underwriting Agent for merger arbitrage

MIT 15.071 The AI Edge, Project 2 (Lorenz J. Brodt), built on Project 1
([merger-deal-break-prediction](https://github.com/lorenzjbrodt/merger-deal-break-prediction)).

**Problem.** On announcement day a merger-arbitrage PM usually has only the press release; the 100-page agreement
follows by 8-K within four business days. Today an analyst searches it by hand and asks a chat LLM about wording. Project 1 showed what to trust:
a timing model, the market price for break risk, a 31% loss for sizing. From a ticker or CIK the agent pulls both
from SEC EDGAR, extracts 26 terms with a section and a verbatim quote each, checks each quote in code, forecasts the
closing, prices the deal with Project 1's break model and writes a memo with every number from code. Its monitor
reads the day-one press release, then flags what each filing changes ([docs/monitoring.md](docs/monitoring.md),
[backtest](results/monitor_backtest_1.4.md)).

```mermaid
flowchart LR
  A[Ticker / CIK] --> B[EDGAR filings] --> C[sections]
  C <--> D{{v3 agent: search, read, submit}}
  D --> E[verifier: verbatim quotes] -->|failed fields, once| D
  E --> F[timing model] --> G[returns: P1 break model]
  G --> H{{memo prose}} --> I[memo check: numbers, break risk]
```

## Example: Schneider Electric buys PTC

![Source check page for the PTC deal: each value next to its marked quote in the merger agreement](docs/source_check_PTC.png)

The recorded run on PTC's merger agreement of October 4, 2026 (`python -m mua.run --replay PTC`) shows what the
agent hands to an analyst:

- **Terms.** 15 values, each with its section and a quote that a program found word for word in the filing (14 in
  the [merger agreement](https://www.sec.gov/Archives/edgar/data/857005/000119312526413124/d174191dex21.htm), 1 in the press release). The other 11 terms come back as "not stated" and stay with
  the analyst.
- **Agent run.** 39 searches, 37 sections read and 23 model calls for 2.61 cents. The check rejected one value on the
  first submission, and the agent corrected it on the second.
- **Pricing.** A gain of 4.59% if the deal closes ($205.00 offer against a $196.00 share price), a break
  probability of 2.62% against a break-even of 12.82%, and a forecast closing on June 2, 2027.

[docs/source_check_PTC.html](docs/source_check_PTC.html) puts every value next to its marked quote in the full
agreement, with search and a CSV export (download the file and open it in a browser).

## Setup

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env                      # PARLEY_API_KEY, SEC_USER_AGENT
git config core.hooksPath scripts/hooks   # blocks secrets and licensed data
```

## Usage

```bash
python -m mua.run --ticker PTC --version v3   # live: filings -> memo in data/runs/
python -m mua.run --replay PTC                # recorded run, no key or network
python -m mua.monitor --deal PTC --replay     # filing timeline (live without --replay)
streamlit run app/app.py                      # PM view and Monitor tab; opens on PTC
python scripts/source_check.py                # PTC values next to their quotes in the full agreement: docs/source_check_PTC.html
python -m pytest -q
```

## Results ([eval/README.md](eval/README.md))

- **89.6% field accuracy** (95% CI 85.9-93.3%) for v3 on 20 held-out deals; 98% of verified values are right.
  v1 (whole agreement in one prompt), the stronger AI baseline: 86.5%, not significantly lower. v3's
  gain is reliability: more valid quotes, a fifth of the cost, no failed deal.
- **$0.02 and under two minutes per deal** for extraction, about $0.05 with the memo.
- **Timing error of 50.4 days** on Project 1's 1,026 test deals from public inputs, against 63.5 for the median by
  deal type.

## Limits

- The verifier proves grounding, not meaning: approvals, financing, go-shop, consideration type and reverse fees
  stay with a person ([docs/deployment.md](docs/deployment.md)).
- Break risk is the market's (in Project 1 no model beat the day-1 spread); loss and topping odds are historical.
- Twenty deals, labelled blind by a reviewer model, cannot separate differences of a few points. I checked five by
  hand, not blind, with no agreement rate ([eval/README.md](eval/README.md)).

## Code map

`mua/` pipeline and monitor · `app/` · `eval/` · `results/` · [DECISIONS.md](DECISIONS.md) · [STATUS.md](STATUS.md).
Licensed data never enters the repo (`scripts/license_scan.py`): the timing model trained on it stays in the
git-ignored `models/local/`; the repo ships a synthetic stand-in.
