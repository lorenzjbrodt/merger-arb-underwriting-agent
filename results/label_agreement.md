# Label agreement: second labeler vs. `eval/labels.csv`

A second, independent labeler (Claude, separate session) labelled all 20 held-out deals into
`eval/labels_model2.csv` from the packets, the full merger agreements and press releases (local EDGAR cache; one
press release, E20, fetched live from EDGAR), with a verbatim quote or a search note per label in
`eval/labels_model2_evidence.md`. `eval/labels.csv`, `eval/labels_evidence.md`, `eval/spotcheck_lorenz.csv`,
`eval/runs/` and `results/` were not opened before the labels were final.

Comparison: `.venv/bin/python eval/spotcheck.py labels_model2.csv`, i.e. the scorer's own parsing and comparison rules
(money within 1%, same date, same go-shop days, categories exact; `other_approvals` compared as required yes/no, not by
name; two absent cells — "not stated"/"none" — count as agreement).

## Agreement

**220 of 220 cells (100%) over 20 deals; 0 disagreements.**

| Field | Agreement |
|---|---:|
| offer_price | 20/20 |
| consideration_type | 20/20 |
| structure | 20/20 |
| target_fee_usd_m | 20/20 |
| reverse_fee_usd_m | 20/20 |
| outside_date | 20/20 |
| hsr_required | 20/20 |
| other_approvals | 20/20 |
| financing_condition | 20/20 |
| go_shop_days | 20/20 |
| shareholder_vote | 20/20 |

## Disagreements

Deals outside the blind hand check (E01, E04-E06, E10-E20): none.

Deals in the pending blind hand check, counts only: E02 0, E03 0, E07 0, E08 0, E09 0.

## Caveats

- Both label sets follow the same written conventions (CVRs excluded, reciprocal buyer fees counted, expense
  reimbursements not counted, approvals in non-public schedules counted, window-shop = none). Full agreement shows the
  labels are reproducible under those conventions; it does not test the conventions themselves.
- `other_approvals` is scored as yes/no, so the named approvals (e.g. schedule-only approvals in E05, E06, E14, E19)
  were not compared by name.
- Judgment calls that the conventions did not settle outright, all with the second labeler's reasoning in the evidence
  file (deals outside the blind hand check only): E04 HSR `no` (condition covers "Review Laws" generally, deal
  possibly not HSR-reportable); E06 reverse fee = reciprocal $32.7m rather than the $40m additional fee; E17 offer
  price `not stated` (press release gives no per-share value).
