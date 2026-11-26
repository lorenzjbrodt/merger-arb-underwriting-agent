# Hand labels for the 20 held-out deals: evidence

Labelled on 2026-11-25 by a separate reviewer model (Claude, in the planning chat, not the Claude Code session that built the agent). The labelling was blind: it used only the packets (`eval/packets/`), the cached filings (merger agreement EX-2.1 and press release EX-99.x) and, where the press release sits in a separate filing, that release on EDGAR (URLs below). `eval/runs/` and `results/eval_*` were not opened. `labels.csv` was frozen before any scoring: sha256 `1b096ef7ea494f50bda8138aafd1c5b66554a2b92850adaa8a3cb85f8196d4fc`.

Every label below has the passage it rests on. A quote is verbatim from the named document (whitespace collapsed). An italic line marks evidence by absence, for example a closing-conditions list that has no such condition.

## Conventions beyond eval/README.md

- **offer_price:** the cash price per share. For stock or mixed deals it is the $ per share the press release states. A value computed from the exchange ratio is not used, so E17 is `not stated`. For CVR deals it is the upfront cash only (E08, E11, E18).
- **target_fee:** the standard fee, not a reduced window-shop or go-shop fee.
- **reverse_fee:** any termination fee the buyer pays, including reciprocal fees in bank deals (E10, E20). Expense reimbursements are excluded (E17).
- **outside_date:** the initial date, before any extension.
- **hsr_required:** `yes` only if an HSR waiting period is a closing or offer condition.
- **other_approvals:** `yes` if a closing or offer condition requires any government approval besides HSR. This includes approvals listed only in a non-public disclosure schedule (E02, E03, E05, E06, E08, E14, E19).
- **financing_condition:** `no` when the agreement says so, or when its closing or offer conditions contain no financing condition. No deal here has one.
- **go_shop_days:** counted only where the target may actively solicit. A window-shop counts as `none` (E01). Days run from the agreement date to the end of the go-shop (E04: 2024-08-15 to 2024-09-13, 29 days).
- **shareholder_vote:** `no` for a tender offer followed by a Section 251(h) merger. `yes` when approval comes by written consent of a majority holder (E02).

## Judgment calls most open to dispute

1. **E02 shareholder_vote = yes.** Huatai's written consent was delivered at signing, so there is no meeting and no vote risk.
2. **E04 hsr_required = no.** The deal appears not to be HSR-reportable. The condition is instead the absence of a DOJ or FTC investigation.
3. **E06 reverse_fee = 32.7.** Getty also owes a $40m "Parent Additional Termination Fee" if it terminates for insufficient funds.
4. **E08 reverse_fee = 1.0.** It is $1.0m after the first extended termination date and $2.0m after the second, plus any increase amount.
5. **E17.** offer_price is `not stated` (the release gives an exchange ratio and a 15% premium but no $ value). reverse_fee is `none` (Parent owes only an expense reimbursement, capped at $5m).
6. **E12 hsr_required = no.** Annex A has no HSR condition, and the agreement mentions HSR forms only "if any".
7. **Schedule-based other_approvals = yes.** The condition names a disclosure schedule whose contents are not public.

## Spot check

E02, E03, E07, E08 and E09 were drawn with `random.Random(15071).sample` over E01–E20. Relabel them blind from the packets into `eval/spotcheck_lorenz.csv`, then run `python eval/spotcheck.py`.

## E01 · Apartment Income REIT Corp.

agreement 2024-04-07; window-shop only (Excluded Party bids before 2024-05-12 get a $92m fee), not a go-shop; End Date extendable

| field | label | evidence |
|---|---|---|
| offer_price | 39.12 | …“right to receive an amount in cash equal to $39.12 per share (such amount of cash per share, as may”… (agreement) |
| consideration_type | cash | …“right to receive an amount in cash equal to $39.12 per share (such amount of cash per share, as may”… (agreement) |
| structure | one_step_merger | …“(a) Required Approvals. The Required Company Stockholder Approval shall have been obtained. (b) No Injunction. No Governmental”… (agreement) |
| target_fee_usd_m | 183 | …““Company Termination Fee” means an amount in cash equal to $183,000,000. “Confidentiality Agreement” means that certain Confidentiality Agreement, dated as of March 3, 2024 between”… (agreement) |
| reverse_fee_usd_m | 550 | …“or Section 8.01(i), then Parent shall pay, or cause to be paid, to the account or accounts designated by the Company an amount equal to $550,000,000 (the “Parent Termination Fee”)”… (agreement) |
| outside_date | 2024-10-07 | …“Company or Parent, if the Closing shall not have occurred on or before 5:00 p.m. (Eastern Time) on October 7, 2024 (as extended, the “End Date”)”… (agreement) |
| hsr_required | no | *no "HSR" or "Hart-Scott" anywhere in the agreement; §7.01 conditions are only stockholder approval and no injunction* |
| other_approvals | none | …“(a) Required Approvals. The Required Company Stockholder Approval shall have been obtained. (b) No Injunction. No Governmental Authority of competent jurisdiction shall”… (agreement) |
| financing_condition | no | …“that their obligations hereunder, including Parent’s and Merger Sub’s obligations to consummate the Merger, are not subject to, or conditioned on, Parent’s or Merger Sub’s receipt of financing”… (agreement) |
| go_shop_days | none | …““Excluded Party” means any Person or group of Persons from whom the Company or any of its Representatives has received a written bona fide Acquisition Proposal after the execution of this Agreement and prior to 11:59 p.m. (New York City time) on May 12, 2024 (the”… (agreement) |
| shareholder_vote | yes | …“Approval” means the approval of the Merger, by the affirmative vote of the holders of at least two-thirds of the outstanding shares of the Company Common Stock”… (agreement) |

## E02 · AssetMark Financial Holdings, Inc.

agreement 2024-04-25; stockholder approval by written consent of majority holder Huatai delivered at signing (no meeting); approvals beyond HSR are listed in a non-public schedule

| field | label | evidence |
|---|---|---|
| offer_price | 35.25 | …“AssetMark stockholders will receive $35.25 per share in cash, which represents a total equity valuation of approximately $2.7 billion.”… (press release) |
| consideration_type | cash | …“AssetMark stockholders will receive $35.25 per share in cash, which”… (press release) |
| structure | one_step_merger | …“(a) the Company Stockholder Approval shall have been obtained and, if obtained by Written Consent, the Information Statement shall have been mailed to the”… (agreement) |
| target_fee_usd_m | 80.76087 | …“Parent (or its designees) in immediately available funds $80,760,870 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 161.52174 | …“to be paid to the Company in immediately available funds $161,521,740 (the “Parent Termination Fee”)”… (agreement) |
| outside_date | 2025-05-01 | …“the Merger has not been consummated on or before May 1, 2025 (as such date may be extended pursuant to Section 11.03 or”… (agreement) |
| hsr_required | yes | …“(c) any applicable waiting period (and any extension thereof) under the HSR Act relating to the Merger shall have expired or been terminated”… (agreement) |
| other_approvals | FINRA (Rule 1017 change of control); Required Statutory Approvals in Company Disclosure Schedule 9.01(d) | …“approval, waiver, clearance, authorization or permission of a Governmental Authority set forth on Section 9.01(d) of the Company Disclosure Schedule (the “Required Statutory Approvals”) shall have been made, obtained or”… (agreement) |
| financing_condition | no | …“the consummation of any debt or equity financing in connection with the transactions contemplated hereby shall not be a condition to the obligation of Parent and Merger Sub to consummate”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“Immediately upon receipt of such written consent, duly executed by the Majority Stockholders (the “Written Consent”)”… (agreement) |

## E03 · Envestnet, Inc.

agreement 2024-07-11; antitrust laws and other approvals sit in non-public schedule 9.1 (HSR filing required within 15 business days)

| field | label | evidence |
|---|---|---|
| offer_price | 63.15 | …“Envestnet shareholders will receive $63.15 in cash for each share of common stock they own. The”… (press release) |
| consideration_type | cash | …“Envestnet shareholders will receive $63.15 in cash for each share”… (press release) |
| structure | one_step_merger | …“(a) the Company Shareholder Approval has been obtained;”… (agreement) |
| target_fee_usd_m | 90.65 | …““Company Termination Fee” means $90,650,000. “Confidentiality Agreement” means the Confidentiality Agreement, dated as of April 18, 2024, between the”… (agreement) |
| reverse_fee_usd_m | 220 | …““Parent Termination Fee” means $220,000,000. “Party” and “Parties” have the respective meanings set forth in the preamble. “Paying Agent” has the”… (agreement) |
| outside_date | 2025-01-11 | …“if the Closing has not yet occurred by 5:00 p.m. on January 11, 2025 (the “Outside Date”); provided, that the right to terminate this Agreement under this Section 10.1(b)(ii) shall not be available”… (agreement) |
| hsr_required | yes | …“the Company and Parent shall submit the notifications required under the HSR Act relating to the Transactions within fifteen (15) Business Days”… (agreement) |
| other_approvals | FINRA (CMA); approvals and non-disapprovals in Company Disclosure Schedule 9.1 Part II | …“(ii) the approvals and prior written non-disapprovals from the Governmental Entities set forth on Part II of Section 9.1 of the Company Disclosure Schedules have been obtained;”… (agreement) |
| financing_condition | no | …“their obligations to consummate the Transactions, are not in any way conditioned or contingent upon or otherwise subject to Parent’s and Merger Sub’s consummation of any financing arrangement”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …““Company Shareholder Approval” means the affirmative vote, in favor of the approval of the Agreement and Merger, of the holders of a majority of the voting power of the shares”… (agreement) |

## E04 · Terran Orbital Corp

agreement 2024-08-15; go-shop with active solicitation to 2024-09-13 = 29 days; no HSR waiting-period condition (deal apparently not HSR-reportable; condition is no pending DOJ/FTC investigation); reverse fee is the $1.68m Parent Regulatory Termination Fee; no press release in the filing

| field | label | evidence |
|---|---|---|
| offer_price | 0.25 | …“right to receive $0.25 per Share in cash, without interest (the”… (agreement) |
| consideration_type | cash | …“right to receive $0.25 per Share in cash”… (agreement) |
| structure | one_step_merger | …“(a) the Stockholder Approval shall have been obtained;”… (agreement) |
| target_fee_usd_m | 1.68 | …“a fee of $1,680,000 in cash (the “Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 1.68 | …“Parent shall pay to Company a fee of $1,680,000 (the “Parent Regulatory Termination Fee”)”… (agreement) |
| outside_date | 2025-02-14 | …“if the Closing has not occurred on or before February 14, 2025”… (agreement) |
| hsr_required | no | …“amended, the Clayton Act of 1914, as amended, and the Federal Trade Commission Act, as amended, and any other U.S. or state antitrust law regardless of whether the Transactions are reportable under the Hart-Scott-Rodino Antitrust Improvements Act of 1976”… (agreement) |
| other_approvals | FCC (Telecommunications Applications); Governmental Approvals under Review Laws | …“(e) approval of the Telecommunications Applications shall have been obtained”… (agreement) |
| financing_condition | no | …“Parent and Merger Sub currently have, and will have on the Closing Date, sufficient funds available (through credit arrangements or otherwise) to pay the Merger Consideration and”… (agreement) |
| go_shop_days | 29 | …“on September 13, 2024 (the “No-Shop Period Start Date”), the Company, its Subsidiaries and their respective Representatives shall have the right to (i) solicit, initiate, facilitate and encourage”… (agreement) |
| shareholder_vote | yes | …“(a) the Stockholder Approval shall have been obtained;”… (agreement) |

## E05 · Stronghold Digital Mining, Inc.

agreement 2024-08-21; 2.52 Bitfarms shares per share; both fees payable in cash and/or Bitcoin

| field | label | evidence |
|---|---|---|
| offer_price | 6.02 | …“Each Stronghold share will receive 2.52 shares of Bitfarms Ltd, representing a consideration per share of $6.02”… (press release) |
| consideration_type | stock | …“100% of Stronghold Digital Mining, Inc. (“Stronghold”) in an all-stock transaction”… (press release) |
| structure | one_step_merger | …“(a) Company Stockholder Approval. The Company Stockholder Approval shall have been obtained”… (agreement) |
| target_fee_usd_m | 5 | …““Company Termination Fee” means $5,000,000, payable in cash and/or Bitcoin as”… (agreement) |
| reverse_fee_usd_m | 12.5 | …““Parent Termination Fee” means $12,500,000, payable in cash and/or Bitcoin as”… (agreement) |
| outside_date | 2025-05-21 | …“on or before 5:00 p.m. New York, New York time, on May 21, 2025 (such date being the “End Date”)”… (agreement) |
| hsr_required | yes | …“(d) Regulatory Approval. (i) Any waiting period applicable to the Transactions under the HSR Act shall have been terminated or shall have expired”… (agreement) |
| other_approvals | Consents of Governmental Entities in Company Disclosure Letter Schedule 4.4; TSX approval of share listing | …“(ii) the Consents from Governmental Entities shall have been obtained, and the filings and petitions with Governmental Entities shall have been made, in each case as set forth on Schedule 4.4”… (agreement) |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …““Company Stockholder Approval” means the adoption of this Agreement by the holders of a majority of the outstanding shares”… (agreement) |

## E06 · Shutterstock, Inc.

agreement 2025-01-06; election of cash $28.84870, 13.67237 Getty shares, or mixed, subject to proration; Parent also owes a $40m Parent Additional Termination Fee on an insufficient-funds termination

| field | label | evidence |
|---|---|---|
| offer_price | 28.8487 | …“i. $28.84870 per share in cash for each share of Shutterstock common stock they own; ii. 13.67237 shares of Getty Images common stock”… (press release) |
| consideration_type | mixed | …“ii. 13.67237 shares of Getty Images common stock for each share of Shutterstock common stock they own; or iii. a mixed”… (press release) |
| structure | one_step_merger | …“(a) Stockholder Approval. The Company Stockholder Approval and the Parent Stockholder Approval shall have been obtained”… (agreement) |
| target_fee_usd_m | 32.7 | …““Company Termination Fee” means thirty two million seven hundred thousand dollars ($32,700,000)”… (agreement) |
| reverse_fee_usd_m | 32.7 | …““Parent Termination Fee” means thirty two million seven hundred thousand dollars ($32,700,000), in cash. “Parent Additional Termination Fee” means forty million dollars ($40,000,000), in cash. Anything”… (agreement) |
| outside_date | 2026-01-06 | …“not have occurred on or prior to 11:59 p.m., Eastern Time, on January 6, 2026 (the “Initial End Date”)”… (agreement) |
| hsr_required | yes | …“(d) Regulatory Approval. (i) Any waiting period applicable to the Transactions under the HSR Act shall have expired or been terminated”… (agreement) |
| other_approvals | clearances and approvals in Company Disclosure Schedule 5.7(a) and others required by Regulatory Law | …“(ii) those clearances and approvals set forth on Section 5.7(a) of the Company Disclosure Schedule, along with any other consents or approvals by any Governmental Entity that are required”… (agreement) |
| financing_condition | no | …“their obligations to consummate the Transactions, are not subject to, or conditioned on, the receipt or availability of any funds or financing”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“The affirmative vote of the holders of a majority of the issued and outstanding shares of Company Common Stock in favor of the adoption of this Agreement (the “Company Stockholder Approval”)”… (agreement) |

## E07 · Enfusion, Inc.

agreement 2025-01-10; $5.85 cash + $5.40 in Clearwater stock per share; the filing's EX-99.1 is a voting agreement, the press release is EX-99.2

| field | label | evidence |
|---|---|---|
| offer_price | 11.25 | …“Enfusion shareholders will receive consideration equal to $11.25 per share consisting of $5.85 per share in cash and $5.40 per share in Clearwater Class A Common Stock”… (tm251420d1_ex99-2.htm) |
| consideration_type | mixed | …“delivered in an approximately equal mix of cash and stock”… (tm251420d1_ex99-2.htm) |
| structure | one_step_merger | …“Subject to Section 7.01(e), the obligation of each party hereto to consummate the Mergers is subject to the satisfaction or, to the extent permitted by Applicable Law, waiver by such party, at or prior to Closing, of the”… (agreement) |
| target_fee_usd_m | 52.325 | …““Company Termination Fee” means an amount equal to $52,325,000”… (agreement) |
| reverse_fee_usd_m | none | *no fee payable by Parent: only the Company Termination Fee is defined* |
| outside_date | 2025-07-09 | …“party, if the Closing has not occurred on or before 11:59 p.m., New York City time, on July 9, 2025 (such time, the “End Date”)”… (agreement) |
| hsr_required | yes | …“(c) the applicable waiting period (and any extension thereof) applicable to the Mergers under the HSR Act, and any agreement with any Governmental Authority not to consummate the Merger, shall have expired or been validly terminated (the”… (agreement) |
| other_approvals | none | …“(c) the applicable waiting period (and any extension thereof) applicable to the Mergers under the HSR Act, and any agreement with any Governmental Authority not to consummate the Merger, shall have expired or been validly terminated (the”… (agreement) |
| financing_condition | no | …“In no event shall the receipt or availability of any funds or financing (including the Debt Financing) by Parent or any of its Affiliates or any other financing or other transactions be a condition to any of obligations”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“(a) the Stockholder Approval shall have been obtained;”… (agreement) |

## E08 · bluebird bio, Inc.

agreement 2025-02-21; plus a $6.84 cash CVR; reverse fee is $1.0m after the First Extended Termination Date ($2.0m after the Second) plus any increase amount; no HSR condition in Annex A

| field | label | evidence |
|---|---|---|
| offer_price | 3.00 | …“bluebird stockholders will receive $3.00 per share in cash and a contingent value right per share, entitling the holder to a payment of”… (press release) |
| consideration_type | cash | …“bluebird stockholders will receive $3.00 per share in cash and a contingent value right per share, entitling the holder to a payment of”… (press release) |
| structure | tender_offer | …“for the Merger to be governed by, and effected under, Section 251(h) of the DGCL pursuant to the terms of this Agreement; WHEREAS, the”… (agreement) |
| target_fee_usd_m | 1.5 | …“The Company shall pay to Parent $1,500,000 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 1.0 | …““Parent Termination Fee” means with respect to the fee payable pursuant to Section 9.3(d) with respect to a termination of this Agreement pursuant to Section 9.1(b)(i)(A) that occurs (i) after the First Extended Termination Date but prior to or on the Second Extended Termination Date, (a) $1.0 million plus (b) the Parent Termination Fee”… (agreement) |
| outside_date | 2025-04-25 | …“the Acceptance Time shall not have occurred on or before April 25, 2025 (the “Initial Termination Date””… (agreement) |
| hsr_required | no | …“(A) the Minimum Condition shall not have been satisfied; (B) any of the required regulatory approvals applicable to the transactions contemplated by this Agreement under any Foreign Antitrust Law of the jurisdictions set forth on Section 7.2(a) of the Company Disclosure”… (agreement) |
| other_approvals | foreign antitrust approvals in jurisdictions in Company Disclosure Letter 7.2(a) | …“(B) any of the required regulatory approvals applicable to the transactions contemplated by this Agreement under any Foreign Antitrust Law of the jurisdictions set forth on Section 7.2(a) of the Company Disclosure Letter shall”… (agreement) |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“for the Merger to be governed by, and effected under, Section 251(h) of the DGCL pursuant to the terms of this Agreement; WHEREAS, the”… (agreement) |

## E09 · 2seventy bio, Inc.

agreement 2025-03-10; buyer Bristol Myers Squibb

| field | label | evidence |
|---|---|---|
| offer_price | 5.00 | …“commence a tender offer to acquire all outstanding shares of 2seventy bio at a price of $5.00 per share in an all-cash transaction”… (press release) |
| consideration_type | cash | …“at a price of $5.00 per share in an all-cash transaction”… (press release) |
| structure | tender_offer | …“and agree that the Merger will be effected under Section 251(h) of the DGCL and will be effected as soon as practicable following the”… (agreement) |
| target_fee_usd_m | 10 | …“a termination fee in the amount of $10,000,000 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | none | *no fee payable by Parent in the agreement* |
| outside_date | 2025-09-10 | …“if the Acceptance Time shall not have occurred on or prior to 5:00 p.m. Eastern Time on September 10, 2025 (as such date may be extended pursuant to this Agreement, the “End Date”)”… (agreement) |
| hsr_required | yes | …“(i) any consent, approval or clearance with respect to, or terminations or expiration of any applicable mandatory waiting period (and any extensions thereof) applicable to the Offer or the Merger under the HSR Act shall have been received or shall have terminated or expired”… (agreement) |
| other_approvals | none | *Annex I regulatory condition covers the HSR Act only; no other approval* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“and agree that the Merger will be effected under Section 251(h) of the DGCL and will be effected as soon as practicable following the”… (agreement) |

## E10 · Pacific Premier Bancorp Inc

agreement 2025-04-23; 0.9150 Columbia shares per share; the $75m Termination Fee is reciprocal (Parent pays on a §8.1(e) termination); press release is in a separate filing; bank deal, no HSR

| field | label | evidence |
|---|---|---|
| offer_price | 20.83 | “The merger is valued at approximately $2.0 billion, or $20.83 per Pacific Premier share, based on Columbia’s closing stock price of $22.77 on April 22, 2025” (press release https://www.sec.gov/Archives/edgar/data/1028918/000110465925038084/tm2512834d1_ex99-1.htm) |
| consideration_type | stock | …“right to receive 0.9150 of a share of Parent Common Stock (the “Exchange Ratio”)”… (agreement) |
| structure | one_step_merger | *one-step merger with stockholder approval; no tender offer* |
| target_fee_usd_m | 75 | …“a fee equal to $75,000,000 (the “Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 75 | …“the event that this Agreement is terminated by the Company pursuant to Section 8.1(e), then Parent shall pay the Company, by wire transfer of same-day funds, the Termination Fee”… (agreement) |
| outside_date | 2026-04-23 | …“the Company if the Merger shall not have been consummated on or before April 23, 2026 (the “Termination Date”)”… (agreement) |
| hsr_required | no | *no "HSR" or "Hart-Scott" anywhere in the agreement* |
| other_approvals | Federal Reserve; FDIC; Oregon DCBS | …“the Second Step Merger and the Bank Merger by the Company, Parent, Merger Sub or any of their respective Subsidiaries from the Federal Reserve, the FDIC and the DCBS”… (agreement) |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | “subject to customary closing conditions, including regulatory approvals and the approval of both companies’ stockholders” (press release, paraphrase checked via fetch) |

## E11 · Regulus Therapeutics Inc.

agreement 2025-04-29; buyer Novartis; plus a $7.00 cash CVR; reverse fee is a Regulatory Termination Fee

| field | label | evidence |
|---|---|---|
| offer_price | 7.00 | …“Novartis to acquire Regulus for $7.00 per share in cash, with potential to receive an additional $7.00 per share in cash through a”… (press release) |
| consideration_type | cash | …“Novartis to acquire Regulus for $7.00 per share in cash”… (press release) |
| structure | tender_offer | …“for the Merger to be governed by, and effected under, Section 251(h) of the DGCL pursuant to the terms of this Agreement; WHEREAS, the”… (agreement) |
| target_fee_usd_m | 27.293938 | …“The Company shall pay to Parent $27,293,938 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 41.990674 | …“an amount equal to $41,990,674 (the “Regulatory Termination Fee”)”… (agreement) |
| outside_date | 2026-07-29 | …“on or before 5:00 p.m. New York City time on July 29, 2026”… (agreement) |
| hsr_required | yes | …“(A) any waiting period (and extensions thereof, including under any agreement between a party and a Governmental Authority agreeing not to consummate the Merger prior to a certain date entered into in compliance with the Agreement) applicable to the transactions contemplated by this Agreement under the”… (agreement) |
| other_approvals | none | *Annex A conditions: HSR, Minimum Condition, no restraint, reps/covenants; no other approval* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“for the Merger to be governed by, and effected under, Section 251(h) of the DGCL pursuant to the terms of this Agreement; WHEREAS, the”… (agreement) |

## E12 · PHX Minerals Inc.

agreement 2025-05-08; buyer WhiteHawk; Annex A has no HSR condition (agreement refers to HSR forms "if any"); no financing condition, but the offer can be extended if the debt financing is unfunded and a $6.8m Parent Termination Fee applies

| field | label | evidence |
|---|---|---|
| offer_price | 4.35 | …“all-cash transaction that values PHX at $4.35 per share”… (press release) |
| consideration_type | cash | …“all-cash transaction that values PHX at $4.35 per share”… (press release) |
| structure | tender_offer | …“or approval of the Company Stockholders in accordance with Section 251(h) of the DGCL, and each Company Common Share that is not validly”… (agreement) |
| target_fee_usd_m | 6.8 | …““Company Termination Fee” means an amount in cash equal to $6,800,000.00”… (agreement) |
| reverse_fee_usd_m | 6.8 | …““Parent Termination Fee” means an amount in cash equal to $6,800,000.00”… (agreement) |
| outside_date | 2025-11-10 | …“if the Acceptance Time shall not have occurred on or before November 10, 2025”… (agreement) |
| hsr_required | no | …“(excluding notification and report forms filed under the HSR Act, if any)”… (agreement) |
| other_approvals | none | *Annex A: Minimum Condition plus (a) no restraint ... (g) not terminated; no regulatory approval condition* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“or approval of the Company Stockholders in accordance with Section 251(h) of the DGCL, and each Company Common Share that is not validly”… (agreement) |

## E13 · Guaranty Bancshares Inc

agreement 2025-06-24; 1.0000 Glacier share per share, subject to adjustment; Outside Date extendable to 2026-09-30; bank deal, no HSR

| field | label | evidence |
|---|---|---|
| offer_price | 41.58 | …“consideration of $476.2 million (inclusive of the value to Guaranty stock options) and value of $41.58 per Guaranty share”… (packet) |
| consideration_type | stock | …“Glacier will acquire Guaranty in an all-stock transaction”… (packet) |
| structure | one_step_merger | *one-step merger with shareholder vote; no tender offer* |
| target_fee_usd_m | 18.5 | …“GNTY will immediately pay to GBCI an amount equal to $18,500,000, (the “Break-Up Fee”)”… (agreement) |
| reverse_fee_usd_m | none | *§7.3 Break-Up Fee is payable only by GNTY; no fee payable by GBCI* |
| outside_date | 2026-06-30 | …“If Closing does not occur on or before June 30, 2026 (the “Outside Date”)”… (agreement) |
| hsr_required | no | *no "HSR" or "Hart-Scott" anywhere in the agreement* |
| other_approvals | FDIC (bank merger); Federal Reserve (Regulation Y waiver); Montana Commissioner; notices to OCC and Texas Department of Banking | …“an interagency bank merger application to be filed with the FDIC, a waiver to be sought from the Federal Reserve, pursuant to Federal Reserve Regulation Y § 225.12(d) with respect to the Merger, and a notice to be provided to the OCC; (b) an application or”… (agreement) |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“The affirmative vote of the holders of two thirds of the outstanding shares of GNTY Stock entitled to vote is necessary”… (agreement) |

## E14 · Olo Inc.

agreement 2025-07-03; buyer Thoma Bravo; fee rises to 3.75% of equity value if Parent tops a Superior Proposal; End Date auto-extends

| field | label | evidence |
|---|---|---|
| offer_price | 10.25 | …“Olo shareholders will receive $10.25 per share in cash”… (press release) |
| consideration_type | cash | …“Olo shareholders will receive $10.25 per share in cash”… (press release) |
| structure | one_step_merger | …“(a) the Stockholder Approval shall have been obtained; (b) no Governmental Authority”… (agreement) |
| target_fee_usd_m | 73.725 | …““Company Termination Fee” means an amount equal to $73,725,000”… (agreement) |
| reverse_fee_usd_m | none | *no fee payable by Parent in the agreement* |
| outside_date | 2026-01-03 | …“to the other party, if the Closing Date has not occurred on or before January 3, 2026 (the “End Date”)”… (agreement) |
| hsr_required | yes | …“(c) the applicable waiting period (and any extension thereof, subject to Section 6.12) applicable to the Merger under the HSR Act”… (agreement) |
| other_approvals | other Antitrust Law consents in jurisdictions in Company Disclosure Schedule 7.01(c) | …“all consents required under any other Antitrust Law of the jurisdictions set forth on Section 7.01(c) of the Company Disclosure Schedule”… (agreement) |
| financing_condition | no | …“The obligations of Parent and Merger Sub under this Agreement are not subject to any conditions regarding Parent’s, Merger Sub’s, their respective Affiliates’ or any other Person’s (including, for the avoidance of doubt, the”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“(a) the Stockholder Approval shall have been obtained; (b) no Governmental Authority”… (agreement) |

## E15 · Core Scientific, Inc.

agreement 2025-07-07; 0.1235 CoreWeave Class A shares per share; press release in a separate filing; FERC is defined but not a closing condition; deal did not close

| field | label | evidence |
|---|---|---|
| offer_price | 20.40 | “represents a $20.40 per share value based on the closing price” of CoreWeave “as of July 3, 2025” (press release https://www.sec.gov/Archives/edgar/data/1839341/000119312525155925/d52423dex991.htm) |
| consideration_type | stock | …““Exchange Ratio” means 0.1235”… (agreement) |
| structure | one_step_merger | …“(a) The Company Stockholder Approval shall have been obtained”… (agreement) |
| target_fee_usd_m | 270 | …““Termination Fee” shall mean (a) $270,000,000”… (agreement) |
| reverse_fee_usd_m | none | *§9.03 provides a Termination Fee payable by the Company only* |
| outside_date | 2026-04-07 | …“contemplated hereby has not been consummated by 5:00 p.m., New York time on April 7, 2026 (the “End Date”)”… (agreement) |
| hsr_required | yes | …“applicable to the Contemplated Transactions under the HSR Act shall have expired or been terminated”… (agreement) |
| other_approvals | none | *§8.01 conditions: stockholder approval, S-4, HSR, no order, Nasdaq listing; nothing else* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“(a) The Company Stockholder Approval shall have been obtained”… (agreement) |

## E16 · Potbelly Corp

agreement 2025-09-09; buyer RaceTrac

| field | label | evidence |
|---|---|---|
| offer_price | 17.12 | …“RaceTrac will commence a tender offer to acquire all of the outstanding shares of Potbelly for $17.12 per share, in an all-cash transaction”… (press release) |
| consideration_type | cash | …“in an all-cash transaction”… (press release) |
| structure | tender_offer | …“the Merger shall be governed by and effected pursuant to Section 251(h) of the DGCL and shall be consummated as soon as practicable following”… (agreement) |
| target_fee_usd_m | 19.8 | …““Company Termination Fee” means an amount equal to $19,800,000”… (agreement) |
| reverse_fee_usd_m | none | *no fee payable by Parent in the agreement* |
| outside_date | 2026-03-09 | …“Time, if the Closing has not occurred by 11:59 p.m., New York City time, on March 9, 2026 (the “Termination Date”)”… (agreement) |
| hsr_required | yes | …“(f) the waiting periods applicable to the Offer pursuant to the HSR Act shall have expired or otherwise been terminated”… (agreement) |
| other_approvals | none | *Annex I: HSR (f) and no restraint (g); no other approval* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“the Merger shall be governed by and effected pursuant to Section 251(h) of the DGCL and shall be consummated as soon as practicable following”… (agreement) |

## E17 · Berry Corp

agreement 2025-09-14; 0.0718 California Resources shares per share; press release (separate filing) gives a 15% premium but no $ value per share; Parent owes only an expense reimbursement (max $5m), not a termination fee

| field | label | evidence |
|---|---|---|
| offer_price | not stated | press release: “Berry shareholders will receive a fixed exchange ratio of 0.0718 shares of CRC common stock … representing a premium of 15%”; no dollar value per Berry share is stated (https://www.sec.gov/Archives/edgar/data/1705873/000119312525202840/d99492dex991.htm) |
| consideration_type | stock | …“exchangeable for 0.0718 (the “Exchange Ratio”) shares of Parent Common Stock”… (agreement) |
| structure | one_step_merger | *one-step merger with stockholder vote; no tender offer* |
| target_fee_usd_m | 12.04437 | …“the Company shall pay a termination fee of $12,044,370.00 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | none | …“Parent shall pay the Company the Parent Expense Reimbursement”… (agreement) |
| outside_date | 2026-03-14 | …“Board, if: (a) the Merger shall not have been consummated by 5:00 p.m., (Pacific Time) on March 14, 2026 (the “Initial Outside Date””… (agreement) |
| hsr_required | yes | …“(c) Regulatory Approvals. (i) Any waiting period applicable to the Merger and under the HSR Act shall have been terminated or shall have expired and (ii)”… (agreement) |
| other_approvals | FERC | …“(ii) the FERC Approval shall have been received”… (agreement) |
| financing_condition | no | …“obtaining the Financing is not a condition to the obligations of the parties”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …“stockholders’ meeting duly called and held for such purpose, in accordance with applicable Law and the Company’s Organizational Documents (the “Requisite Company Vote”)”… (agreement) |

## E18 · 89bio, Inc.

agreement 2025-09-17; buyer Roche; plus a CVR of up to $6.00 in cash

| field | label | evidence |
|---|---|---|
| offer_price | 14.50 | …“acquired by Roche at a price of $14.50 per share in cash at closing”… (press release) |
| consideration_type | cash | …“acquired by Roche at a price of $14.50 per share in cash at closing”… (press release) |
| structure | tender_offer | …“(iii) resolved that the Merger will be effected under Section 251(h) of the DGCL and (iv) resolved to recommend that the Company’s”… (agreement) |
| target_fee_usd_m | 79.9 | …“the Company shall pay to Parent a fee of $79,900,000 (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 79.9 | …“Parent shall pay or cause to be paid to the Company a fee of $79,900,000 (the “Parent Termination Fee”)”… (agreement) |
| outside_date | 2026-03-17 | …“the Acceptance Time shall not have occurred on or before March 17, 2026 (the “Outside Date”)”… (agreement) |
| hsr_required | yes | …“(b) the applicable waiting period under the HSR Act (and any extensions thereof) applicable to the acquisition by Merger Sub of Shares”… (agreement) |
| other_approvals | none | *Annex I: HSR and no restraint; no other approval* |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | no | …“(iii) resolved that the Merger will be effected under Section 251(h) of the DGCL and (iv) resolved to recommend that the Company’s”… (agreement) |

## E19 · Warner Bros. Discovery, Inc.

agreement 2025-12-04; buyer Netflix; $23.25 cash plus Netflix stock worth $4.50 within a collar; press release in a separate filing (opening in the packet); reverse fee is the Regulatory Termination Fee

| field | label | evidence |
|---|---|---|
| offer_price | 27.75 | …“The cash and stock transaction is valued at $27.75 per WBD share (subject to a collar as detailed”… (packet) |
| consideration_type | mixed | …“right to receive (i) an amount in cash equal to the Per Share Cash Amount, without interest (such amount, the “Cash Consideration”) and (ii) such number”… (agreement) |
| structure | one_step_merger | *one-step merger with stockholder vote; no tender offer* |
| target_fee_usd_m | 2800 | …“a fee of $2,800,000,000 in cash (the “Company Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 5800 | …“a fee of $ 5,800,000,000 in cash (the “Regulatory Termination Fee”)”… (agreement) |
| outside_date | 2027-03-04 | …“on or before March 4, 2027, or such other date agreed in writing by Buyer and the Company (any such date, the “End”… (agreement) |
| hsr_required | yes | …“(i) Any applicable waiting period under the HSR Act relating to the Merger shall have expired or been terminated”… (agreement) |
| other_approvals | approvals listed in Buyer Disclosure Letter 7.1(d)(ii) | …“(ii) any applicable mandatory waiting period, clearance or affirmative approval of any governmental body, agency or authority or other condition set forth in Section 7.1(d)(ii) of the Buyer Disclosure Letter”… (agreement) |
| financing_condition | no | …“In no event shall the receipt or availability of any funds or financing by or to Buyer or any of its Affiliates or any other financing transaction be a condition to”… (agreement) |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …““Company Stockholder Approval” means the adoption of this Agreement by the affirmative vote of the holders of a majority of the outstanding shares”… (agreement) |

## E20 · Heritage Commerce Corp

agreement 2025-12-17; buyer CVB Financial; 0.65 CVBF shares per share; press release in a separate filing (not in the packet); the $32.45m fee is reciprocal (Parent pays on a §8.01(e) termination); bank deal, no HSR

| field | label | evidence |
|---|---|---|
| offer_price | 13.00 | press release: HTBK shareholders “will receive 0.6500 shares of CVBF common stock for each HTBK share” … “or $13.00 per HTBK share, based on CVBF’s closing stock price on December 16, 2025” (https://www.sec.gov/Archives/edgar/data/1053352/000110465925122098/tm2533554d1_ex99-1.htm) |
| consideration_type | stock | …“right to receive 0.65 shares (the “Exchange Ratio”) of Parent Common Stock”… (agreement) |
| structure | one_step_merger | *one-step merger with shareholder approval; no tender offer* |
| target_fee_usd_m | 32.45 | …“a fee equal to $32,450,000 (the “Termination Fee”)”… (agreement) |
| reverse_fee_usd_m | 32.45 | …“the event that this Agreement is terminated by the Company pursuant to Section 8.01(e), then Parent shall pay the Company, by wire transfer of same-day funds, the Termination Fee”… (agreement) |
| outside_date | 2027-01-15 | …“in the event that the Merger is not consummated by January 15, 2027 (the “Outside Date”)”… (agreement) |
| hsr_required | no | *no "HSR" or "Hart-Scott" anywhere in the agreement* |
| other_approvals | Federal Reserve; OCC | …““Requisite Regulatory Approvals” means the approvals of the Federal Reserve and OCC that are required to consummate the Merger and the Bank”… (agreement) |
| financing_condition | no | *the closing / offer conditions contain no financing condition* |
| go_shop_days | none | *no go-shop, window-shop or solicitation right anywhere in the agreement; standard no-solicitation from signing* |
| shareholder_vote | yes | …““Company Shareholder Approval” means the approval of the principal terms of this Agreement and the Merger by the affirmative vote or requisite consent of a majority of the outstanding”… (agreement) |
