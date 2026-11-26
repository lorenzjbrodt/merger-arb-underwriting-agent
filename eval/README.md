# Evaluation kit (blind hand labels)

20 US public-target deals announced 2024-2025 with a merger agreement (EX-2.x) on EDGAR, chosen by
`eval/select_deals.py` (fixed seed) from the public filings available locally, stratified by a keyword heuristic:
6 one-step merger / cash, 5 one-step merger / stock, 3 one-step merger / mixed, 6 tender offer / cash. 18 of the 20
closed according to EDGAR (completion 8-K, else Form 25 or 15), so the timing tool can be checked on them. The three
development deals (EA, Cidara, Kenvue) are excluded. `deals.csv` holds public identifiers only; its `stratum_hint`
comes from keywords and is **not** a label.

**Held-out test set.** Nothing is developed or debugged on these deals: prompts, tools and verifier rules change only
on the demo and dev deals. The pipeline is frozen before an evaluation run, and each frozen version runs the 20 deals
once into its own folder, `eval/runs/<pipeline version>/<deal_id>/<extraction version>.json` (1.0 and 1.1 so far;
see DECISIONS.md 29-30).

## Labeling (do this before opening `eval/runs/`)

1. Open `eval/packets/E01.html` … `E20.html`. Each packet shows the press release opening and, per field, the
   passages found by plain keyword search (no AI) with their section numbers, plus links to the filing on EDGAR.
2. Fill one row per deal in a copy of `eval/labels_template.csv` saved as **`eval/labels.csv`**. Leave a cell blank
   only if you did not label it (blank cells are skipped, not scored).
3. Run `python eval/score.py --pipeline 1.1` (and `--pipeline 1.0`) → `results/eval_scores_<version>.md` and `.json`.
   Until `eval/labels.csv` exists the scorer writes only the label-free metrics (`results/eval_label_free_<version>.md`).

| Column | Value |
|---|---|
| `offer_price` | headline value per target share in USD as stated (cash price; for stock or mixed deals the per-share value the press release states), e.g. `56.50`; `not stated` |
| `consideration_type` | `cash`, `stock` or `mixed` |
| `structure` | `one_step_merger` or `tender_offer` |
| `target_fee_usd_m` | termination fee payable by the target, USD millions (the standard fee, not a reduced go-shop fee); `not stated` |
| `reverse_fee_usd_m` | fee payable by the buyer, USD millions; `none` if the agreement has none |
| `outside_date` | outside / end date before extensions, `YYYY-MM-DD`; `not stated` |
| `hsr_required` | `yes` / `no` (HSR waiting period is a closing condition); `not stated` |
| `other_approvals` | names of other required approvals separated by `;` (foreign antitrust, CFIUS, FCC, Federal Reserve, …), or `none` |
| `financing_condition` | `yes` if closing depends on the buyer's financing, `no` if the agreement says it does not; `not stated` |
| `go_shop_days` | length of the go-shop in days; `none` if there is no go-shop |
| `shareholder_vote` | `yes` / `no`: is a vote of the target's shareholders required (no for a Section 251(h) merger after a tender offer) |

## What is scored (`eval/score.py`)

Per extraction version (v0 model alone, v1 long context, v2 retrieval, v3 agent): field accuracy (exact for
categories and yes/no, money within 1%, same date, same number of days), accuracy of the values that passed the
verifier, citation validity (quote verbatim in the cited section), abstention precision (the agent's "not stated" is
right), hallucination rate (a value where the label says not stated / none), cost and LLM seconds per deal, and the
timing error on closed deals against the stated date and P1's median by deal type.

`eval/run_eval.py` produced the agent runs before any label existed. The scorer was tested on three deals with dummy
labels, which were then deleted.
