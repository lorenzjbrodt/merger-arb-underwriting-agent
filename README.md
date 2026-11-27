# Deal Underwriting Agent for merger arbitrage

MIT 15.071 The AI Edge, Project 2 (Lorenz J. Brodt), built on Project 1
([merger-deal-break-prediction](https://github.com/lorenzjbrodt/merger-deal-break-prediction)).

**Problem.** When a merger is announced, a merger-arbitrage PM has hours to read a 100-page agreement and size a
position. Project 1 showed what to trust: a model for timing, the market price for break risk, a 31% loss for sizing.
This agent does the reading. From a ticker or CIK it pulls the agreement and press release from SEC EDGAR, extracts 26
terms with a section and a verbatim quote each, checks every quote in code, forecasts the closing date, prices the
deal with Project 1's break model and writes a one-page memo whose numbers all come from code. Then it monitors each
new filing to the closing and flags what changed ([docs/monitoring.md](docs/monitoring.md), [backtest](results/monitor_backtest_1.4.md)).

```mermaid
flowchart LR
  A[Ticker / CIK] --> B[EDGAR filings] --> C[sections]
  C <--> D{{v3 agent: search, read, submit}}
  D --> E[verifier: verbatim quotes] -->|failed fields, once| D
  E --> F[timing model] --> G[returns: P1 break model]
  G --> H{{memo prose}} --> I[memo check: numbers, break risk]
```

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
python -m mua.monitor --deal PTC --replay     # filing timeline since the announcement (drop --replay for live)
streamlit run app/app.py                      # PM view, "behind the scenes" and Monitor tab; opens on PTC
python -m pytest -q
```

## Results ([eval/README.md](eval/README.md))

- **89.6% field accuracy** (95% CI 85.9-93.3%) for the v3 agent on 20 held-out deals; 98% of the values
  that pass the verifier are right.
- **$0.02 and under two minutes per deal** for extraction, about $0.05 with the memo. Sonnet costs ten times as much for a
  non-significant +1.6 points.
- **Timing error of 50.4 days** on Project 1's 1,026 test deals with public inputs only, against 63.5 for the median by
  deal type.

## Limits

- The verifier proves grounding, not meaning: approvals, financing, go-shop, consideration type and reverse fees
  stay with a person ([docs/deployment.md](docs/deployment.md)).
- Break risk is the market's (Project 1: no model beat the day-1 spread); loss and topping odds are historical averages.
- Twenty deals, labelled blind by a separate reviewer model, cannot separate differences of a few points; a blind
  hand spot check of five deals is pending.

## Code map

`mua/` pipeline (edgar, chunking, retrieval, schema, extract, verifier, timing, returns, memo, pipeline, run) ·
`app/app.py` · `eval/` (deals, packets, labels, runner, scorer, statistics) · `scripts/` · `replays/` · `results/` ·
`docs/deployment.md` · [DECISIONS.md](DECISIONS.md) · [STATUS.md](STATUS.md). Licensed data never enters the repo
(history scanned by `scripts/license_scan.py`): the timing model trained on it stays in the git-ignored
`models/local/`; the repo ships a synthetic stand-in.
