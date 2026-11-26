# Deal Underwriting Agent for merger arbitrage

MIT 15.071 The AI Edge, Project 2 (Lorenz J. Brodt). Builds on Project 1 ([merger-deal-break-prediction](https://github.com/lorenzjbrodt/merger-deal-break-prediction)).

**Problem.** When a deal is announced, a merger-arbitrage PM must read a 100-page merger agreement and decide within
hours. Project 1 showed what to trust: a model for timing, the market price for break risk, a 31% loss for sizing.
This agent does the reading: from a ticker or CIK it finds the agreement and press release on SEC EDGAR, extracts 26
terms with a section citation and a verbatim quote each, has a deterministic verifier check every quote, forecasts the
closing date, prices the deal with P1's market-implied break model, and writes a one-page memo whose numbers all come
from code. The LLM only reads and writes; the arithmetic is Python.

```mermaid
flowchart LR
  A[Ticker / CIK] --> B[find_filings<br/>8-K, EX-2.1, EX-99.1]
  B --> C[chunk at articles<br/>and sections]
  C --> D{{extract_terms v3<br/>Haiku 5.5 agent}}
  D <-->|search_agreement / read_section| C
  D -->|submit_terms| E[verifier<br/>quote verbatim, numbers]
  E -->|failed fields, once| D
  E --> F[timing tool<br/>LightGBM, public inputs]
  E --> G[return calculator<br/>P1 market logistic, 31.21% loss]
  F --> G --> H{{write_memo<br/>Sonnet 5.5, prose only}}
  H --> I[memo check<br/>numbers = code]
  I -->|ship / rewrite once / human review| J[memo MD + JSON]
```

**Version ladder** (same deal, same verifier): v0 model alone (deal name only), v1 whole agreement in the prompt,
v2 hybrid retrieval (TF-IDF + bge-small, RRF) with [S1] citations, v3 tool-using agent with a verifier retry.

## Setup

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env              # PARLEY_API_KEY=sk-parley-..., SEC_USER_AGENT="Your Name your-email"
git config core.hooksPath scripts/hooks   # commit guard: secrets, data/, licensed tables, big CSVs
```

A Parley key is sent to `https://parley.api.mit.edu` (an `ANTHROPIC_API_KEY` also works). Every LLM response is cached
in `data/llm_cache/`, so reruns are free; a ledger in `data/logs/` refuses calls beyond `MUA_BUDGET_USD` (default $20,
set to keep a reserve on the Parley account). Without `SEC_USER_AGENT`,
`www.sec.gov` refuses filing downloads; the code then reads public filings that Project 1 cached (`MUA_P1_ROOT`).

## Usage

```bash
python -m mua.run --ticker XYZ --version v3                     # live: filings -> memo (data/runs/<deal>/memo.md)
python -m mua.run --cik 712515 --date 2025-09-29 --versions v0,v1,v2,v3 --as-of 2025-09-30 --assume-spread 0.012 --record
python -m mua.run --replay PTC                                  # recorded run: no key, no network
streamlit run app/app.py                                        # PM view left, "Behind the scenes" right; replay opens on PTC
python -m pytest -q                                             # offline tests, incl. the app in replay mode
```

## Evaluation status

- **Recorded deals** ([results/prototype_runs.md](results/prototype_runs.md)): three closed demo deals, EA (cash
  merger), Cidara (tender offer) and Kenvue (cash + stock), plus the **live Demo Day deal PTC** (Schneider Electric,
  $205 cash, pending; run 2026-11-25 at the $196.00 close, spread 4.59%). v0 invents or declines; v3 verified all 67
  values it gave; failure examples with diagnoses in the same file.
- **Timing tool** ([results/timing_eval.md](results/timing_eval.md)), P1's split (train 2001-2018, test 2019-2025,
  1,026 deals): MAE 50.43 days with public inputs only, vs 63.52 for the median by deal type and 46.43 vs 40.15 for the
  stated date on deals that state one; P1's model with licensed features reaches 47.10.
- **Held-out evaluation** ([eval/README.md](eval/README.md)): 20 stratified 2024-2025 deals (18 closed), never used
  for development; each frozen pipeline (1.0, 1.1, 1.2; git tags `pipeline-1.x`) ran them once. **Labels:** written
  blind by a separate reviewer model (not the session that built the agent) from the keyword packets and the filings,
  one verbatim quote per label, conventions in [eval/labels_evidence.md](eval/labels_evidence.md); a blind hand spot
  check of 5 deals is pending (`eval/spotcheck.py`). Pipeline 1.1 (193 labelled values, 27 "not stated"/"none" cells):

| Version | Field accuracy | Accuracy of verified values | Citation validity | Abstention precision | Hallucination rate | Cost per deal |
|---|---:|---:|---:|---:|---:|---:|
| v0 model alone | 25.4% | n/a | 0.0% | 16.5% | 0.0% | $0.001 |
| v1 long context | 86.5% | 99.4% | 93.8% | 54.3% | 7.4% | $0.104 |
| v2 retrieval | 76.7% | 99.3% | 93.7% | 37.1% | 3.7% | $0.006 |
| v3 agent | 89.6% | 98.1% | 97.0% | 65.0% | 3.7% | $0.020 |

  Timing on the 18 closed deals: v3's terms give a forecast 27.3 days off on average, against
  34.2 for P1's median by deal type and 37.5 for the stated date (13 deals). Of v3's 17
  disagreements in the 15 deals outside the spot check, 13 are conventions (an implicit "no", approvals in non-public
  schedules), 2 are real errors and 2 are wrong values with genuine quotes:
  [results/eval_error_analysis_1.1.md](results/eval_error_analysis_1.1.md).

## Limitations and risks

- The verifier proves grounding plus a few narrow meaning rules (a 45-day "window shop" once passed as a go-shop);
  other misreadings are possible, so a person signs off on the key terms.
- Break risk is the market's (P1: no model beat the day-1 spread); the 31.21% loss and topping odds are P1 averages.
- The three closed demo deals carry labelled illustrative prices; PTC uses the last complete close. The memo prose can
  frame correct numbers poorly (PTC's summary weighs the raw market-implied 14.8% against the break-even, not the 2.6%
  calibrated P(break)).
- Licensed data (Capital IQ, CRSP, Compustat) never enters this repo: the timing model trained on it stays in
  `models/local/` (git-ignored); the repo ships a stand-in trained on P1's synthetic rows, and the app says which is loaded.

Code map: `mua/` (edgar, chunking, retrieval, schema, extract, verifier, timing, returns, memo, pipeline, run),
`app/app.py`, `eval/`, `scripts/` (probe, P1 export, timing training, report), `replays/`, `results/`,
[DECISIONS.md](DECISIONS.md), [STATUS.md](STATUS.md).
