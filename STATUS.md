# Status (2026-11-25)

## What works

- **Pipeline (Milestone 1), frozen as version 1.1** (git tag `pipeline-1.1`). `python -m mua.run` and
  `streamlit run app/app.py` go from a ticker or CIK to a memo: EDGAR filings (8-K Item 1.01 with EX-2.1 and EX-99.1,
  tender-offer filings as links), section chunking (checked on 302 agreements), extraction v0-v3 on claude-haiku-5-5
  through Parley (v3 with native tool use and one verifier retry), the deterministic verifier (with one meaning rule),
  the timing tool, the return calculator with P1's coefficients, and a Sonnet 5.5 memo behind a numbers check. Replay
  mode (CLI `--replay`, app toggle) works without a key or network. 9 offline tests pass (`python -m pytest -q`),
  including the app in replay mode.
- **Demo deals (Milestone 2):** EA, Cidara, Kenvue, all four versions plus memo, recorded with pipeline 1.1 in
  `replays/`, memos in `results/memos/`, report and five failure examples in `results/prototype_runs.md`. v3 verified
  every value it gave on all three (52 of 52); v0 verified none. One extra dev deal (Couchbase) checked the go-shop rule.
- **Timing tool:** MAE 50.43 days on P1's 1,026 test deals with public inputs only (median by deal type 63.52; P1's
  model with licensed inputs 47.10); 6.28 days better than the parties' stated date on deals that state one
  (`results/timing_eval.md`).
- **Held-out evaluation (Milestone 3):** 20 stratified deals (`eval/deals.csv`, 18 closed), keyword-only packets
  (`eval/packets/`), `eval/labels_template.csv`, `eval/score.py` (tested with dummy labels, then deleted). Each frozen
  pipeline ran the 20 deals once: 1.0 (before the demo-deal verifier calibration) and 1.1. Label-free results
  (`results/eval_label_free_1.0.md`, `results/eval_label_free_1.1.md`):

  | Pipeline | Version | Values given / not stated per deal | Citation validity | Cost per deal (calls as if live) | LLM seconds per deal | Timing MAE, days (18 closed deals) |
  |---|---|---:|---:|---:|---:|---:|
  | 1.0 | v0 | 5.2 / 12.2 | 0% | $0.001 | 9 | 45.8 |
  | 1.0 | v1 | 16.2 / 8.4 | 93% | $0.104 | 42 | 37.7 |
  | 1.0 | v2 | 14.2 / 11.8 | 92% | $0.006 | 22 | 25.0 |
  | 1.0 | v3 | 16.9 / 9.2 | 96% | $0.021 | 97 | 26.6 |
  | 1.1 | v0 | 5.2 / 12.2 | 0% | $0.001 | 9 | 45.8 |
  | 1.1 | v1 | 16.2 / 8.4 | 94% | $0.104 | 42 | 37.7 |
  | 1.1 | v2 | 14.2 / 11.8 | 94% | $0.006 | 22 | 25.0 |
  | 1.1 | v3 | 16.9 / 9.2 | 97% | $0.020 | 96 | 27.3 |

  Timing benchmarks on the same closed deals: P1's median by deal type 34.2 days (18 deals); the parties' stated date 37.5 days (13 deals that state one).

## Evaluation discipline

The 20 evaluation deals are a held-out test set (the PM's rule, set mid-session). Every change so far came from the
demo deals, so there is no "v3.1 (after seeing test failures)" run; versions 1.0 and 1.1 sit in separate folders and
were each run once. What was visible before the rule (progress counts, label-free aggregates of partial runs, a scorer
test with three dummy rows that partly held real offer prices from memory, one in-place re-check of E01 that changed
no status) is listed in DECISIONS.md, decision 30. Next changes: develop on the demo and dev deals only (four used, up to
eight allowed), freeze as 1.2, run the 20 deals once.

## What does not work yet

- **Live filing downloads from `www.sec.gov` return 403** without a contact address in the User-Agent. A privacy guard
  in the build environment refused to write the account's e-mail into code or config, so it is not set. Exact fix,
  in the repo folder: add the line `SEC_USER_AGENT="Your Name your-email"` to `.env` (or export it in `~/.zshrc`).
  Until then documents come from Project 1's cache of public filings, i.e. deals announced 2024-2025 only.
- **No pending deal recorded:** all recorded and evaluation deals have closed, so their target prices are illustrative
  (labelled). The live-quote path (yfinance) was exercised only for the acquirer leg (KMB).
- **Accuracy, abstention precision and hallucination rate are not measured yet:** they need the blind hand labels
  (`eval/labels.csv`).

## Spend

LLM spend for the whole session (ledger `data/logs/llm_calls.jsonl`, estimated from token usage at list prices):
**$3.30**. By stage: v1 (whole agreements) $2.38, v3 agent $0.57, v2 $0.17, memos $0.16, v0 $0.02, model probe $0.01; the pipeline 1.1 evaluation pass cost about $0.01 because almost every request was a cache hit. The $4 cap was lifted mid-session; the guard now stops at $20 in total so that
at least $8 of the Parley balance (about $26.70 when the rule changed) stays unspent. Reruns cost nothing (disk cache).

## Open questions

1. Which terms must a person sign off before the memo goes to the investment committee? The verifier proves
   grounding and one meaning rule; other misreadings of the same kind (e.g. a target fee read from the buyer's fee
   definition) are not yet ruled out.
2. Should v1 stay in the ladder? It costs about $0.10 per deal (whole agreements exceed 100K tokens) and is not more
   often verified than v3.
3. Is an illustrative price acceptable for Demo Day, or should one pending 2026 deal be recorded live once
   `SEC_USER_AGENT` is set?

## Next steps

1. Label the 20 deals blind from the packets, then `python eval/score.py --pipeline 1.1` (and `--pipeline 1.0`).
2. Set `SEC_USER_AGENT`, record a pending 2026 deal live (`python -m mua.run --ticker <target> --record`) as the Demo
   Day replay; it doubles as a new dev deal.
3. Slides (5-10, on the agentic workflow) and the 2-minute video, from the app's replay mode and the evaluation tables.
