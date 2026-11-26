# Second labeler: evidence for `eval/labels_model2.csv`

Labelled independently from the packets (`eval/packets/`), the full merger agreements and press releases in the local EDGAR cache, and EDGAR live for one press release (E20). `eval/labels.csv`, `eval/labels_evidence.md`, `eval/spotcheck_lorenz.csv`, `eval/runs/` and `results/` were not opened before the labels were final.

Every quote below was checked by script against the whitespace-normalised text of the cited document. Cells marked ABSENT say where the search ran; the quote after them shows the provision that was read. Text in square brackets is a labeler note, not part of the quote.

Conventions applied: offer price = cash per share, or for stock and mixed deals the per-share dollar value in the press release, else `not stated`; CVRs excluded. Target fee = standard fee, not a go-shop or window fee. Reverse fee = any termination fee payable by the buyer incl. reciprocal fees; expense reimbursements excluded. Outside date = first date before extensions. HSR `yes` only if an HSR waiting period is a closing or offer condition. Other approvals named when a condition requires another governmental approval, including approvals listed only in a non-public disclosure schedule. Financing `no` if excluded or absent from the conditions. Go-shop days from signing to go-shop end; window-shop = `none`. Shareholder vote `no` for a tender offer plus Section 251(h) merger, `yes` also for majority written consent.

## E01: Apartment Income REIT Corp.
Agreement: EX-2.1, accession 0001193125-24-089819 (d801209dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 39.12 | EX-2.1, Section 3.01(a) | represent the right to receive an amount in cash equal to $39.12 per share |
| consideration_type | cash | EX-2.1, Section 3.01(a) | represent the right to receive an amount in cash equal to $39.12 per share |
| structure | one_step_merger | EX-2.1, Section 7.01(a) | The Required Company Stockholder Approval shall have been obtained. |
| target_fee_usd_m | 183 | EX-2.1, Section 1.01 | “Company Termination Fee” means an amount in cash equal to $183,000,000. |
| reverse_fee_usd_m | 550 | EX-2.1, Section 8.03(b) | Parent shall pay, or cause to be paid, to the account or accounts designated by the Company an amount equal to $550,000,000 (the “Parent Termination Fee”) |
| outside_date | 2024-10-07 | EX-2.1, Section 8.01(b) | if the Closing shall not have occurred on or before 5:00 p.m. (Eastern Time) on October 7, 2024 (as extended, the “End Date”) |
| hsr_required | no | EX-2.1, Section 7.01 | ABSENT: conditions in Sections 7.01-7.03 list only stockholder approval, no injunction, reps, covenants, no MAE and a REIT opinion; "HSR" does not occur anywhere in the agreement. Quote: (a) Required Approvals. The Required Company Stockholder Approval shall have been obtained. (b) No Injunction. |
| other_approvals | none | EX-2.1, Section 7.01 | ABSENT: no governmental approval among the conditions in Sections 7.01-7.03. Quote: (a) Required Approvals. The Required Company Stockholder Approval shall have been obtained. |
| financing_condition | no | EX-2.1, Section 6.17(a) | The Parent Parties acknowledge and agree that the obtaining of the Debt Financing is not a condition to Closing |
| go_shop_days | none | EX-2.1, Section 6.02(a) | ABSENT (window-shop only; Excluded Party concept with a May 12, 2024 cut-off but no right to solicit). Quote: the Company shall not, and shall cause its Subsidiaries and each of its and their respective directors and officers not to, and shall instruct its and their other Representatives not to, directly or indirectly (i) solicit, initiate, seek, knowingly encourage or facilitate any Acquisition Proposal |
| shareholder_vote | yes | EX-2.1, Section 1.01 | “Required Company Stockholder Approval” means the approval of the Merger, by the affirmative vote of the holders of at least two-thirds of the outstanding shares of the Company Common Stock |

## E02: AssetMark Financial Holdings, Inc.
Agreement: EX-2.1, accession 0000950103-24-005705 (dp210197_ex0201.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 35.25 | EX-2.1, Section 2.02(a) | shall be converted into the right to receive $35.25 in cash, without interest (such per share amount, the “Merger Consideration”) |
| consideration_type | cash | EX-2.1, Section 2.02(a) | shall be converted into the right to receive $35.25 in cash, without interest |
| structure | one_step_merger | EX-2.1, Section 9.01(a) | the Company Stockholder Approval shall have been obtained and, if obtained by Written Consent, the Information Statement shall have been mailed to the stockholders of the Company |
| target_fee_usd_m | 80.76087 | EX-2.1, Section 11.04(c)(i) | then the Company shall pay (or cause to be paid on its behalf) to Parent (or its designees) in immediately available funds $80,760,870 (the “Company Termination Fee”) |
| reverse_fee_usd_m | 161.52174 | EX-2.1, Section 11.04(d) | then Parent shall pay or cause to be paid to the Company in immediately available funds $161,521,740 (the “Parent Termination Fee”) |
| outside_date | 2025-05-01 | EX-2.1, Section 10.01(b)(i) | the Merger has not been consummated on or before May 1, 2025 (as such date may be extended |
| hsr_required | yes | EX-2.1, Section 9.01(c) | any applicable waiting period (and any extension thereof) under the HSR Act relating to the Merger shall have expired or been terminated |
| other_approvals | Required Statutory Approvals per Company Disclosure Schedule 9.01(d) | EX-2.1, Section 9.01(d) | each consent, approval, waiver, clearance, authorization or permission of a Governmental Authority set forth on |
| financing_condition | no | EX-99.1, Press release | The consummation of the transaction is not subject to any financing condition. |
| go_shop_days | none | EX-2.1, Section 6.04 | ABSENT (no-shop from signing). Quote: (i) solicit, initiate or take any action to knowingly facilitate or encourage the submission of any Acquisition Proposal |
| shareholder_vote | yes | EX-2.1, Section 4.02(a) | The affirmative vote of the holders of a majority of the outstanding shares of Company Stock (including by obtaining the Written Consent) is the only vote of the holders of any of the Company’s capital stock necessary |

## E03: ENVESTNET, INC.
Agreement: EX-2.1, accession 0001213900-24-060651 (ea020926101ex2-1_envestnet.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 63.15 | EX-2.1, Section 2.1(a) | be converted into the right to receive $63.15 per Common Share, in cash, without interest |
| consideration_type | cash | EX-2.1, Section 2.1(a) | be converted into the right to receive $63.15 per Common Share, in cash, without interest |
| structure | one_step_merger | EX-2.1, Section 9.1(a) | the Company Shareholder Approval has been obtained; |
| target_fee_usd_m | 90.65 | EX-2.1, Annex A (definitions) | “Company Termination Fee” means $90,650,000. |
| reverse_fee_usd_m | 220 | EX-2.1, Annex A (definitions) | “Parent Termination Fee” means $220,000,000. |
| outside_date | 2025-01-11 | EX-2.1, Section 10.1(b)(ii) | if the Closing has not yet occurred by 5:00 p.m. on January 11, 2025 (the “Outside Date”) |
| hsr_required | yes | EX-2.1, Sections 9.1(b)(i) and 8.1(c) | The condition names the Antitrust Laws only by reference to Part I of non-public Schedule 9.1; HSR filing is mandated. Quotes: any applicable waiting period under any Antitrust Law set forth on Part I of Section 9.1 of the Company Disclosure Schedules relating to the Merger shall have expired or been terminated / the Company and Parent shall submit the notifications required under the HSR Act relating to the Transactions within fifteen (15) Business Days of the date of this Agreement |
| other_approvals | FINRA; approvals per Part II of Company Disclosure Schedule 9.1 | EX-2.1, Sections 9.1(b)(ii) and 9.2(g) | the approvals and prior written non-disapprovals from the Governmental Entities set forth on Part II of Section 9.1 of the Company Disclosure Schedules have been obtained / each Broker-Dealer Entity shall have received from FINRA its written approval of the respective CMA |
| financing_condition | no | EX-2.1, Article IX | ABSENT: Sections 9.1-9.3 contain no financing condition (searched Article IX and all "financing" mentions). Quote: The obligations of the Company, Parent and Merger Sub to consummate the Merger are subject to the satisfaction |
| go_shop_days | none | EX-2.1, Section 6.2 | ABSENT (no-shop from signing). Quote: (i) solicit, initiate, propose, knowingly induce the making, submission or announcement of, knowingly encourage, facilitate or assist, any proposal or inquiry |
| shareholder_vote | yes | EX-2.1, Section 9.1(a) | the Company Shareholder Approval has been obtained; |

## E04: Terran Orbital Corp
Agreement: EX-2.1, accession 0000950170-24-099534 (llap-ex2_1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 0.25 | EX-2.1, Section 1.06(c) | shall be converted automatically into the right to receive $0.25 per Share in cash, without interest (the “Merger Consideration”) |
| consideration_type | cash | EX-2.1, Section 1.06(c) | shall be converted automatically into the right to receive $0.25 per Share in cash, without interest |
| structure | one_step_merger | EX-2.1, Section 7.01(a) | the Stockholder Approval shall have been obtained; |
| target_fee_usd_m | 1.68 | EX-2.1, Section 8.04(a) | a fee of $1,680,000 in cash (the “Termination Fee”) |
| reverse_fee_usd_m | 1.68 | EX-2.1, Section 8.04(b) | then Parent shall pay to Company a fee of $1,680,000 (the “Parent Regulatory Termination Fee”) |
| outside_date | 2025-02-14 | EX-2.1, Section 8.01(b)(i) | if the Closing has not occurred on or before February 14, 2025 |
| hsr_required | no | EX-2.1, Sections 7.01(b)-(c) and 6.04(b) | No HSR waiting-period condition: the condition covers approvals under "Review Laws" generally and the agreement expressly contemplates the deal may not be HSR-reportable. Quotes: any Governmental Approvals under applicable Review Laws, the absence of which would prohibit the consummation of the Transactions, shall have been obtained or made; / regardless of whether the Transactions are reportable under the Hart-Scott-Rodino Antitrust Improvements Act of 1976 |
| other_approvals | FCC; other Telecommunications Authorizing Jurisdictions | EX-2.1, Section 7.02(e) and definitions | (e) approval of the Telecommunications Applications shall have been obtained. / “Telecommunications Applications” means those applications required to be filed with a Telecommunications Authorizing Jurisdiction to obtain the approvals necessary to consummate the transaction contemplated by this Agreement, including the FCC Applications. |
| financing_condition | no | EX-2.1, Article VII | ABSENT: Sections 7.01-7.03 contain no financing condition; no financing provisions in the agreement (searched "financ"). Quote: The obligations of Parent and Merger Sub to effect the Merger and the obligation of the Company to effect the Merger are subject to the satisfaction |
| go_shop_days | 29 | EX-2.1, Section 6.10(a) | during the period beginning on the date of this Agreement and continuing until 11:59 p.m. (New York City time) on September 13, 2024 (the “No-Shop Period Start Date”), the Company, its Subsidiaries and their respective Representatives shall have the right to (i) solicit, initiate, facilitate and encourage  [agreement dated August 15, 2024; Aug 15 to Sep 13 = 29 days] |
| shareholder_vote | yes | EX-2.1, Section 3.04(c) | the affirmative vote of holders of a majority of the outstanding shares of Common Stock entitled to vote thereon |

## E05: Stronghold Digital Mining, Inc.
Agreement: EX-2.1, accession 0001140361-24-038104 (ef20034492_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 6.02 | EX-99.1 (8-K 0001140361-24-038036), Press release, Transaction Details | Under the terms of the Merger Agreement, Stronghold shareholders will receive 2.52 shares of Bitfarms for each share of Stronghold they own, representing consideration per share of U.S. $6.02 |
| consideration_type | stock | EX-2.1, Section 3.1 | shall be converted into the right to receive 2.520 (the “Exchange Ratio”) fully paid and nonassessable Parent Common Shares |
| structure | one_step_merger | EX-2.1, Section 7.1(a) | The Company Stockholder Approval shall have been obtained in accordance with applicable Law |
| target_fee_usd_m | 5 | EX-2.1, Annex A (definitions) | “Company Termination Fee” means $5,000,000, payable in cash and/or Bitcoin as elected by the Company. |
| reverse_fee_usd_m | 12.5 | EX-2.1, Annex A (definitions) | “Parent Termination Fee” means $12,500,000, payable in cash and/or Bitcoin as elected by Parent. |
| outside_date | 2025-05-21 | EX-2.1, Section 8.1(b)(ii) | if the Merger shall not have been consummated on or before 5:00 p.m. New York, New York time, on May 21, 2025 (such date being the “End Date”) |
| hsr_required | yes | EX-2.1, Section 7.1(d)(i) | Any waiting period applicable to the Transactions under the HSR Act shall have been terminated or shall have expired |
| other_approvals | Consents of Governmental Entities per Company Disclosure Letter Schedule 4.4 | EX-2.1, Section 7.1(d)(ii) | the Consents from Governmental Entities shall have been obtained, and the filings and petitions with Governmental Entities shall have been made, in each case as set forth on Schedule 4.4 of the Company Disclosure Letter |
| financing_condition | no | EX-2.1, Article VII | ABSENT: all-stock deal; Sections 7.1-7.3 contain no financing condition. Quote: The respective obligation of each Party to consummate the Merger is subject to the satisfaction at or prior to the Effective Time of the following conditions |
| go_shop_days | none | EX-2.1, Section 6.3 | ABSENT (no-shop). Quote: 6.3 No Solicitation. (a) During the Interim Period, the Company will, and will cause the Company’s Subsidiaries and instruct its Representatives to, immediately cease |
| shareholder_vote | yes | EX-2.1, Annex A (definitions) | “Company Stockholder Approval” means the adoption of this Agreement by the holders of a majority of the outstanding shares of Company Common Stock |

## E06: Shutterstock, Inc.
Agreement: EX-2.1, accession 0001140361-25-000468 (ny20041185x1_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 28.8487 | EX-99.1, Press release, Transaction Details | Shutterstock stockholders at close can elect to receive one of the following: i. $28.84870 per share in cash for each share of Shutterstock common stock they own |
| consideration_type | mixed | EX-99.1, Press release, Transaction Details | a mixed consideration of 9.17 shares of Getty Images common stock plus $9.50 in cash for each share of Shutterstock common stock they own |
| structure | one_step_merger | EX-2.1, Section 6.1(a) | The Company Stockholder Approval and the Parent Stockholder Approval shall have been obtained |
| target_fee_usd_m | 32.7 | EX-2.1, Section 7.3(d) | “Company Termination Fee” means thirty two million seven hundred thousand dollars ($32,700,000), in cash. |
| reverse_fee_usd_m | 32.7 | EX-2.1, Section 7.4(e) | “Parent Termination Fee” means thirty two million seven hundred thousand dollars ($32,700,000), in cash. [also: “Parent Additional Termination Fee” means forty million dollars ($40,000,000), in cash. (debt-modification failure / insufficient funds)] |
| outside_date | 2026-01-06 | EX-2.1, Section 7.1(b) | if the Effective Time shall not have occurred on or prior to 11:59 p.m., Eastern Time, on January 6, 2026 (the “Initial End Date”) |
| hsr_required | yes | EX-2.1, Section 6.1(d)(i) | Any waiting period applicable to the Transactions under the HSR Act shall have expired or been terminated |
| other_approvals | Clearances per Company Disclosure Schedule 5.7(a); other approvals required by any Regulatory Law | EX-2.1, Section 6.1(d)(ii) | those clearances and approvals set forth on Section 5.7(a) of the Company Disclosure Schedule, along with any other consents or approvals by any Governmental Entity that are required by any Regulatory Law to consummate the Transactions |
| financing_condition | no | EX-2.1, Section 4.26 | are not subject to, or conditioned on, the receipt or availability of any funds or financing. |
| go_shop_days | none | EX-2.1, Section 5.4(a) | ABSENT (no-shop). Quote: (A) solicit, initiate, knowingly encourage or knowingly facilitate (including by way of providing information other than in compliance with Section 5.4(c)) any inquiries |
| shareholder_vote | yes | EX-2.1, Section 6.1(a) | The Company Stockholder Approval and the Parent Stockholder Approval shall have been obtained |

## E07: Enfusion, Inc.
Agreement: EX-2.1, accession 0001104659-25-002843 (tm251420d1_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 11.25 | EX-99.2, Press release, Transaction Details | Enfusion shareholders will receive consideration equal to $11.25 per share consisting of $5.85 per share in cash and $5.40 per share in Clearwater Class A Common Stock |
| consideration_type | mixed | EX-99.2, Press release, Transaction Details | consideration equal to $11.25 per share consisting of $5.85 per share in cash and $5.40 per share in Clearwater Class A Common Stock |
| structure | one_step_merger | EX-2.1, Section 7.01(a) | (a) the Stockholder Approval shall have been obtained; |
| target_fee_usd_m | 52.325 | EX-2.1, Section 1.01 | “Company Termination Fee” means an amount equal to $52,325,000. |
| reverse_fee_usd_m | none | EX-2.1, Sections 8.01-9.04 | ABSENT: the only termination fee defined or payable is the Company Termination Fee (searched "termination fee", "Parent shall pay", "Parent Termination Fee"). Quote: “Company Termination Fee” means an amount equal to $52,325,000. |
| outside_date | 2025-07-09 | EX-2.1, Section 8.01(b) | if the Closing has not occurred on or before 11:59 p.m., New York City time, on July 9, 2025 (such time, the “End Date”) |
| hsr_required | yes | EX-2.1, Section 7.01(c) | the applicable waiting period (and any extension thereof) applicable to the Mergers under the HSR Act, and any agreement with any Governmental Authority not to consummate the Merger, shall have expired or been validly terminated (the “Regulatory Approval”) |
| other_approvals | none | EX-2.1, Sections 7.01-7.02 | ABSENT: the only governmental condition is the HSR "Regulatory Approval" in 7.01(c); 7.02(e)-(f) concern Burdensome Conditions and the TRA Amendment. Quote: the applicable waiting period (and any extension thereof) applicable to the Mergers under the HSR Act |
| financing_condition | no | EX-2.1, Section 6.18(d) | In no event shall the receipt or availability of any funds or financing (including the Debt Financing) by Parent or any of its Affiliates or any other financing or other transactions be a condition to any of obligations of Parent |
| go_shop_days | none | EX-2.1, Section 6.02(a) | ABSENT (no-shop from signing). Quote: from the date of this Agreement until the earlier to occur of the Effective Time or the termination of this Agreement pursuant to Section 8.01, beginning on the date hereof: (i) the Company shall not and shall cause each of its Subsidiaries not to |
| shareholder_vote | yes | EX-2.1, Section 7.01(a) | (a) the Stockholder Approval shall have been obtained; |

## E08: bluebird bio, Inc.
Agreement: EX-2.1, accession 0001193125-25-031354 (d885218dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 3.00 | EX-2.1, Recitals | for (i) $3.00 per Company Share, subject to any applicable withholding, in cash, without interest thereon (the “Closing Amount”), plus (ii) one (1) contingent value right per Company Share  [CVR excluded by convention] |
| consideration_type | cash | EX-2.1, Recitals | for (i) $3.00 per Company Share, subject to any applicable withholding, in cash, without interest thereon (the “Closing Amount”), plus (ii) one (1) contingent value right per Company Share |
| structure | tender_offer | EX-2.1, Recitals | as soon as practicable following the consummation of the Offer, Merger Sub will merge with and into the Company (the “Merger”) in accordance with Section 251(h) of the General Corporation Law of the State of Delaware |
| target_fee_usd_m | 1.5 | EX-2.1, Section 9.3(c) | The Company shall pay to Parent $1,500,000 (the “Company Termination Fee”) |
| reverse_fee_usd_m | 1.0 | EX-2.1, Section 1.1 (definitions) | “Parent Termination Fee” means with respect to the fee payable pursuant to Section 9.3(d) with respect to a termination of this Agreement pursuant to Section 9.1(b)(i)(A) that occurs (i) after the First Extended Termination Date but prior to or on the Second Extended Termination Date, (a) $1.0 million plus (b) the Parent Termination Fee Increase Amount (if any), or (ii) after the Second Extended Termination Date, (a) $2.0 million  [first tier $1.0m taken; $2.0m after the second extension] |
| outside_date | 2025-04-25 | EX-2.1, Section 9.1(b)(i) | if (A) the Acceptance Time shall not have occurred on or before April 25, 2025 (the “Initial Termination Date” |
| hsr_required | no | EX-2.1, Annex A | ABSENT: Annex A requires only approvals under Foreign Antitrust Laws of scheduled jurisdictions; the HSR Act appears only in the definitions of "Antitrust Law" and "HSR Act" (searched "HSR", "Hart-Scott"). Quote: (B) any of the required regulatory approvals applicable to the transactions contemplated by this Agreement under any Foreign Antitrust Law of the jurisdictions set forth on Section 7.2(a) of the Company Disclosure Letter shall not have been obtained |
| other_approvals | Foreign Antitrust Law approvals per Company Disclosure Letter Section 7.2(a) | EX-2.1, Annex A clause (B) | any of the required regulatory approvals applicable to the transactions contemplated by this Agreement under any Foreign Antitrust Law of the jurisdictions set forth on Section 7.2(a) of the Company Disclosure Letter shall not have been obtained |
| financing_condition | no | EX-2.1, Section 5.7 (Financial Ability) | are not in any way contingent upon or otherwise subject to Parent’s consummation of any financing arrangements, Parent’s obtaining of any financing |
| go_shop_days | none | EX-2.1, Section 6.2 (No Solicitation) | ABSENT (no-shop). Quote: (i) solicit, initiate, knowingly encourage or knowingly facilitate any Acquisition Proposal |
| shareholder_vote | no | EX-2.1, Recitals | resolved that this Agreement and the Merger be governed by Section 251(h) of the DGCL and that the Merger be effected as soon as practicable following the Acceptance Time without a vote of the Company Stockholders |

## E09: 2seventy bio, Inc.
Agreement: EX-2.1, accession 0001193125-25-051427 (d905827dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 5.00 | EX-2.1, Recital B | to acquire all of the issued and outstanding shares of Company Common Stock for $5.00 per share (such amount, or any different amount per share paid pursuant to the Offer to the extent permitted under this Agreement, being the “Offer Price”), without interest |
| consideration_type | cash | EX-2.1, Recital B | for $5.00 per share (such amount, or any different amount per share paid pursuant to the Offer to the extent permitted under this Agreement, being the “Offer Price”), without interest |
| structure | tender_offer | EX-2.1, Recital D | The parties acknowledge and agree that the Merger will be effected under Section 251(h) of the DGCL and will be effected as soon as practicable following the consummation of the Offer |
| target_fee_usd_m | 10 | EX-2.1, Section 8.3(b) | a termination fee in the amount of $10,000,000 (the “Company Termination Fee”) |
| reverse_fee_usd_m | none | EX-2.1, Section 8.3 | ABSENT: Section 8.3 (Expenses; Termination Fee) provides only the Company Termination Fee (searched "termination fee", "Parent shall pay"). Quote: Section 8.3. Expenses; Termination Fee. (a) Except as set forth in this Section 8.3, all fees and expenses incurred in connection with |
| outside_date | 2025-09-10 | EX-2.1, Section 8.1(b) | if the Acceptance Time shall not have occurred on or prior to 5:00 p.m. Eastern Time on September 10, 2025 (as such date may be extended pursuant to this Agreement, the “End Date”) |
| hsr_required | yes | EX-2.1, Annex I (b) | terminations or expiration of any applicable mandatory waiting period (and any extensions thereof) applicable to the Offer or the Merger under the HSR Act shall have been received or shall have terminated or expired |
| other_approvals | none | EX-2.1, Annex I | ABSENT: Annex I clause (b) covers only the HSR Act and agreements with a Governmental Entity not to consummate; no other approval condition. Quote: (ii) any agreement with a Governmental Entity entered into by the parties to the Agreement not to consummate the Offer or the Merger shall have expired or been terminated |
| financing_condition | no | EX-2.1, Section 5.6 (Financing) | in no event shall the receipt or availability of any funds or financing (including any debt financing) by or to Parent, Merger Sub or any of their respective Affiliates or any other financing transaction be a condition to any of the obligations of Parent or Merger Sub |
| go_shop_days | none | EX-2.1, Section 6.2 (No Solicitation) | ABSENT (no-shop). Quote: (i) solicit, initiate, knowingly facilitate or knowingly encourage the submission or announcement of any Acquisition Proposal or Acquisition Inquiry |
| shareholder_vote | no | EX-2.1, Recital D | The parties acknowledge and agree that the Merger will be effected under Section 251(h) of the DGCL |

## E10: PACIFIC PREMIER BANCORP INC
Agreement: EX-2.1, accession 0001104659-25-038879 (tm2512834d6_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 20.83 | EX-99.1 (8-K 0001104659-25-038084), Press release | The merger is valued at approximately $2.0 billion, or $20.83 per Pacific Premier share, based on Columbia’s closing stock price of $22.77 on April 22, 2025. |
| consideration_type | stock | EX-2.1, Section 1.5(a) | shall be converted into the right to receive 0.9150 of a share of Parent Common Stock (the “Exchange Ratio”) |
| structure | one_step_merger | EX-2.1, Section 7.1(a) | The Company Stockholder Approval and the Parent Shareholder Approval shall have been obtained. |
| target_fee_usd_m | 75 | EX-2.1, Section 8.2(b)(i) | pay Parent, by wire transfer of same-day funds, a fee equal to $75,000,000 (the “Termination Fee”) |
| reverse_fee_usd_m | 75 | EX-2.1, Section 8.2(c)(ii) | then Parent shall pay the Company, by wire transfer of same-day funds, the Termination Fee within two (2) Business Days of the date of termination.  [reciprocal $75,000,000 Termination Fee] |
| outside_date | 2026-04-23 | EX-2.1, Section 8.1(c) | if the Merger shall not have been consummated on or before April 23, 2026 (the “Termination Date”) |
| hsr_required | no | EX-2.1, Section 7.1(b) | ABSENT: bank merger; Section 7.1(b) requires the Requisite Regulatory Approvals (Federal Reserve, FDIC, DCBS); "HSR" does not occur in the agreement. Quote: All Requisite Regulatory Approvals shall have been obtained and shall remain in full force and effect and all statutory waiting periods in respect thereof shall have expired or been terminated |
| other_approvals | Federal Reserve; FDIC; DCBS | EX-2.1, Sections 7.1(b) and 6.1 | permits and authorizations required to be obtained prior to and in order to effect the consummation of the Merger, the Second Step Merger and the Bank Merger by the Company, Parent, Merger Sub or any of their respective Subsidiaries from the Federal Reserve, the FDIC and the DCBS |
| financing_condition | no | EX-2.1, Article 7 | ABSENT: all-stock bank merger; Sections 7.1-7.3 contain no financing condition. Quote: The respective obligations of the parties to effect the Merger shall be subject to the satisfaction at or prior to the Effective Time of the following conditions |
| go_shop_days | none | EX-2.1, Section 6.9(a) | ABSENT (no-shop). Quote: (i) initiate, solicit, knowingly encourage or knowingly facilitate inquiries or proposals with respect to any Acquisition Proposal |
| shareholder_vote | yes | EX-2.1, Section 7.1(a) | The Company Stockholder Approval and the Parent Shareholder Approval shall have been obtained. |

## E11: Regulus Therapeutics Inc.
Agreement: EX-2.1, accession 0001193125-25-105845 (d873263dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 7.00 | EX-2.1, Recitals | for (i) $7.00 in cash per Company Share, subject to any applicable withholding, without interest thereon (the “Closing Amount”), plus (ii) one (1) contingent value right per Company Share  [CVR excluded by convention] |
| consideration_type | cash | EX-2.1, Recitals | for (i) $7.00 in cash per Company Share, subject to any applicable withholding, without interest thereon (the “Closing Amount”), plus (ii) one (1) contingent value right per Company Share |
| structure | tender_offer | EX-2.1, Recitals | as soon as practicable following the consummation of the Offer, Merger Sub will merge with and into the Company (the “Merger”) in accordance with Section 251(h) of the General Corporation Law of the State of Delaware |
| target_fee_usd_m | 27.293938 | EX-2.1, Section 9.3(c) | The Company shall pay to Parent $27,293,938 (the “Company Termination Fee”) |
| reverse_fee_usd_m | 41.990674 | EX-2.1, Section 9.3(d) | an amount equal to $41,990,674 (the “Regulatory Termination Fee”) |
| outside_date | 2026-07-29 | EX-2.1, Section 9.1(b)(i) | the Acceptance Time shall not have occurred on or before 5:00 p.m. New York City time on July 29, 2026 (as such date may be extended |
| hsr_required | yes | EX-2.1, Annex A (A) | (A) any waiting period (and extensions thereof, including under any agreement between a party and a Governmental Authority agreeing not to consummate the Merger prior to a certain date entered into in compliance with the Agreement) applicable to the transactions contemplated by this Agreement under the HSR Act shall have expired or been terminated |
| other_approvals | none | EX-2.1, Annex A | ABSENT: Annex A requires only the HSR waiting period (A); clause (C)(1) is a no-restraint condition. Quote: (B) the Minimum Condition shall have been satisfied; or (C) none of the following shall have occurred |
| financing_condition | no | EX-2.1, Annex A | ABSENT: Annex A (offer conditions) contains no financing condition (searched "financ" across the agreement). Quote: (B) the Minimum Condition shall have been satisfied; or (C) none of the following shall have occurred |
| go_shop_days | none | EX-2.1, Section 6.2 (No Solicitation) | ABSENT (no-shop). Quote: (i) solicit, initiate, propose, knowingly encourage or knowingly facilitate (including by way of providing information), any inquiry, proposal or offer |
| shareholder_vote | no | EX-2.1, Recitals | resolved that this Agreement and the Merger be effected under Section 251(h) of the DGCL |

## E12: PHX MINERALS INC.
Agreement: EX-2.1, accession 0001104659-25-047293 (tm2514675d1_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 4.35 | EX-2.1, Recitals | at a price of $4.35 per Company Common Share, net to the holder thereof, in cash, without interest thereon |
| consideration_type | cash | EX-2.1, Recitals | at a price of $4.35 per Company Common Share, net to the holder thereof, in cash, without interest thereon |
| structure | tender_offer | EX-2.1, Recitals | Merger Sub will merge with and into the Company (the “Merger”) in accordance with the General Corporation Law of the State of Delaware (the “DGCL”), without a vote or approval of the Company Stockholders in accordance with Section 251(h) of the DGCL |
| target_fee_usd_m | 6.8 | EX-2.1, Section 9.6 (Certain Definitions) | “Company Termination Fee” means an amount in cash equal to $6,800,000.00. |
| reverse_fee_usd_m | 6.8 | EX-2.1, Section 9.6 (Certain Definitions) | “Parent Termination Fee” means an amount in cash equal to $6,800,000.00. |
| outside_date | 2025-11-10 | EX-2.1, Section 8.1(b) | if the Acceptance Time shall not have occurred on or before November 10, 2025 (as such date may be extended by the mutual written consent of the parties hereto, the “Outside Date”) |
| hsr_required | no | EX-2.1, Section 1.1(a) and Annex A | ABSENT: offer conditions are the Minimum Condition and Annex A (a)-(g) (no restraint, reps, covenants, no MAE, certificate, no change of recommendation, Termination Condition); the HSR Act appears only in its definition and in a reference to HSR filings "if any". Quote: (excluding notification and report forms filed under the HSR Act, if any) |
| other_approvals | none | EX-2.1, Annex A | ABSENT: no governmental approval among the Annex A conditions. Quote: (a) (i) no Governmental Entity having jurisdiction over any of the parties hereto shall have (A) enacted, issued or promulgated any Law |
| financing_condition | no | EX-2.1, Section 5.12 (Financing) | otherwise subject to Parent and Merger Sub’s consummation of any financing arrangements (including the Equity Financing or the Debt Financing), Parent and Merger Sub’s obtaining of any financing |
| go_shop_days | none | EX-2.1, Section 6.3(a) | ABSENT (no-shop). Quote: (i) initiate, solicit, knowingly facilitate or knowingly encourage any inquiries, proposal or offer that constitutes a Company Acquisition Proposal |
| shareholder_vote | no | EX-2.1, Recitals | without a vote or approval of the Company Stockholders in accordance with Section 251(h) of the DGCL |

## E13: GUARANTY BANCSHARES INC /TX/
Agreement: EX-2.1, accession 0001193125-25-147029 (d746641dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 41.58 | EX-99.1 (8-K 0001193125-25-145812), Press release | Based on the closing price of $41.58 for Glacier shares on June 23, 2025, the transaction would result in aggregate consideration of $476.2 million (inclusive of the value to Guaranty stock options) and value of $41.58 per Guaranty share. |
| consideration_type | stock | EX-2.1, Section 1.2.2 and definitions | “Per Share Stock Consideration” means 1.0000 shares of GBCI Common Stock |
| structure | one_step_merger | EX-2.1, Section 5.3.9 | The shareholders of GNTY will have approved this Agreement and the Merger by the requisite vote under Texas Law |
| target_fee_usd_m | 18.5 | EX-2.1, Section 7.3 | then GNTY will immediately pay to GBCI an amount equal to $18,500,000, (the “Break-Up Fee”) |
| reverse_fee_usd_m | none | EX-2.1, Sections 7.3-7.4 | ABSENT: the only fee is GNTY's Break-Up Fee; Section 7.4 has each party bear its own costs otherwise. Quote: each party will pay its own out-of-pocket costs incurred in connection with this Agreement |
| outside_date | 2026-06-30 | EX-2.1, Section 7.1 | If Closing does not occur on or before June 30, 2026 (the “Outside Date”) |
| hsr_required | no | EX-2.1, Article 5 | ABSENT: bank merger; "HSR" does not occur in the agreement; Section 5.1 requires bank regulatory approvals. Quote: The obligations of the parties to this Agreement are subject to the approval of this Agreement and the Transactions by all appropriate Governmental Authorities having jurisdiction with respect thereto |
| other_approvals | FDIC; Federal Reserve; OCC; Montana Commissioner; Texas Department of Banking | EX-2.1, Section 5.1 and Recital D | approval of, granting of a waiver applicable to, or notice of the Transactions to (or by) the FDIC, the Federal Reserve, the OCC, the Montana Commissioner, the Texas Department of Banking, and any other agencies having jurisdiction over the Transactions. |
| financing_condition | no | EX-2.1, Article 5 | ABSENT: all-stock bank merger; Sections 5.1-5.3 contain no financing condition. Quote: The obligations of GBCI to consummate the Merger are subject to satisfaction or written waiver by GBCI of the following conditions at or before Closing |
| go_shop_days | none | EX-2.1, Section 4.1.7 | ABSENT (no-shop). Quote: not to initiate, solicit, encourage or take any other action to facilitate any inquiries or the making of any proposal or offer |
| shareholder_vote | yes | EX-2.1, Section 5.3.9 | The shareholders of GNTY will have approved this Agreement and the Merger by the requisite vote under Texas Law |

## E14: Olo Inc.
Agreement: EX-2.1, accession 0001140361-25-024753 (ef20051581_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 10.25 | EX-2.1, Section 2.05(a) | shall be automatically canceled and converted into the right to receive $10.25 in cash without interest (the “Merger Consideration”) |
| consideration_type | cash | EX-2.1, Section 2.05(a) | converted into the right to receive $10.25 in cash without interest |
| structure | one_step_merger | EX-2.1, Section 7.01(a) | (a) the Stockholder Approval shall have been obtained; |
| target_fee_usd_m | 73.725 | EX-2.1, Section 1.01 | “Company Termination Fee” means an amount equal to $73,725,000 |
| reverse_fee_usd_m | none | EX-2.1, Article 8-9 | ABSENT: only the Company Termination Fee is defined (searched every defined "... Termination Fee" and "Parent shall pay"). Quote: “Company Termination Fee” means an amount equal to $73,725,000 |
| outside_date | 2026-01-03 | EX-2.1, Section 8.01(b) | if the Closing Date has not occurred on or before January 3, 2026 (the “End Date”) |
| hsr_required | yes | EX-2.1, Section 7.01(c) | the applicable waiting period (and any extension thereof, subject to Section 6.12) applicable to the Merger under the HSR Act shall have expired or been terminated |
| other_approvals | Antitrust Law consents of jurisdictions per Company Disclosure Schedule 7.01(c) | EX-2.1, Section 7.01(c) | all consents required under any other Antitrust Law of the jurisdictions set forth on Section 7.01(c) of the Company Disclosure Schedule shall have been obtained |
| financing_condition | no | EX-2.1, Section 6.17(b) | Parent and Merger Sub acknowledge and agree that the obtaining of the Equity Financing, or any alternative financing (including any Debt Financing contemplated by Section 6.17(c)), is not a condition to Closing. |
| go_shop_days | none | EX-2.1, Section 6.02 | ABSENT (no-shop). Quote: (A) solicit, initiate, knowingly facilitate or knowingly encourage any proposals or offers that constitute, or that would reasonably be expected to lead to, an Acquisition Proposal |
| shareholder_vote | yes | EX-2.1, Section 7.01(a) | (a) the Stockholder Approval shall have been obtained; |

## E15: Core Scientific, Inc./tx
Agreement: EX-2.1, accession 0001193125-25-156266 (d945892dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 20.40 | EX-99.1 (8-K 0001193125-25-155925), Press release | This represents a $20.40 per share value based on the closing price of CoreWeave Class A common stock as of July 3, 2025 |
| consideration_type | stock | EX-2.1, Recitals and Section 1.01 | will be converted into the right to receive a number of newly issued, fully paid and non-assessable shares of Class A common stock of Parent / “Exchange Ratio” means 0.1235. |
| structure | one_step_merger | EX-2.1, Section 8.01(a) | (a) The Company Stockholder Approval shall have been obtained; |
| target_fee_usd_m | 270 | EX-2.1, Section 9.03(b) | “Termination Fee” shall mean (a) $270,000,000. |
| reverse_fee_usd_m | none | EX-2.1, Section 9.03 | ABSENT: Section 9.03 (Termination Fees) obliges only the Company to pay the Termination Fee; no fee payable by Parent (searched "Parent shall pay", "Parent Termination"). Quote: then the Company shall pay the Termination Fee to Parent in cash by wire transfer of immediately available funds |
| outside_date | 2026-04-07 | EX-2.1, Section 9.01(d)(ii) | the Merger contemplated hereby has not been consummated by 5:00 p.m., New York time on April 7, 2026 (the “End Date”) |
| hsr_required | yes | EX-2.1, Section 8.01(c) | applicable to the Contemplated Transactions under the HSR Act shall have expired or been terminated |
| other_approvals | none | EX-2.1, Sections 8.01-8.03 | ABSENT: besides the HSR condition the conditions contain only stockholder approval, S-4 effectiveness, no restraint, NASDAQ listing, reps, covenants and no MAE. Quote: (e) The shares of Parent Class A Common Stock constituting Merger Consideration issuable to the Company Stockholders pursuant to this Agreement shall have been approved for listing on the NASDAQ |
| financing_condition | no | EX-2.1, Section 7.22 (Financing) | In no event shall the receipt or availability of any funds or financing by Parent, any of its Affiliates or any other financing or other transactions be a condition to any of Parent’s obligations under this Agreement. |
| go_shop_days | none | EX-2.1, Section 7.04(a) | ABSENT (no-shop from signing). Quote: (i) initiate, seek or solicit, or knowingly encourage or facilitate (including by way of furnishing non-public information) |
| shareholder_vote | yes | EX-2.1, Section 8.01(a) | (a) The Company Stockholder Approval shall have been obtained; |

## E16: POTBELLY CORP
Agreement: EX-2.1, accession 0001193125-25-199704 (d91739dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 17.12 | EX-2.1, Recital B | at a price per share of Company Common Stock of $17.12 (such amount, or any higher amount per share of Company Common Stock paid pursuant to the Offer |
| consideration_type | cash | EX-2.1, Section 2.7 | converted into the right to receive the Per Share Price in cash (the “Merger Consideration”), without interest |
| structure | tender_offer | EX-2.1, Recital D | Parent, Merger Sub and the Company acknowledge and agree that the Merger shall be governed by and effected pursuant to Section 251(h) of the DGCL |
| target_fee_usd_m | 19.8 | EX-2.1, Section 1.1(z) | “Company Termination Fee” means an amount equal to $19,800,000. |
| reverse_fee_usd_m | none | EX-2.1, Article VIII | ABSENT: only the Company Termination Fee is defined; "Parent shall pay" appears only for HSR filing fees and transfer taxes. Quote: “Company Termination Fee” means an amount equal to $19,800,000. |
| outside_date | 2026-03-09 | EX-2.1, Section 8.1(c) | if the Closing has not occurred by 11:59 p.m., New York City time, on March 9, 2026 (the “Termination Date”) |
| hsr_required | yes | EX-2.1, Annex I (f) | (f) the waiting periods applicable to the Offer pursuant to the HSR Act shall have expired or otherwise been terminated; |
| other_approvals | none | EX-2.1, Annex I | ABSENT: Annex I (a)-(h) contains only the HSR condition as a governmental approval; (g) is a no-restraint condition. Quote: (g) no Law or Order (whether temporary, preliminary or permanent) by any Governmental Authority of competent jurisdiction prohibiting |
| financing_condition | no | EX-2.1, Annex I | ABSENT: Annex I contains no financing condition (searched every "financ" in the agreement). Quote: is subject to the satisfaction of the conditions set forth in clauses (a) through (h) below. |
| go_shop_days | none | EX-2.1, Section 5.3(a) | ABSENT (no-shop). Quote: (i) solicit, initiate, propose or knowingly induce the making, submission or announcement of, or knowingly encourage, facilitate or assist, any proposal or offer |
| shareholder_vote | no | EX-2.1, Recital D | the Merger shall be governed by and effected pursuant to Section 251(h) of the DGCL |

## E17: Berry Corp (bry)
Agreement: EX-2.1, accession 0001193125-25-204224 (d948198dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | not stated | EX-99.1 (8-K 0001193125-25-202840), Press release, Transaction Details | ABSENT: the press release gives the fixed exchange ratio, a 15% premium and an aggregate value of about $717 million, but no dollar value per Berry share (searched both press release exhibits for "per share"). Quote: Berry shareholders will receive a fixed exchange ratio of 0.0718 shares of CRC common stock for each share of BRY common stock owned, representing a premium of 15% |
| consideration_type | stock | EX-2.1, Section 2.1 | shall be converted into, and become exchangeable for 0.0718 (the “Exchange Ratio”) shares of Parent Common Stock (the “Merger Consideration”) |
| structure | one_step_merger | EX-2.1, Section 7.1(a) | This Agreement shall have been duly adopted by holders of shares of Company Common Stock constituting the Requisite Company Vote |
| target_fee_usd_m | 12.04437 | EX-2.1, Section 8.5(b) | the Company shall pay a termination fee of $12,044,370.00 (the “Company Termination Fee”) |
| reverse_fee_usd_m | none | EX-2.1, Section 8.5 | ABSENT: Parent owes only the Parent Expense Reimbursement (capped at $5,000,000), which does not count as a fee by convention. Quote: Parent shall pay the Company the Parent Expense Reimbursement by wire transfer of immediately available cash funds |
| outside_date | 2026-03-14 | EX-2.1, Section 8.2(a) | the Merger shall not have been consummated by 5:00 p.m., (Pacific Time) on March 14, 2026 (the “Initial Outside Date” |
| hsr_required | yes | EX-2.1, Section 7.1(c)(i) | Any waiting period applicable to the Merger and under the HSR Act shall have been terminated or shall have expired |
| other_approvals | FERC | EX-2.1, Section 7.1(c)(ii) | (ii) the FERC Approval shall have been received and shall be in full force and effect |
| financing_condition | no | EX-2.1, Section 6.20(b) | each of Parent and Merger Sub understands and acknowledges and agrees that obtaining the Financing is not a condition to the obligations of the parties to consummate the Transactions |
| go_shop_days | none | EX-2.1, Section 6.3(a) | ABSENT (no-shop). Quote: (a) No Solicitation. Except as expressly permitted by this Section 6.3, the Company shall not |
| shareholder_vote | yes | EX-2.1, Section 7.1(a) | This Agreement shall have been duly adopted by holders of shares of Company Common Stock constituting the Requisite Company Vote |

## E18: 89bio, Inc.
Agreement: EX-2.1, accession 0001193125-25-206747 (d143212dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 14.50 | EX-2.1, Recitals | for (i) a price per Share of $14.50 net to the seller in cash (the “Closing Amount”), plus (ii) one contingent value right per Share  [CVR excluded by convention] |
| consideration_type | cash | EX-2.1, Recitals | a price per Share of $14.50 net to the seller in cash (the “Closing Amount”), plus (ii) one contingent value right per Share |
| structure | tender_offer | EX-2.1, Recitals | the parties intend (i) that the Merger shall be effected in accordance with Section 251(h) of the General Corporation Law of the State of Delaware (the “DGCL”), and shall be consummated as soon as practicable following the completion of the Offer |
| target_fee_usd_m | 79.9 | EX-2.1, Section 8.3(b) | the Company shall pay to Parent a fee of $79,900,000 (the “Company Termination Fee”) |
| reverse_fee_usd_m | 79.9 | EX-2.1, Section 8.3(d) | then Parent shall pay or cause to be paid to the Company a fee of $79,900,000 (the “Parent Termination Fee”) |
| outside_date | 2026-03-17 | EX-2.1, Section 8.1(b)(i) | the Acceptance Time shall not have occurred on or before March 17, 2026 (the “Outside Date”) |
| hsr_required | yes | EX-2.1, Exhibit A (b) | (b) the applicable waiting period under the HSR Act (and any extensions thereof) applicable to the acquisition by Merger Sub of Shares pursuant to the Offer and the consummation of the Merger shall not have expired or been terminated |
| other_approvals | none | EX-2.1, Exhibit A | ABSENT: Exhibit A requires only the HSR waiting period as a governmental approval; (c)(i) is a no-restraint condition. Quote: (i) there shall be any Restraint in effect enjoining, restraining, preventing or prohibiting the making of the Offer or the consummation of the Merger |
| financing_condition | no | EX-2.1, Section 5.7 (Financing) | In no event shall the receipt or availability of any funds or financing by or to Parent, Merger Sub or any of their respective Affiliates or any other financing transaction be a condition to any of the obligations of Parent or Merger Sub under this Agreement |
| go_shop_days | none | EX-2.1, Section 6.4 (Acquisition Proposals) | ABSENT (no-shop). Quote: (i) initiate, solicit or knowingly facilitate or encourage (including by providing non-public information) any inquiries, proposals or offers |
| shareholder_vote | no | EX-2.1, Recitals | the Merger shall be effected in accordance with Section 251(h) of the General Corporation Law of the State of Delaware |

## E19: Warner Bros. Discovery, Inc.
Agreement: EX-2.1, accession 0001193125-25-309873 (d73469dex21.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 27.75 | EX-99.1 (8-K 0001193125-25-308759), Press release, Transaction Details | The transaction values Warner Bros. Discovery at $27.75 per share |
| consideration_type | mixed | EX-99.1 (8-K 0001193125-25-308759), Press release, Transaction Details | each WBD shareholder will receive $23.25 in cash and $4.501 in shares of Netflix common stock for each share of WBD common stock outstanding |
| structure | one_step_merger | EX-2.1, Section 7.1(b) | (b) Stockholder Approval. The Company Stockholder Approval shall have been obtained. |
| target_fee_usd_m | 2800 | EX-2.1, Section 8.2 | a fee of $2,800,000,000 in cash (the “Company Termination Fee”) |
| reverse_fee_usd_m | 5800 | EX-2.1, Section 8.2 | then Buyer shall pay to the Company, by wire transfer of immediately available funds to an account designated in writing by the Company, a fee of $5,800,000,000 in cash (the “Regulatory Termination Fee”) |
| outside_date | 2027-03-04 | EX-2.1, Section 8.1(b)(i) | the Effective Time shall not have occurred on or before March 4, 2027, or such other date agreed in writing by Buyer and the Company (any such date, the “End Date”) |
| hsr_required | yes | EX-2.1, Section 7.1(d)(i) | Any applicable waiting period under the HSR Act relating to the Merger shall have expired or been terminated |
| other_approvals | Approvals per Buyer Disclosure Letter Section 7.1(d)(ii) | EX-2.1, Section 7.1(d)(ii) | any applicable mandatory waiting period, clearance or affirmative approval of any governmental body, agency or authority or other condition set forth in Section 7.1(d)(ii) of the Buyer Disclosure Letter shall have expired or been obtained |
| financing_condition | no | EX-2.1, Section 6.16 | are not conditioned in any manner upon Buyer obtaining the Financing (including, for the avoidance of doubt, any securities issuance) |
| go_shop_days | none | EX-2.1, Section 6.2 (No Solicitation) | ABSENT (no-shop). Quote: take any action to solicit, initiate, or knowingly encourage or knowingly facilitate the making of any inquiry, expression of interest, proposal or offer |
| shareholder_vote | yes | EX-2.1, Section 7.1(b) | (b) Stockholder Approval. The Company Stockholder Approval shall have been obtained. |

## E20: HERITAGE COMMERCE CORP
Agreement: EX-2.1, accession 0001104659-25-124217 (tm2533554d10_ex2-1.htm).

| Field | Label | Source | Evidence |
|---|---|---|---|
| offer_price | 13.00 | Press release EX-99.1 (8-K 0001104659-25-122098, fetched live from EDGAR), Press release | Heritage will merge with and into Citizens in an all-stock transaction valued at approximately $811 million, or $13.00 per HTBK share, based on CVBF’s closing stock price on December 16, 2025. |
| consideration_type | stock | EX-2.1, Section 3.01(a) | shall be converted into the right to receive 0.65 shares (the “Exchange Ratio”) of Parent Common Stock (the “Merger Consideration”), without interest thereon. |
| structure | one_step_merger | EX-2.1, Section 7.01(a) | The Company Shareholder Approval and Parent Shareholder Approval shall have been obtained. |
| target_fee_usd_m | 32.45 | EX-2.1, Section 8.02(b)(i) | pay Parent, by wire transfer of same-day funds, a fee equal to $32,450,000 (the “Termination Fee”) |
| reverse_fee_usd_m | 32.45 | EX-2.1, Section 8.02(c)(i) | then Parent shall, on the earlier of the date it enters into such definitive agreement and the date of consummation of such transaction, pay the Company, by wire transfer of same-day funds, the Termination Fee  [reciprocal $32,450,000] |
| outside_date | 2027-01-15 | EX-2.1, Section 8.01(b) | in the event that the Merger is not consummated by January 15, 2027 (the “Outside Date”) |
| hsr_required | no | EX-2.1, Section 7.01(b) | ABSENT: bank merger; "HSR" does not occur in the agreement; Section 7.01(b) requires the Requisite Regulatory Approvals (Federal Reserve and OCC). Quote: All Requisite Regulatory Approvals shall have been obtained and shall remain in full force and effect |
| other_approvals | Federal Reserve; OCC | EX-2.1, Section 7.01(b) and definitions | “Requisite Regulatory Approvals” means the approvals of the Federal Reserve and OCC that are required to consummate the Merger and the Bank Merger. |
| financing_condition | no | EX-2.1, Article VII | ABSENT: all-stock bank merger; Sections 7.01-7.03 contain no financing condition. Quote: The respective obligation of each Party to effect the Merger is subject to the satisfaction or written waiver at or prior to the Effective Time of each of the following conditions |
| go_shop_days | none | EX-2.1, Section 6.09 (Acquisition Proposals) | ABSENT (no-shop). Quote: (i) initiate, solicit, knowingly encourage or knowingly facilitate inquiries or proposals with respect to any Acquisition Proposal |
| shareholder_vote | yes | EX-2.1, Section 7.01(a) | The Company Shareholder Approval and Parent Shareholder Approval shall have been obtained. |

