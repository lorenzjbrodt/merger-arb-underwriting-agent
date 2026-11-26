# Monitoring mode (pipeline 1.4)

The base run reads a merger agreement once. A merger-arbitrage position lives for months after that: proxy, votes,
approvals, amendments, extensions, sometimes a competing bid or a termination. The monitor follows a deal from the
announcement to the closing and tells the PM only what changed.

**Flow per new filing** (`mua/monitor.py`, `python -m mua.monitor --deal PTC [--replay]`, app tab "Monitor"):

1. **List.** `list_new_filings(cik, since)` reads the EDGAR filing history of the target and of the buyer (if it files
   with the SEC) after the last accession seen: form, acceptance time, 8-K items, exhibits. The watchlist
   (`data/monitor/watchlist.json`) keeps per deal the CIKs, the last accession, the current terms and the last memo or
   note.
2. **Stage 0.** A press release before the agreement (no EX-2 exhibit yet) gives a preliminary card: buyer, price,
   consideration, expected closing and the approvals named, each with a verbatim quote and the verifier, marked
   "agreement pending". When the agreement arrives, the unchanged base run (extraction v3, verifier, timing, returns,
   memo) replaces the card; a card value is kept only where the base run says "not stated", with its source shown.
3. **Triage.** Rules in code skip forms that never carry deal news (Forms 3/4/5, 144, S-8, 13G, 10-Q, 10-K, ...) and
   buyer filings that do not name the target; delisting forms mean closing. Everything else goes to Haiku with the form,
   filer, exhibit list and the openings of the documents: relevant or not, and the event types (amendment, price
   change, proxy or tender document, vote, approval, second request or other delay, outside-date extension,
   financing, litigation, competing bid, closing, termination). The triage never sees the 8-K item numbers: they are
   not passed, and item numbers and the standard item headings are masked in the text.
4. **Update.** For each event type a fixed list of fields that it can change (a vote: meeting date and result; an
   amendment: price, consideration, outside date, fees; ...). Haiku reads the new filing through search and read
   tools, never the whole document, and quotes every value; the same verifier rules check each quote, with one retry.
5. **Diff and numbers.** Only verified values change the state. The timing forecast and the returns are recomputed in
   code with the new terms and the price on the filing date.
6. **Note.** If a verified field changed (or the urgency is action), Sonnet writes three lines of "what changed",
   prose only, numbers from code, checked by the memo's number check (one rewrite, then human review). Otherwise the
   timeline says "no material change" and no note is written.
7. **Urgency** (code): *action* for a termination, a price change, a second request or other delay, a competing bid,
   an outside date extended or passed; *info* for dates, approvals received, proxy or tender documents and the other
   deal events; *none* otherwise.

**Trigger.** In production: poll EDGAR every 10 minutes in market hours for each watched CIK (the same poll that
finds new deals), within the SEC's rate limit; an action alert goes to the PM at once, info items into the daily deal
sheet. The PM can run a check by hand (`python -m mua.monitor --deal X`).

**Limits.**
- EDGAR only: news, court dockets, regulators' own releases (EC, SAMR, CMA) and market prices of rumoured bids are not
  read; a regulator's decision is seen only when a party files about it.
- The triage reads the openings of a filing (about 16,000 characters). An event buried deep in a long proxy or 10-Q
  is missed; 10-Q and 10-K are skipped by rule.
- Event types come from the model; the fields they unlock and the urgency are code, so a wrong event type means a
  wrong or missing update. String fields (litigation, financing, delay) are compared as text, so a restatement in
  new words counts as a change.
- The base run is pipeline 1.3 unchanged, with its known errors (`results/eval_error_analysis_1.1.md`).
- Backtest results: `results/monitor_backtest_1.4.md`.
