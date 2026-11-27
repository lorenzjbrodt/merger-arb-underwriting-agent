# Monitor backtest, pipeline 1.4 (held-out, run once)

18 closed held-out deals, every filing under the target's CIK from the announcement to the completion 8-K: 1158 filings, 479 read by the model (claude-haiku-5-5 triage), the rest skipped by form rules. Ground truth from EDGAR metadata only (definitions in `eval/monitor_backtest.py`, fixed before the run); the triage never saw the item numbers. Nothing was changed after the run.

## Detection by event type

| Event (ground truth) | Filings | Detected | Rate |
|---|---:|---:|---:|
| vote | 14 | 9 | 64% (9/14) |
| closing | 18 | 18 | 100% (18/18) |
| termination | 1 | 0 | 0% (0/1) |
| amendment | 3 | 2 | 67% (2/3) |
| tender amendment | 51 | 47 | 92% (47/51) |
| **all** | 87 | 76 | 87% (76/87) |

Tender amendments (SC TO-T/A) by the event type the triage gave: proxy or tender document 42, competing bid 17, approval received 7, litigation 6, other 6, price change 5, (irrelevant) 4, agreement amendment 3, closing 3, financing 3, shareholder vote 2.

## False alarms on irrelevant filings

- Earnings 8-Ks (items 2.02 and 9.01 only), read by the model: 17% (2/12) marked relevant.
- Forms skipped by rule (Form 4, 144, S-8 POS, 10-Q, 10-K, 13G, ...): 658 filings, none marked relevant (by construction).

## Citation validity

- Update fields with a value: 99% (399/404) verified.
- Preliminary-card fields: 100% (9/9) verified.
- Triage evidence excerpts found verbatim in the filing text: 98% (355/362).
- Notes (Sonnet): ship 190, ship after rewrite 1.

## Cost

Monitor LLM spend $2.30 in total: $0.128 per deal, $0.0020 per filing, $0.0048 per filing read by the model. By step: triage 479 calls $0.398; update 1737 calls $0.811; note 192 calls $0.959; card 3 calls $0.128. The base runs came from the response cache (their original calls cost $0.33).

| Deal | Filings | Read by model | Relevant | Monitor cost | LLM seconds |
|---|---:|---:|---:|---:|---:|
| E01 | 29 | 18 | 13 | $0.0651 | 280 |
| E02 | 38 | 8 | 5 | $0.0238 | 105 |
| E03 | 52 | 19 | 13 | $0.0601 | 259 |
| E04 | 54 | 21 | 15 | $0.0650 | 280 |
| E05 | 108 | 34 | 12 | $0.0573 | 322 |
| E07 | 84 | 26 | 21 | $0.0987 | 351 |
| E08 | 59 | 35 | 35 | $0.2535 | 865 |
| E09 | 39 | 20 | 16 | $0.0679 | 304 |
| E10 | 41 | 19 | 14 | $0.0729 | 285 |
| E11 | 58 | 16 | 12 | $0.0607 | 222 |
| E12 | 34 | 11 | 10 | $0.0363 | 168 |
| E13 | 18 | 10 | 10 | $0.0410 | 153 |
| E14 | 59 | 21 | 11 | $0.0704 | 282 |
| E16 | 25 | 12 | 9 | $0.0412 | 181 |
| E17 | 35 | 15 | 10 | $0.0446 | 181 |
| E18 | 40 | 14 | 11 | $0.0474 | 207 |
| E19 | 312 | 165 | 129 | $1.1337 | 3620 |
| E20 | 73 | 15 | 10 | $0.0572 | 224 |

## Events and urgency

Event types the triage gave: proxy or tender document 162, competing bid 100, other 61, closing 49, announcement 44, shareholder vote 43, litigation 28, approval received 21, agreement amendment 17, financing 14, price change 13, regulatory delay 2, termination 2.
Urgency: none 855, info 199, action 104.

## Stage 0 (preliminary cards)

- {'deal': 'E05', 'form': '425', 'filed': '2024-08-22', 'card': {'acquirer': ('pass', 'Bitfarms Ltd.'), 'offer_price_per_share': ('not stated', None), 'consideration_type': ('not stated', None), 'expected_closing': ('not stated', None), 'approvals_named': ('not stated', None)}}
- {'deal': 'E10', 'form': '425', 'filed': '2025-04-25', 'card': {'acquirer': ('pass', 'Columbia Banking System, Inc.'), 'offer_price_per_share': ('not stated', None), 'consideration_type': ('pass', 'stock'), 'expected_closing': ('pass', '2025'), 'approvals_named': ('not stated', None)}}
- {'deal': 'E19', 'form': '425', 'filed': '2025-12-05', 'card': {'acquirer': ('pass', 'Netflix, Inc.'), 'offer_price_per_share': ('pass', 27.75), 'consideration_type': ('pass', 'mixed'), 'expected_closing': ('pass', 'in 12-18 months'), 'approvals_named': ('pass', ['HSR'])}}

## Misses

- vote: E02 8-K 2024-05-22 (irrelevant): The 8-K reports results of AssetMark's May 20, 2024 annual meeting (director elections, KPMG ratification, and an equity plan approval) and says nothing about the pending GTCR merger.
- vote: E04 8-K 2024-10-30 (relevant: closing): Terran Orbital reports that its merger with Lockheed Martin was completed on October 30, 2024, with each common share converted into $0.25 in cash, and that it requested NYSE delisting and deregistrat
- vote: E10 8-K 2025-05-20 (irrelevant): The 8-K reports the target's May 19, 2025 annual meeting results (director elections, say-on-pay, an LTIP share increase, and auditor ratification) and says nothing about the Columbia Banking System m
- vote: E19 8-K 2026-04-23 (irrelevant): The 8-K reports the April 23, 2026 WBD stockholder vote on a merger agreement with Paramount Skydance (PSKY) and Prince Sub Inc., dated February 27, 2026, not the Netflix deal announced 2025-12-05 tha
- vote: E19 8-K 2026-06-12 (irrelevant): This 8-K reports the results of Warner Bros. Discovery's June 9, 2026 annual meeting (director elections, auditor ratification, say-on-pay and a shareholder proposal) and says nothing about the pendin
- termination: E19 8-K 2026-02-27 (relevant: competing_bid): WBD signed a merger agreement with Paramount Skydance (PSKY) for a $31.00 per share cash deal plus a ticking fee after September 30, 2026, a rival transaction to the pending Netflix acquisition; the e
- amendment: E19 8-K 2026-02-27 (relevant: competing_bid): WBD signed a merger agreement with Paramount Skydance (PSKY) for a $31.00 per share cash deal plus a ticking fee after September 30, 2026, a rival transaction to the pending Netflix acquisition; the e
- tender_amendment: E09 SC TO-T/A 2025-05-06 (irrelevant): Amendment No. 4 to the tender offer statement only updates Schedule I of the Offer to Purchase, removing a former BMS director and revising the bio of BMS General Counsel Cari Gallman. It changes no o
- tender_amendment: E16 SC TO-T/A 2025-10-23 (irrelevant): 
- tender_amendment: E19 SC TO-T/A 2026-01-09 (irrelevant): Paramount's Amendment No. 12 to its $30.00 per share tender offer for WBD only adds an exhibit, a Fortune article posted to a Paramount website, and changes no offer terms, conditions, expiration or d
- tender_amendment: E19 SC TO-T/A 2026-01-20 (irrelevant): Amendment No. 15 to Paramount's $30.00 per share tender offer for WBD only adds an exhibit, a January 18, 2026 LinkedIn post by Paramount's Chief Legal Officer. The visible text is a forward-looking-s

## False alarms

- E09 2025-05-07 (approval_received, info): The Q1 earnings release reports that the HSR waiting period for the BMS tender offer expired on May 2, 2025, and that the deal remains on track to close in Q2 2025, with the tender offer currently set
- E17 2025-11-05 (shareholder_vote, proxy_or_tender_document, info): Berry's Q3 2025 earnings release discloses that the registration statement for the CRC merger went effective on November 3, 2025, and that the special shareholder meeting to approve the merger will be

## Update fields that failed the verifier

- E03 DEFA14A 2024-07-11 financing_status: value has 2300264000.0 but the quote does not
- E04 DEFA14A 2024-10-21 litigation: value has 14.0 but the quote does not
- E16 SC 14D9/A 2025-10-10 litigation: value has 2025-10-02 but the quote does not
- E19 SC 14D9 2025-12-17 competing_bid: value has 1.0 but the quote does not
- E19 DFAN14A 2026-02-19 vote_date: value has 2026-03-20 but the quote does not

## Reading

- **Closings are found every time** (18 of 18) and 17 of 18 deals end the timeline in the state "closed" with a closing
  date quoted from the filing. Votes: 9 of 14; three of the five misses (E02 in May 2024, E10 in May 2025, E19 in June 2026)
  are annual meetings that the triage rightly called irrelevant to the deal, a case the metadata ground truth cannot tell
  from a merger vote. Tender amendments: 47 of 51; the misses add only an exhibit or update a director list (an article, a LinkedIn post)
  and the triage said so, except E16, whose triage reply could not be parsed and so counted as irrelevant.
- **False alarms:** 2 of 12 earnings 8-Ks were marked relevant, and both carry deal news inside the earnings release
  (E17: the merger registration went effective and the meeting date was set; E09: the HSR waiting period
  expired). By the pre-registered rule they count as false alarms; for the PM they are early information.
- **Citation validity** of the updates is 99% (399 of 404 values verified); the five failures are numbers in the value
  that the quote lacks. The verifier caught them and none entered the state.
- **Alerts concentrate where they should, but too many:** 103 of the 104 action items come from two contested deals
  (91 from E19, Paramount's hostile bid against Netflix; 12 from E08, bluebird bio: Ayrmid's rival proposal, the
  initial outside date passing, then the amended offer with a $5.00 all-cash election) and one from E13. Every new amendment
  of a contested tender is flagged again; a PM would want one alert per change of terms.
- **Cost:** $2.30 for 1,158 filings, $0.13 per deal; notes (Sonnet) are 42% of it. E19 alone is half ($1.13, 312
  filings). Stage 0 fired on three deals (E05, E10, E19: a 425 accepted before the agreement 8-K on the same day) and on
  none filled a field the base run left open. E20's press release is not under the target's CIK before the agreement,
  so this backtest does not exercise stage 0 on the E20 failure class; the monitor did fill E20's expected closing later
  (success 1).

## Three successes

1. **E20 (Heritage Commerce, CVB Financial): the whole life of a quiet deal.** Base run at the agreement, then the
   definitive proxy (meeting 2026-03-26), the shareholder suits, the vote (approved), "all requisite regulatory
   approvals" with the expected closing on April 17, 2026, and the closing: six notes, all info, no action, each change
   with its quote. The base run had no expected closing (its known E20 miss); the monitor supplied it from the
   approvals 8-K two weeks before the closing.
2. **E19: the competing bid on the day it appeared.** Paramount's $30.00 cash tender (SC TO-T, 2025-12-08) and WBD's
   reply the same day were both flagged action, with a note that set the bid against the $27.75 offer value computed
   in code and said the timing forecast had not been updated for it.
3. **E04 (Terran Orbital, Lockheed Martin): proxy to closing with no noise.** The preliminary proxy gave the expected
   closing (fourth quarter of 2024), the definitive proxy the meeting date (2024-10-29), an 8-K the stockholder suits,
   and the completion 8-K the closing date: four notes, zero action items, 21 of 54 filings read by the model, $0.065.

## Three failures, with diagnosis

1. **E19: a switch of buyer breaks the state.** When WBD terminated the Netflix agreement and signed with Paramount
   (8-K, 2026-02-27, which EDGAR lists with items 1.01 and 1.02 and a new EX-2), the triage called it a competing bid,
   not a termination or a new agreement. The state holds one deal, so Paramount's tender prices ($30.00, $31.00) and
   Netflix's terms ($27.75) overwrote each other as "price changes", and a later filing set `terminated` (the Netflix
   agreement), after which the monitor stopped updating: Paramount's shareholder vote on 2026-04-23 was judged "not the
   Netflix deal", and the closing was seen but not applied. Cause: a watched deal is tied to one agreement and one
   buyer; there is no "new agreement replaces the old one" transition.
2. **E13: history read as news.** A proxy supplement (8-K, 2025-09-08) disclosed the background of the merger,
   including a rival letter of intent from February 2025, months before signing; the update quoted it correctly and the
   code raised a "competing bid" action item. Cause: neither the triage nor the update fields say whether a fact is new
   or restated history; a date check against the announcement would catch it (not added: held-out rule).
3. **E04 and E16: one label per filing, and a silent parse failure.** E04's completion 8-K also reported the vote and
   got only the closing label, because the triage names the dominant event. E16's SC TO-T/A got a triage reply that was
   not valid JSON, which the code reads as "irrelevant" without a flag. Cause: a reply that cannot be parsed should go
   to "needs review", not to "irrelevant".
