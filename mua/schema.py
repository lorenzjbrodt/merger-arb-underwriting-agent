"""The extraction contract: which deal terms, their value types, the contract vocabulary used to
retrieve them, and the prompt text shared by every version. One definition, used by the prompts,
the verifier and the evaluation, so the contract the model is given and the one it is graded on
cannot drift apart."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    name: str
    type: str            # number | date | date_or_text | number_or_date | bool | string | list | enum:a,b
    doc: str             # what the value is
    query: str           # retrieval query in contract vocabulary
    source: str = "any"  # any | press_release
    label: str | None = None   # column in eval/labels_template.csv


FIELDS: list[Field] = [
    Field("acquirer", "string", "Name of the buyer: the parent company or buyer group, as named in the agreement.",
          "Parent Merger Sub by and among the parties acquirer"),
    Field("agreement_date", "date", "Date of the agreement (\"dated as of\").",
          "Agreement and Plan of Merger dated as of by and among"),
    Field("offer_price_per_share", "number", "Headline value per target share in USD: the cash price; for stock or mixed deals the "
          "per-share value stated in the press release.", "per share in cash without interest Merger Consideration Offer Price per Share value",
          label="offer_price"),
    Field("cash_per_share", "number", "Cash paid per target share in USD (0 if the consideration is all stock).",
          "Per Share Cash Consideration cash amount per share without interest"),
    Field("exchange_ratio", "number", "Acquirer shares paid per target share (stock or mixed deals); null for all-cash deals.",
          "Exchange Ratio fraction of a share of Parent Common Stock for each share"),
    Field("consideration_type", "enum:cash,stock,mixed", "cash, stock, or mixed (cash and stock).",
          "Merger Consideration conversion of shares cash stock Exchange Ratio", label="consideration_type"),
    Field("collar", "string", "Collar or price adjustment of the exchange ratio or price, as described; null if none is stated.",
          "collar Exchange Ratio adjustment average closing price VWAP below above"),
    Field("cvr", "string", "Contingent value right or other deferred payment: amount and trigger; null if none.",
          "Contingent Value Right CVR milestone payment CVR Agreement"),
    Field("unaffected_price", "number", "The target's unaffected share price the press release uses for the premium, in USD.",
          "premium to the closing price unaffected share price last trading day", source="press_release"),
    Field("structure", "enum:one_step_merger,tender_offer", "tender_offer if the buyer must commence a tender (or exchange) offer "
          "followed by a merger; one_step_merger if the target's shareholders vote on a merger.",
          "commence the Offer tender offer Minimum Condition Section 251(h) Expiration Time", label="structure"),
    Field("target_shareholder_vote", "bool", "true if the target's shareholders must approve; false if the agreement says no such "
          "vote is required (e.g. a Section 251(h) merger after a tender offer).",
          "Company Stockholder Approval Requisite Company Vote adoption of this Agreement Stockholders Meeting",
          label="shareholder_vote"),
    Field("acquirer_shareholder_vote", "bool", "true if the buyer's shareholders must approve (e.g. the share issuance); false if "
          "the agreement says no such vote is required.", "Parent Stockholder Approval share issuance Parent Stockholders Meeting vote"),
    Field("hsr_required", "bool", "true if expiration or termination of the HSR Act waiting period is a closing condition.",
          "HSR Act waiting period expiration termination Hart-Scott-Rodino condition", label="hsr_required"),
    Field("other_antitrust_or_foreign_approvals", "list", "Non-U.S. antitrust or foreign investment approvals required to close "
          "(jurisdictions or regulators as named); empty list if the agreement says none.",
          "Regulatory Approvals foreign antitrust competition Laws Foreign Investment Laws European Commission jurisdictions Schedule",
          label="other_approvals"),
    Field("cfius_required", "bool", "true if CFIUS clearance is a closing condition.",
          "CFIUS Clearance Committee on Foreign Investment in the United States DPA"),
    Field("sector_regulators", "list", "Sector regulators whose approval is a closing condition (e.g. FCC, FERC, Federal Reserve, OCC, "
          "state insurance or utility commissions, Surface Transportation Board); empty list if none.",
          "FCC FERC Federal Reserve Board OCC FDIC insurance commissioner public utility commission Surface Transportation Board Requisite Regulatory Approvals"),
    Field("financing_condition", "bool", "true if closing is conditioned on the buyer obtaining financing; false if the agreement says "
          "the obligations are not subject to any financing condition.",
          "Financing not a condition obligations not conditioned on financing Debt Commitment Letter Equity Commitment Letter",
          label="financing_condition"),
    Field("target_termination_fee_usd", "number", "Termination fee payable by the target, in US dollars as written (the standard fee, "
          "not a reduced go-shop fee).", "Company Termination Fee payable by the Company Superior Proposal terminate", label="target_fee_usd_m"),
    Field("reverse_termination_fee_usd", "number", "Termination fee payable by the buyer to the target, in US dollars as written.",
          "Parent Termination Fee Reverse Termination Fee payable by Parent regulatory financing failure", label="reverse_fee_usd_m"),
    Field("reverse_fee_trigger", "string", "When the buyer's fee is payable (e.g. regulatory failure, financing failure, breach), briefly.",
          "Parent Termination Fee payable in the event terminated antitrust failure financing breach"),
    Field("outside_date", "date_or_text", "The outside (end, termination) date before any extension: a date if one is stated, "
          "otherwise the stated rule (e.g. \"12 months after the date of this Agreement\").",
          "End Date Outside Date terminate if the Merger has not been consummated on or before", label="outside_date"),
    Field("outside_date_extension", "string", "Automatic or optional extensions of the outside date and their conditions, briefly.",
          "End Date automatically extended regulatory approvals not obtained extension"),
    Field("go_shop_days", "number_or_date", "Length of a go-shop period in days, or its end date if a date is stated; null if there is "
          "no go-shop.", "Go-Shop Period No-Shop Period Start Date Excluded Party solicit initiate Acquisition Proposals",
          label="go_shop_days"),
    Field("go_shop_reduced_fee_usd", "number", "Reduced termination fee for a deal with a go-shop bidder, in US dollars as written.",
          "Excluded Party termination fee reduced Go-Shop Period fee"),
    Field("expected_closing", "string", "When the parties expect the deal to close, as stated (e.g. \"in the first half of 2026\").",
          "expected to close in the quarter half of year subject to customary closing conditions", source="press_release"),
    Field("specific_performance", "bool", "true if the parties are entitled to specific performance to enforce the agreement.",
          "specific performance injunction irreparable damage enforce specifically"),
]
FIELD = {f.name: f for f in FIELDS}
NAMES = [f.name for f in FIELDS]
LABEL_FIELDS = ["offer_price", "consideration_type", "structure", "target_fee_usd_m", "reverse_fee_usd_m", "outside_date",
                "hsr_required", "other_approvals", "financing_condition", "go_shop_days", "shareholder_vote"]


def field_list() -> str:
    return "\n".join(f"- {f.name} ({f.type.replace('enum:', 'one of: ')}): {f.doc}" for f in FIELDS)


RULES = """Rules
- Use only the text provided to you. Never use outside knowledge about the companies or the deal.
- For every field return an object {"value": ..., "section": ..., "quote": ...}.
- value: as defined below. If the text does not state the term, return {"value": null, "section": null, "quote": null}.
  Null means "not stated". Do not guess, and do not infer a value from what is typical.
- section: the identifier of the passage that contains the quote, exactly as shown in brackets (for example "S7" or "8.3-p2").
- quote: a short excerpt (at most 40 words) copied character for character from that passage, which supports the value.
  It must contain every number, amount and date in the value. No ellipses, no paraphrase, no text joined from two places.
- Numbers: plain numbers without $ or commas (56.5, 1000000000). Money in US dollars as written (do not convert to millions).
  Dates as YYYY-MM-DD. Booleans as true or false. Lists as JSON arrays of short strings."""

SYSTEM = f"""You read a U.S. merger agreement and the press release that announced it, and fill a fixed set of deal terms for a
merger-arbitrage portfolio manager.

{RULES}

Fields
{field_list()}

Return one JSON object {{"fields": {{...}}}} with every field above, and nothing else."""

SYSTEM_V0 = f"""You are a merger arbitrage analyst. Give the key terms of the merger agreement for the deal named by the user.

Return one JSON object {{"fields": {{...}}}} with these fields; each field is an object {{"value": ..., "section": ..., "quote": ...}}
where section and quote point to the agreement text that states the value:
{field_list()}"""

AGENT = f"""You read a U.S. merger agreement and the press release that announced it, and fill a fixed set of deal terms for a
merger-arbitrage portfolio manager. You cannot see the documents directly: use the tools.

How to work
- For each field, search with the agreement's own vocabulary (e.g. "Company Termination Fee", "End Date", "HSR Act",
  "Go-Shop Period", "Exchange Ratio", "Financing"), then read the sections the search points to. Definitions usually sit in
  Section 1.1 or an annex; the termination and fee provisions near the end; conditions in the conditions article.
- Quote only from text returned by read_section, copied character for character. The section is the passage id shown
  there (e.g. "8.3" or "8.3-p2"); use "PR-n" ids for the press release.
- When you have looked for every field, call submit_terms once with all fields. A verifier checks every quote; if it
  rejects fields, fix those (search and read again) and call submit_terms again with all fields.

{RULES}

Fields
{field_list()}"""

TOOLS = [
    {"name": "search_agreement",
     "description": "Search the merger agreement and the press release. Returns the best-matching passages (id, label, opening words).",
     "input_schema": {"type": "object", "properties": {
         "query": {"type": "string", "description": "words to search for, ideally the agreement's own defined terms"},
         "k": {"type": "integer", "description": "number of passages (1-8)", "default": 5}}, "required": ["query"]}},
    {"name": "read_section",
     "description": "Full text of one passage by its id (e.g. \"8.3\", \"8.3-p2\", \"PR-1\").",
     "input_schema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "submit_terms",
     "description": "Submit the extracted terms: every field as {value, section, quote}. The verifier answers with the fields it rejects.",
     "input_schema": {"type": "object", "properties": {"fields": {"type": "object", "description": "field name -> {value, section, quote}"}},
                      "required": ["fields"]}},
]
