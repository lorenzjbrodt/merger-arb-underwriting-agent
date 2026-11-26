# Error analysis: v3 (pipeline 1.1) against the held-out labels

Every cell where the v3 agent of frozen pipeline 1.1 (`eval/runs/1.1/`) disagrees with `eval/labels.csv`
(sha256 `1b096ef7ea494f50bda8138aafd1c5b66554a2b92850adaa8a3cb85f8196d4fc`), compared with the scorer's own rules
(`eval/score.py`: exact categories and yes/no, money within 1%, same date, same number of go-shop days).

- 20 deals x 11 fields = 220 label cells. v3 disagrees on **21**: 20 labelled values it missed or got wrong (field
  accuracy 173 / 193 = 89.6%) and 1 value given where the label says none (hallucination rate 1 / 27 = 3.7%).
- **17** of the 21 are in the 15 deals analysed below. **4** are in E02, E03, E07, E08 and E09, which are left out
  until `eval/spotcheck_lorenz.csv` exists: the hand spot check of those five deals is running blind.
- Held-out rule: nothing in the pipeline, the prompts or the verifier changes because of this analysis. A fix that
  it motivates would have to be labelled "after seeing test failures" and evaluated as its own frozen version.

| Category | Count | Cells |
|---|---:|---|
| (a) Abstention on an implicit "no" | 9 | E04 hsr, E04 financing, E05 financing, E10 hsr, E10 financing, E13 hsr, E13 financing, E18 financing, E20 financing |
| (b) Approval only in a non-public schedule | 4 | E05, E06, E14, E19 other_approvals |
| (c) Real error | 2 | E17 financing_condition, E20 offer_price |
| (d) Definitional question | 0 | |
| (e) Wrong value that passed the verifier | 2 | E01 go_shop_days, E18 consideration_type |
| Not shown (spot-check deals) | 4 | |

## (a) Abstention on an implicit "no" (9)

The label is "no" because the closing or offer conditions contain no such condition (marked as evidence by absence
in `eval/labels_evidence.md`), or because a clause implies it (E04). The agent's rules say null means "not stated"
and forbid inferring from what is typical, so it abstained. No quote, since the agent gave no value.

| Deal | Field | Label | Agent value | Agent quote |
|---|---|---|---|---|
| E04 | hsr_required | no | not stated | — |
| E04 | financing_condition | no | not stated | — |
| E05 | financing_condition | no | not stated | — |
| E10 | hsr_required | no | not stated | — |
| E10 | financing_condition | no | not stated | — |
| E13 | hsr_required | no | not stated | — |
| E13 | financing_condition | no | not stated | — |
| E18 | financing_condition | no | not stated | — |
| E20 | financing_condition | no | not stated | — |

E10 and E13 are bank mergers: the agreements never mention HSR. E04's only HSR mention is a filing duty "regardless
of whether the Transactions are reportable" under HSR; its financing "no" rests on a sufficient-funds representation.
The gap is a convention: the labels read "absent from the conditions" as no, the agent's contract reads it as not stated.

## (b) Approval only in a non-public schedule (4)

The agreement makes closing depend on approvals named only in a disclosure schedule that is not filed. The labels
count these as "yes" (convention 7 in `eval/labels_evidence.md`). v3 found the schedule clause and returned the foreign
approvals as not stated, with that clause as its quote; the scored "no" comes from `cfius_required = false`, which
passed the verifier although its quote does not mention CFIUS (booleans carry no number to check).

| Deal | Field | Label | Agent value | Agent quote |
|---|---|---|---|---|
| E05 | other_approvals | Consents of Governmental Entities in Company Disclosure Letter Schedule 4.4; TSX approval of share listing | no (CFIUS false; foreign approvals and sector regulators not stated) | "the Consents from Governmental Entities shall have been obtained, and the filings and petitions with Governmental Entities shall have been made, in each case as set forth on Schedule 4.4 of the Company Disclosure Letter." |
| E06 | other_approvals | clearances and approvals in Company Disclosure Schedule 5.7(a) and others required by Regulatory Law | no (CFIUS false; others not stated) | "those clearances and approvals set forth on Section 5.7(a) of the Company Disclosure Schedule" |
| E14 | other_approvals | other Antitrust Law consents in jurisdictions in Company Disclosure Schedule 7.01(c) | no (CFIUS false; others not stated) | "all consents required under any other Antitrust Law of the jurisdictions set forth on Section 7.01(c) of the Company Disclosure Schedule shall have been obtained" |
| E19 | other_approvals | approvals listed in Buyer Disclosure Letter 7.1(d)(ii) | not stated (all three agent fields) | — |

E05's label also lists the TSX approval of the share listing, a public condition that the agent's schema does not
treat as a regulatory approval; the schedule consents alone already make the label "yes".

## (c) Real errors (2)

| Deal | Field | Label | Agent value | Agent quote | What went wrong |
|---|---|---|---|---|---|
| E17 | financing_condition | no | not stated | — | The agreement says it outright: "obtaining the Financing is not a condition to the obligations of the parties". v3 missed it. |
| E20 | offer_price | 13.00 | not stated | — | The value is in the press release (0.6500 CVBF shares "or $13.00 per HTBK share"), filed six days before the 8-K that carries the agreement. `find_filings` looks for the press release only within two days of the agreement's filing, so it never reached the agent: an input gap, not a reading error. |

## (d) Definitional questions (0)

None. The closest case, E18's cash plus CVR, is settled by the schema itself (mixed means cash and stock), so it is
listed under (e).

## (e) Wrong values that passed the verifier (2)

| Deal | Field | Label | Agent value | Agent quote | Why the verifier passed it |
|---|---|---|---|---|---|
| E01 | go_shop_days | none | 35 days (end 2024-05-12) | "prior to 11:59 p.m. (New York City time) on May 12, 2024 (the “First Period Expiration Time”)" (Section 1.01, definition of "Excluded Party") | The quote is verbatim and holds the date. The meaning rule of 1.1 rejects window-shop quotes only by their words, and "Excluded Party" is on its list of go-shop terms; this agreement never says "window shop". Section 6.02 bars any solicitation from signing ("the Company shall not ..."), so the first period is a window-shop with a reduced fee, not a go-shop: the same failure as EA's in development, missed here by the narrow rule. |
| E18 | consideration_type | cash | mixed | "a price per Share of $14.50 net to the seller in cash" | The verifier checks that the category is allowed and the quote is verbatim, not that the quote supports the category. The quote says cash; "mixed" came from the contingent value right, which pays cash. |

## Disputed labels

None. Each of the 17 cells above was checked against the agreement or the press release, and the label holds in
every case: E01 has no go-shop (Section 6.02 forbids solicitation), E04, E10 and E13 have no HSR condition, the four
"yes" labels in (b) rest on the schedule clauses the agent itself quoted, E17 and E18 have no financing condition
(E17 says so), E18 pays cash plus a cash CVR, and E20's $13.00 is stated in its press release. Cells in the five
spot-check deals were not examined.

## Reading

13 of the 17 disagreements (a and b) come from conventions rather than misreading: what "no" means for a condition
that is simply absent, and how to score approvals hidden in a schedule. The 4 others are the errors that matter for a
PM: a missed explicit statement (E17), a press release outside the search window (E20), and two wrong values with
genuine quotes (E01, E18), which is the failure mode a verifier built on grounding cannot see and a person must sign off.
