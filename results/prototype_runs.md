# Prototype runs: three real deals, four versions

Each deal was run through every extraction version on the same documents (the announcement 8-K's merger agreement and press release from SEC EDGAR), then the v3 terms went through the timing tool, the return calculator and the memo writer. Valued as of the first trading day after the announcement; the targets are delisted now, so the target price is an illustrative one at P1's median day-1 spread (1.20%), labelled as such in the memo. Recorded runs: `replays/`; memos: `results/memos/`. Extraction model claude-haiku-5-5 (effort low), memo claude-sonnet-5-5 (effort low).

**Found** = fields with a value; **verified** = values whose quote the verifier found verbatim in the cited section with every number of the value in it; **not stated** = abstentions; **not returned** = no usable answer (e.g. no JSON). 26 fields in all. Tokens include prompt-cache reads.

## Cidara Therapeutics, Inc. (CDTX), announced 2025-11-14

Agreement `d59851dex21.htm` (153 passages after chunking). EDGAR shows the deal closed on 2026-01-07; the timing tool forecast 2026-01-14 (61 days, 80% interval 2025-12-30 to 2026-03-02). Memo gate: **ship**.

| Version | Found | Verified | Failed | Not stated | Not returned | Verifier pass rate | LLM calls | Tokens in | Tokens out | Cost | LLM seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 model alone | 9 | 0 | 9 | 13 | 4 | 0% | 1 | 1,368 | 1,759 | $0.0009 | 9 |
| v1 long context | 15 | 15 | 0 | 11 | 0 | 100% | 1 | 114,704 | 4,492 | $0.0820 | 35 |
| v2 retrieval | 13 | 13 | 0 | 13 | 0 | 100% | 1 | 42,118 | 4,310 | $0.0072 | 23 |
| v3 agent | 15 | 15 | 0 | 11 | 0 | 100% | 23 | 918,367 | 17,267 | $0.0251 | 120 |
| memo (claude-sonnet-5-5) | | | | | | | 1 | 2,653 | 1,756 | $0.0242 | 14 |

## ELECTRONIC ARTS INC. (EA), announced 2025-09-29

Agreement `ef20056167_ex2-1.htm` (140 passages after chunking). EDGAR shows the deal closed on 2026-08-04; the timing tool forecast 2026-05-23 (236 days, 80% interval 2026-02-11 to 2026-07-06). Memo gate: **ship**.

| Version | Found | Verified | Failed | Not stated | Not returned | Verifier pass rate | LLM calls | Tokens in | Tokens out | Cost | LLM seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 model alone | 14 | 0 | 14 | 12 | 0 | 0% | 1 | 1,367 | 2,245 | $0.0013 | 11 |
| v1 long context | 21 | 20 | 1 | 5 | 0 | 95% | 1 | 123,822 | 5,604 | $0.0905 | 39 |
| v2 retrieval | 20 | 19 | 1 | 6 | 0 | 95% | 1 | 40,373 | 4,374 | $0.0070 | 22 |
| v3 agent | 20 | 20 | 0 | 6 | 0 | 100% | 11 | 258,719 | 16,723 | $0.0152 | 87 |
| memo (claude-sonnet-5-5) | | | | | | | 1 | 2,922 | 1,169 | $0.0190 | 9 |

## Kenvue Inc. (KVUE), announced 2025-11-03

Agreement `tm2529895d1_ex2-1.htm` (217 passages after chunking). EDGAR shows the deal closed on 2026-11-01; the timing tool forecast 2026-09-22 (323 days, 80% interval 2026-04-14 to 2027-01-27). Memo gate: **ship**.

| Version | Found | Verified | Failed | Not stated | Not returned | Verifier pass rate | LLM calls | Tokens in | Tokens out | Cost | LLM seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v0 model alone | 0 | 0 | 0 | 0 | 26 | n/a | 1 | 1,362 | 1,474 | $0.0008 | 8 |
| v1 long context | 19 | 19 | 0 | 7 | 0 | 100% | 1 | 188,943 | 5,007 | $0.1297 | 46 |
| v2 retrieval | 14 | 13 | 1 | 12 | 0 | 93% | 1 | 40,903 | 4,573 | $0.0072 | 23 |
| v3 agent | 19 | 19 | 0 | 7 | 0 | 100% | 20 | 992,793 | 21,139 | $0.0298 | 134 |
| memo (claude-sonnet-5-5) | | | | | | | 1 | 2,999 | 1,772 | $0.0252 | 14 |

## All three deals

| Version | Found | Verified | Pass rate | Not stated | Cost | LLM seconds |
|---|---:|---:|---:|---:|---:|---:|
| v0 | 23 | 0 | 0% | 25 | $0.0029 | 28 |
| v1 | 55 | 54 | 98% | 23 | $0.3021 | 120 |
| v2 | 47 | 45 | 96% | 31 | $0.0215 | 69 |
| v3 | 54 | 54 | 100% | 24 | $0.0701 | 342 |

## Failure examples and diagnosis

**1. The model alone cannot be checked, and is sometimes wrong (v0).** Given only the deal name, Haiku 5.5 answered 14 of
EA's 26 fields from memory. The headline terms were right (the deal was public before its training cutoff: $210 in
cash, one-step merger), but the target termination fee was $200 million where the agreement says $1.0 billion
(Annex A, "Company Termination Fee"), and no value came with a quote, so the verifier failed all 14. For Cidara it
added a contingent value right "tied to regulatory milestones" that the agreement does not contain. For Kenvue it
declined to fill the schema and answered in prose with correct recollections (the $3.50 plus 0.14625 shares, the second
half of 2026) but no JSON, so nothing was usable. *Diagnosis:* memory is not a source; even right answers cannot be
traced to a section. *Fix:* documents plus cite-or-abstain (v1-v3), and the verifier on every value.

**2. A value stitched from two clauses is caught (v1, v2); an over-strict rule had to be relaxed.** For EA's
outside-date extension, v1 and v2 wrote "automatic extension to December 28, 2026 … 45 …": the quote supports the
extension, the 45 comes from another clause. The verifier answered "value has 45 but the quote does not" and the field
went to review instead of the memo; v3 got the same verdict through submit_terms, re-read Section 8.1 and resubmitted a
value its quote supports. The same check first also failed descriptions that merely mention a cross-reference (EA's
reverse-fee trigger "termination under Section 8.1 …", Kenvue's "… Section 8.01 …"): section numbers are not deal
figures, so they are now exempt, while amounts, dates and day counts still must appear in the quote. A quote cited to one
part of a long section but found in another part of the same section now passes too (parts are only how the chunker
splits a section). *Diagnosis:* single-shot extraction blends neighbouring clauses, and a deterministic check needs
calibration against false alarms just like a model.

**3. Right quote, wrong meaning: passes the verifier (v1, v3 on EA).** Both returned a 45-day go-shop with the verbatim
quote "the date that is forty-five (45) days after the date of this Agreement". The quote is real, but it defines EA's
"Window Shop Period": EA could not solicit bids, only answer unsolicited ones at a reduced $540 million fee. The memo
then reads "Go-shop: 45 days", which overstates the chance of a topping bid. *Diagnosis:* the verifier proves
grounding, not interpretation. *Fixes to try:* require that a quote taken from a definition defines a term that
matches the field (a "Go-Shop" term for go_shop_days), and keep a person's sign-off on the key terms.

**4. A bug in the glue code, not the model: the wrong ticker (fixed).** Merck issued Cidara's press release and listed
"(NYSE: MRK)" first. Cidara is delisted, so EDGAR no longer lists its ticker, and the first press-release ticker was
taken for the target's: the "target price" was Merck's $92.86 against a $221.50 offer, a 138% spread and a nonsense
memo. *Fix:* a press-release ticker counts as the target's only when the target's name stands right before it, and a
price implying a spread above 50% is rejected. The deterministic code around the model needs its own checks.

**5. Timing: the tool was early on the slowest deals.** EA (record take-private, CFIUS review, about $20 billion of
debt): forecast 2026-05-23, 80% interval up to 2026-07-06, stated "Q1 FY27" (April to June 2026); EDGAR shows the close on
2026-08-04, after both. Kenvue: forecast 2026-09-22 (interval 2026-04-14 to 2027-01-27), actual 2026-11-01. Cidara
(tender offer): forecast 2026-01-14, actual 2026-01-07. Large, regulated deals are rare in the training data and run
late, as in P1, whose interval also misses mostly on the slow side.

