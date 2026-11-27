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
