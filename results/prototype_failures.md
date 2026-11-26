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

**3. Right quote, wrong meaning: passed the verifier until a meaning rule was added (v1, v3 on EA).** In pipeline 1.0
both returned a 45-day go-shop with the verbatim quote "the date that is forty-five (45) days after the date of this
Agreement". The quote is real, but it defines EA's "Window Shop Period": EA could not solicit bids, only answer
unsolicited ones at a reduced $540 million fee. The memo read "Go-shop: 45 days", which overstates the chance of a
topping bid. *Diagnosis:* grounding is not interpretation. *Fix (pipeline 1.1):* for the go-shop fields the verifier now
fails a quote whose defined term or surrounding text is about a window-shop period, or that comes from the definition
of a non-go-shop term. Rerun on EA, v1 and v2 now fail those two fields (sent to review), and the v3 agent, told why,
returns them as not stated; on a dev deal with a real go-shop (Couchbase, "Section 5.4 Go Shop") v2 and v3 still
pass. Meaning rules stay narrow, so a person still signs off on the key terms.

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
