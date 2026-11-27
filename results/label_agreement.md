# Label agreement: second labeler vs. `eval/labels.csv`

A second, independent labeler (Claude, separate session) labelled all 20 held-out deals into
`eval/labels_model2.csv` from the packets, the full merger agreements and press releases (local EDGAR cache; one
press release, E20, fetched live from EDGAR), with a verbatim quote or a search note per label in
`eval/labels_model2_evidence.md`. `eval/labels.csv`, `eval/labels_evidence.md`, the hand-check file then planned
(`eval/spotcheck_lorenz.csv`, empty and since deleted), `eval/runs/` and `results/` were not opened before the labels
were final.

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

None, in any of the 20 deals (E01-E20).

Hand review of five deals: "I worked through five deals (E02, E03, E07, E08, E09) by hand. For each of the 11 terms I
searched the merger agreement and the press release, read the passages and decided the value myself (about 15 minutes
per deal). I then pasted individual passages into an AI chat to clarify legal wording I was unsure about (about 5
minutes) and finished by double-checking every value against the text (5 to 7 minutes). In total this took about 25
to 27 minutes per deal. The review was not blind, and no agreement rate was recorded." It is therefore not a third
label set and does not enter the agreement above.

## Caveats

- Both label sets follow the same written conventions (CVRs excluded, reciprocal buyer fees counted, expense
  reimbursements not counted, approvals in non-public schedules counted, window-shop = none). Full agreement shows the
  labels are reproducible under those conventions; it does not test the conventions themselves.
- `other_approvals` is scored as yes/no, so the named approvals (e.g. schedule-only approvals in E05, E06, E14, E19)
  were not compared by name.
- Judgment calls that the conventions did not settle outright, all with the second labeler's reasoning in the evidence
  file: E02 shareholder vote `yes` (approval by the majority holder's written consent); E04 HSR `no` (condition
  covers "Review Laws" generally, deal possibly not HSR-reportable); E06 reverse fee = reciprocal $32.7m rather than
  the $40m additional fee; E08 reverse fee = $1.0m, the first step of a fee that rises to $2.0m after the Second
  Extended Termination Date; E08 HSR `no` (the offer conditions name only foreign antitrust approvals); E17 offer
  price `not stated` (press release gives no per-share value).
