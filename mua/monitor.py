"""Monitoring mode (pipeline 1.4): follow a deal from the announcement to the closing.

    python -m mua.monitor --deal PTC              # live: every filing since the last check
    python -m mua.monitor --deal PTC --replay     # the recorded timeline, no key or network
    python -m mua.monitor --cik 857005 --since 2026-10-05 --record

Per watched deal (watchlist: target and buyer CIKs, last accession seen, current terms, last memo or note):
  list_new_filings   EDGAR filings since the last check: form, 8-K items, exhibits
  stage 0            a press release before the agreement -> a preliminary card ("agreement pending"), quotes verified;
                     the agreement -> the full base run (pipeline 1.3 code, unchanged), which replaces the card
  triage   (Haiku)   relevant or not, and the event types; rules in code skip forms that never carry deal news.
                     The triage never sees 8-K item numbers: they are kept out of its input and masked in the text.
  update   (Haiku)   search / read tools over the new filing; only the fields its event types can change, each with a
                     verbatim quote, checked by the same verifier rules
  diff, timing, returns   in code
  note     (Sonnet)  "what changed", prose only, numbers from code, checked by the memo's number check;
                     no relevant change -> "no material change" and no LLM call
  urgency            in code: action / info / none
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
from datetime import date, datetime, timedelta

from . import PIPELINE_VERSION
from . import config as C
from . import edgar, llm, market, memo, returns, timing
from .chunking import Chunk, _split_parts, chunk_agreement, chunk_press_release, html_to_text, resolve
from .extract import Tally
from .retrieval import Retriever
from .schema import FIELD, RULES
from .verifier import _num_match, check_field, dates_in, failures_message, memo_violations, norm, numbers_in, parse_date

STATE_DIR = C.DATA / "monitor"
WATCHLIST = STATE_DIR / "watchlist.json"
FULL_DIR = C.EDGAR_CACHE / "monitor"
MON_REPLAYS = C.REPLAYS / "monitor"
MAX_TURNS = 14

# ------------------------------------------------------------------ fields the monitor tracks
# Base-schema fields keep their definition (and are checked by verifier.check_field); the rest are status fields.
MFIELDS: dict[str, tuple[str, str]] = {
    "vote_date": ("date", "Date of the target shareholders' meeting that votes on the merger."),
    "vote_result": ("enum:approved,rejected,adjourned", "Outcome of the target shareholder vote on the merger."),
    "tender_expiration": ("date", "Current expiration date of the tender (or exchange) offer."),
    "approvals_received": ("list", "Regulatory approvals obtained or waiting periods that expired, as named "
                                   "(e.g. \"HSR waiting period expired\", \"European Commission clearance\")."),
    "regulatory_delay": ("string", "A second request, an in-depth review, a lawsuit by a regulator or another delay of an "
                                   "approval, briefly (who and what)."),
    "financing_status": ("string", "What the filing says about the buyer's financing of the deal (arranged, changed, "
                                   "completed), briefly."),
    "litigation": ("string", "A lawsuit about the deal: who sued, where, and its status, briefly."),
    "competing_bid": ("string", "A competing proposal for the target: the bidder and the price, briefly."),
    "closing_date": ("date", "Date the merger was completed."),
    "terminated": ("bool", "true if the merger agreement has been terminated."),
    "approvals_named": ("list", "Regulatory approvals the press release names as conditions to closing (e.g. \"HSR\", "
                                "\"CFIUS\", \"European Commission\"); empty list if it names none."),
}
BASE_UPDATABLE = ["offer_price_per_share", "cash_per_share", "exchange_ratio", "consideration_type", "outside_date",
                  "target_termination_fee_usd", "reverse_termination_fee_usd", "expected_closing", "acquirer"]
NICE = {**memo.NICE, "vote_date": "Shareholder meeting", "vote_result": "Shareholder vote", "tender_expiration": "Tender offer expires",
        "approvals_received": "Approvals received", "regulatory_delay": "Regulatory delay", "financing_status": "Financing",
        "litigation": "Litigation", "competing_bid": "Competing bid", "closing_date": "Closing date", "terminated": "Terminated",
        "approvals_named": "Approvals named"}

EVENTS = ["announcement", "agreement_amendment", "price_change", "proxy_or_tender_document", "shareholder_vote",
          "approval_received", "regulatory_delay", "outside_date_extension", "financing", "litigation", "competing_bid",
          "closing", "termination", "other"]
EVENT_FIELDS = {
    "agreement_amendment": ["offer_price_per_share", "cash_per_share", "exchange_ratio", "consideration_type", "outside_date",
                            "target_termination_fee_usd", "reverse_termination_fee_usd"],
    "price_change": ["offer_price_per_share", "cash_per_share", "exchange_ratio", "consideration_type"],
    "proxy_or_tender_document": ["vote_date", "tender_expiration", "expected_closing"],
    "shareholder_vote": ["vote_date", "vote_result"],
    "approval_received": ["approvals_received", "expected_closing"],
    "regulatory_delay": ["regulatory_delay", "expected_closing"],
    "outside_date_extension": ["outside_date"],
    "financing": ["financing_status"],
    "litigation": ["litigation"],
    "competing_bid": ["competing_bid"],
    "closing": ["closing_date"],
    "termination": ["terminated"],
    "announcement": [],
    "other": ["expected_closing"],
}
CARD_FIELDS = ["acquirer", "offer_price_per_share", "consideration_type", "expected_closing", "approvals_named"]

# ------------------------------------------------------------------ triage rules (code, no LLM)
# Forms that never carry deal news for the PM: insider and holder reports, registration housekeeping, periodic reports
# (the brief: earnings, 10-Q and the like are irrelevant).
SKIP_FORMS = re.compile(r"^(3|4|5|3/A|4/A|5/A|144|144/A|S-8|S-8 POS|S-3ASR|S-3|S-3/A|POS AM|POSASR|EFFECT|RW|SD|"
                        r"10-Q|10-Q/A|10-K|10-K/A|10-KT|NT 10-K|NT 10-Q|11-K|ARS|DEF 14A|PRE 14A|DEF 14C|"
                        r"SC 13G|SC 13G/A|SCHEDULE 13G|SCHEDULE 13G/A|13F-HR|13F-NT|13F-HR/A|UPLOAD|CORRESP|"
                        r"424B[0-9]|FWP|CERT\w*|8-A12B|S-1|S-1/A|D|D/A|N-\S+|IRANNOTICE|CT ORDER)$")
DELIST_FORMS = {"25-NSE", "25", "15-12B", "15-12G", "15-15D"}


def rule_triage(f: dict, role: str, mentions_target: bool | None = None) -> dict | None:
    """Triage by rule, or None when the filing goes to the model. `role` is "target" or "buyer"."""
    form = f["form"].strip().upper()
    if form in DELIST_FORMS:
        return {"relevant": True, "events": ["closing"], "summary": f"Form {form}: the target's shares are delisted or deregistered.",
                "by": "rule: delisting / deregistration form", "evidence": None}
    if SKIP_FORMS.match(form):
        return {"relevant": False, "events": [], "summary": f"Form {form}: never deal news (rule).", "by": "rule: form type", "evidence": None}
    if role == "buyer" and mentions_target is False:
        return {"relevant": False, "events": [], "summary": "Buyer filing that does not name the target (rule).",
                "by": "rule: buyer filing without the target's name", "evidence": None}
    return None


# The triage must not see 8-K item numbers (the backtest's ground truth): they are not passed as metadata, and item
# numbers and the standard item headings are masked in the text.
_ITEM_NO = re.compile(r"(?i)\bItems?\s*(?:No\.\s*)?\d{1,2}\.\d{2}\b[.:]?")
_ITEM_TITLES = re.compile(r"(?i)(Entry\s+into\s+a\s+Material\s+Definitive\s+Agreement|Termination\s+of\s+a\s+Material\s+Definitive\s+Agreement|"
                          r"Completion\s+of\s+Acquisition\s+or\s+Disposition\s+of\s+Assets|Results\s+of\s+Operations\s+and\s+Financial\s+Condition|"
                          r"Creation\s+of\s+a\s+Direct\s+Financial\s+Obligation[^\n]{0,160}|Triggering\s+Events\s+That\s+Accelerate[^\n]{0,160}|"
                          r"Costs\s+Associated\s+with\s+Exit\s+or\s+Disposal\s+Activities|Material\s+Impairments|"
                          r"Notice\s+of\s+Delisting\s+or\s+Failure\s+to\s+Satisfy[^\n]{0,120}|Unregistered\s+Sales\s+of\s+Equity\s+Securities|"
                          r"Material\s+Modifications?\s+(?:to|of)\s+Rights\s+of\s+Security\s+Holders|Changes?\s+in\s+Control\s+of\s+Registrant|"
                          r"Departure\s+of\s+Directors\s+or\s+Certain\s+Officers[^\n]{0,200}|Amendments?\s+to\s+Articles\s+of\s+Incorporation\s+or\s+Bylaws[^\n]{0,40}|"
                          r"Submission\s+of\s+Matters\s+to\s+a\s+Vote\s+of\s+Security\s+Holders|Regulation\s+FD\s+Disclosure|"
                          r"Other\s+Events|Financial\s+Statements\s+and\s+Exhibits)")


def mask_items(text: str) -> str:
    return _ITEM_TITLES.sub("[heading removed]", _ITEM_NO.sub("[item]", text))


# ------------------------------------------------------------------ EDGAR: list_new_filings and documents
def _rows(cik: str, max_age_hours: float) -> list[dict]:
    """The filing history with acceptance times (the submissions JSON; edgar.filings_table drops them)."""
    sub = edgar.submissions(cik, max_age_hours=max_age_hours)
    blocks = [sub.get("filings", {}).get("recent", {})]
    for fl in sub.get("filings", {}).get("files", []):
        p = edgar.SUB_DIR / fl["name"]
        if p.exists():
            blocks.append(json.loads(p.read_text()))
    out = []
    for b in blocks:
        n = len(b.get("accessionNumber", []))
        col = lambda k: b.get(k) or [""] * n  # noqa: E731
        for i in range(n):
            out.append({"cik": edgar.cik10(cik), "accession": b["accessionNumber"][i], "form": b["form"][i],
                        "filing_date": b["filingDate"][i], "acceptance": col("acceptanceDateTime")[i] or b["filingDate"][i],
                        "items": [x for x in (col("items")[i] or "").split(",") if x],
                        "primary_document": col("primaryDocument")[i], "description": col("primaryDocDescription")[i],
                        "url": edgar.filing_url(cik, b["accessionNumber"][i])})
    out.sort(key=lambda r: (r["acceptance"], r["accession"]))
    return out


def filing_documents(cik: str, accession: str, live: bool = True) -> dict | None:
    """Every document of a filing: type, file name, description; text for the primary document and EX-2 / EX-10 / EX-99
    exhibits. Cached in data/edgar_cache/monitor/."""
    c = edgar.cik10(cik)
    path = FULL_DIR / c / f"{accession}.json.gz"
    if path.exists():
        return json.load(gzip.open(path, "rt"))
    if not live:
        return None
    url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{accession.replace('-', '')}/{accession}.txt"
    try:
        raw = edgar.fetch(url)
    except edgar.EdgarBlocked:
        raise
    except edgar.EdgarError:                 # www.sec.gov answers 502 now and then: wait, retry, then read the index page
        time.sleep(20)
        try:
            raw = edgar.fetch(url)
        except edgar.EdgarError:
            raw = None
        if raw is None:
            out = _from_index(c, accession)
            if out:
                path.parent.mkdir(parents=True, exist_ok=True)
                with gzip.open(path, "wt", encoding="utf-8") as fh:
                    json.dump(out, fh)
            return out
    if raw is None:
        return None
    txt = raw.decode("latin-1", errors="replace")
    head = txt[: txt.find("</SEC-HEADER>") if "</SEC-HEADER>" in txt else 20000]
    parties = []
    for m in re.finditer(r"\n\s*(FILER|FILED BY|SUBJECT COMPANY):\s*\n(.*?)(?=\n\s*(?:FILER|FILED BY|SUBJECT COMPANY):|\Z)", head, re.S):
        nm = re.search(r"COMPANY CONFORMED NAME:\s*(.+)", m.group(2))
        ck = re.search(r"CENTRAL INDEX KEY:\s*(\d+)", m.group(2))
        parties.append({"role": m.group(1), "name": nm.group(1).strip() if nm else "", "cik": edgar.cik10(ck.group(1)) if ck else ""})
    docs = []
    for m in edgar._DOC_RE.finditer(txt):
        block = m.group(1)
        dtype, seq, fname, desc = (edgar._tag(block[:2000], t) for t in ("TYPE", "SEQUENCE", "FILENAME", "DESCRIPTION"))
        dtype = dtype.upper()
        d = {"type": dtype, "sequence": seq, "filename": fname, "description": desc}
        keep = seq == "1" or dtype.startswith(("EX-2", "EX-99", "EX-10"))
        if keep and not fname.lower().endswith(edgar.BINARY_EXT) and not dtype.startswith(("GRAPHIC", "ZIP", "EX-101")):
            tm = re.search(r"<TEXT>(.*)", block, re.S | re.I)
            body = re.sub(r"</TEXT>\s*$", "", tm.group(1) if tm else "", flags=re.I)
            if not body.lstrip()[:200].lower().startswith(("begin 6", "<pdf>")):
                d["text"] = html_to_text(body)[:3_000_000]
        docs.append(d)
    out = {"cik": c, "accession": accession, "url": url, "parties": parties, "docs": docs}
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(out, fh)
    return out


def _from_index(c: str, accession: str) -> dict | None:
    """Fallback: the filing's index page and its documents one by one."""
    idx = edgar.filing_url(c, accession)
    try:
        raw = edgar.fetch(idx)
    except edgar.EdgarError:
        return None
    if not raw:
        return None
    page = raw.decode("utf-8", errors="replace")
    parties = [{"role": {"Filer": "FILER", "Filed by": "FILED BY", "Subject": "SUBJECT COMPANY"}.get(m.group(2), m.group(2)),
                "name": re.sub(r"\s+", " ", m.group(1)).strip(), "cik": ""}
               for m in re.finditer(r'companyName">([^<(]+?)\s*\((Filer|Filed by|Subject)\)', page)]
    docs = []
    for row in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 4:
            continue
        href = re.search(r'href="([^"]+)"', cells[2])
        seq, desc, dtype = (re.sub(r"<[^>]+>", "", x).strip() for x in (cells[0], cells[1], cells[3]))
        fname = href.group(1).rsplit("/", 1)[-1] if href else ""
        d = {"type": dtype.upper(), "sequence": seq, "filename": fname, "description": desc}
        if href and (seq == "1" or d["type"].startswith(("EX-2", "EX-99"))) and not fname.lower().endswith(edgar.BINARY_EXT):
            body = edgar.fetch("https://www.sec.gov" + href.group(1).replace("/ix?doc=", ""))
            if body:
                d["text"] = html_to_text(body.decode("utf-8", errors="replace"))[:3_000_000]
        docs.append(d)
    return {"cik": c, "accession": accession, "url": idx, "parties": parties, "docs": docs, "source": "index"} if docs else None


def list_new_filings(cik: str, since: str | None = None, until: str | None = None, with_exhibits: bool = True,
                     live: bool = True, max_age_hours: float = 1.0) -> list[dict]:
    """All EDGAR filings of a CIK after `since` (an accession number already seen, an ISO date or a timestamp), up to
    `until` (a date, inclusive), oldest first: form, filing date, acceptance time, 8-K items, and the exhibits (type,
    file name, description). Exhibits are read only for forms the triage rules do not skip."""
    rows = _rows(cik, max_age_hours)
    if since:
        if re.fullmatch(r"\d{10}-\d{2}-\d{6}", since):
            seen = next((r for r in rows if r["accession"] == since), None)
            rows = [r for r in rows if seen and (r["acceptance"], r["accession"]) > (seen["acceptance"], seen["accession"])]
        else:
            rows = [r for r in rows if r["acceptance"] >= since]
    if until:
        rows = [r for r in rows if r["filing_date"] <= until[:10]]
    for r in rows:
        r["exhibits"] = None
        if with_exhibits and not SKIP_FORMS.match(r["form"].strip().upper()) and r["form"].strip().upper() not in DELIST_FORMS:
            try:
                docs = filing_documents(cik, r["accession"], live=live)
            except edgar.EdgarBlocked:
                raise
            except edgar.EdgarError:
                docs = None
            if docs:
                r["exhibits"] = [{k: d[k] for k in ("type", "filename", "description")} for d in docs["docs"] if d["sequence"] != "1"]
                r["filed_by"] = [p["name"] for p in docs["parties"] if p["role"] in ("FILED BY", "FILER")]
    return rows


# ------------------------------------------------------------------ passages of one filing
def filing_chunks(docs: dict) -> list[Chunk]:
    """Primary document and EX-2 / EX-99 exhibits as passages D<doc>-<part>; a merger agreement keeps its sections."""
    out: list[Chunk] = []
    k = 0
    for d in docs["docs"]:
        if "text" not in d or not d["text"].strip() or d["type"].startswith("EX-10"):
            continue
        k += 1
        if d["type"].startswith("EX-2") and edgar.AGREEMENT_TITLE.search(d["text"][:3000]):
            out += chunk_agreement(d["text"])
            continue
        parts = _split_parts(d["text"].strip(), 3500)
        label = d["type"] if d["sequence"] != "1" else f"{d['type']} (main document)"
        out += [Chunk(f"D{k}-{j}", "filing", label, (d.get("description") or "")[:80], "", "", p, j, len(parts))
                for j, p in enumerate(parts, 1)]
    return out


def has_agreement(docs: dict) -> bool:
    return any(d["type"].startswith("EX-2") and "text" in d and edgar._is_agreement({"type": d["type"], "text": d["text"]})
               for d in docs["docs"])


def mentions(docs: dict, names: list[str]) -> bool:
    text = " ".join(d.get("text", "")[:400_000] for d in docs["docs"]).lower()
    return any(n and n.lower() in text for n in names)


def _name_key(company: str) -> str:
    """The distinctive part of a company name ("PTC INC." -> "PTC", "Kenvue Inc." -> "Kenvue")."""
    words = [w for w in re.split(r"[\s,]+", company) if w.lower().strip(".") not in
             {"the", "inc", "corp", "corporation", "company", "co", "holdings", "group", "plc", "ltd", "llc", "sa", "se", "n.v."}]
    return " ".join(words[:2]).strip(" .,") or company


# ------------------------------------------------------------------ the verifier for monitor fields
def _coerce(t: str, v):
    if t == "date":
        d = parse_date(v)
        if d is None:
            raise ValueError("expected a date YYYY-MM-DD")
        return d.isoformat()
    if t == "bool":
        if isinstance(v, bool):
            return v
        if str(v).lower() in ("true", "false"):
            return str(v).lower() == "true"
        raise ValueError("expected true or false")
    if t.startswith("enum:"):
        if str(v) not in t[5:].split(","):
            raise ValueError(f"expected one of {t[5:].split(',')}")
        return str(v)
    if t == "list":
        if isinstance(v, str):
            return [v]
        if not isinstance(v, list):
            raise ValueError("expected a list")
        return [str(x) for x in v]
    return str(v)


def check_update(name: str, obj, chunks: list[Chunk]) -> dict:
    """The verifier's rules for one field: a base-schema field goes to verifier.check_field itself; a status field gets
    the same checks (type, quote verbatim in the cited passage, every number and date of the value in the quote)."""
    if name in FIELD:
        return check_field(name, obj, chunks)
    res = {"field": name, "status": "fail", "reasons": [], "value": None, "section": None, "section_id": None,
           "section_label": None, "quote": None}
    if not isinstance(obj, dict) or "value" not in obj:
        res["reasons"].append("missing: the field was not returned")
        return res
    raw, sec, quote = obj.get("value"), obj.get("section"), obj.get("quote")
    res.update(section=sec, quote=quote)
    if raw is None or raw == "" or raw == [] or (isinstance(raw, str) and raw.strip().lower() in ("null", "none", "not stated", "n/a")):
        res["status"] = "not stated"
        return res
    t = MFIELDS[name][0]
    try:
        val = _coerce(t, raw)
    except (ValueError, TypeError) as e:
        res["value"] = raw
        res["reasons"].append(f"type: {e}")
        return res
    res["value"] = val
    if not quote or not sec:
        res["reasons"].append("no quote or no section given")
        return res
    targets = resolve(sec, chunks)
    if not targets:
        res["reasons"].append(f"cited section {sec!r} does not exist")
        return res
    fams = {c.id.split("-p")[0] for c in targets}
    targets = [c for c in chunks if c.id.split("-p")[0] in fams]
    res["section_id"], res["section_label"] = targets[0].id, targets[0].label
    needle = norm(quote).strip(" .\"'")
    hit = next((c for c in targets if needle and needle in norm(c.text)), None)
    if hit is None:
        res["reasons"].append(f"quote not found verbatim in {targets[0].label}")
        return res
    res["section_id"], res["section_label"] = hit.id, hit.label
    text = " ".join(val) if isinstance(val, list) else str(val)
    dts = [parse_date(val)] if t == "date" else sorted(dates_in(text)) if t in ("string", "list") else []
    nums = [] if t != "string" and t != "list" else [float(x.replace(",", "")) for x in
                                                     re.findall(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)", norm(text))]
    qn, qd = numbers_in(quote), dates_in(quote)
    missing = [x for x in nums if not _num_match(x, qn) and not (dts and x == float(int(x)) and (1900 < x < 2200 or x <= 31))]
    missing += [d.isoformat() for d in dts if d not in qd]
    if missing:
        res["reasons"].append(f"value has {', '.join(str(m) for m in missing)} but the quote does not")
        return res
    res["status"] = "pass"
    return res


def verify_updates(fields: dict | None, names: list[str], chunks: list[Chunk]) -> dict:
    fields = fields if isinstance(fields, dict) else {}
    per = {n: check_update(n, fields.get(n), chunks) for n in names}
    st = [r["status"] for r in per.values()]
    return {"fields": per, "summary": {"pass": st.count("pass"), "fail": st.count("fail"), "not_stated": st.count("not stated")}}


def _field_lines(names: list[str]) -> str:
    out = []
    for n in names:
        if n in FIELD:
            out.append(f"- {n} ({FIELD[n].type.replace('enum:', 'one of: ')}): {FIELD[n].doc}")
        else:
            t, doc = MFIELDS[n]
            out.append(f"- {n} ({t.replace('enum:', 'one of: ')}): {doc}")
    return "\n".join(out)


# ------------------------------------------------------------------ prompts (new in 1.4; the base prompts are untouched)
TRIAGE_SYSTEM = """You screen one new SEC filing for the portfolio manager of a merger-arbitrage fund that holds a position in a
pending acquisition. Decide whether the filing tells the PM something new and material about THIS deal, and which kinds of
event it reports.

Event types (use these names; a filing can report more than one):
- announcement: the deal itself is announced (the press release or first communication of the terms)
- agreement_amendment: the merger agreement is amended
- price_change: the offer price or exchange ratio changes
- proxy_or_tender_document: a proxy statement, information statement, merger prospectus, tender offer statement or
  recommendation statement is filed or amended (an extension of a tender offer's expiration counts here)
- shareholder_vote: the date of the shareholder meeting on the deal is set or moved, or the result of the vote is reported
- approval_received: a regulatory approval is obtained or a waiting period expires
- regulatory_delay: a second request, an in-depth review, a regulator's challenge or another delay of an approval
- outside_date_extension: the outside (end) date of the agreement is extended
- financing: the buyer's financing is arranged, changed or completed
- litigation: a lawsuit or demand about the deal is filed, settled or decided
- competing_bid: another party makes or announces a proposal for the target
- closing: the deal is completed
- termination: the merger agreement is terminated
- other: anything else material to the deal

Not relevant: earnings releases and periodic reports, routine employee, customer or investor communications that only repeat
terms already announced, insider and holder reports, registration housekeeping, and anything not about this deal.

Return one JSON object and nothing else:
{"relevant": true or false, "events": ["..."], "summary": "one sentence on what the filing says about the deal",
 "evidence": "an excerpt of at most 40 words copied character for character from the filing that shows the event, or null"}"""

UPDATE_SYSTEM = f"""You read one new SEC filing about a pending merger and report the deal facts it states for a short list of
fields, for a merger-arbitrage portfolio manager. You cannot see the filing directly: use the tools.

How to work
- Search the filing with its own vocabulary, then read the passages the search points to.
- Quote only from text returned by read_passage, copied character for character. The section is the passage id shown
  there (e.g. "D1-3" or "8.1").
- Report what this filing states. A field the filing does not state is null; do not carry over what you expect, and do
  not describe an absence ("the filing does not describe ...") as a value: that is null.
- When you have looked for every field, call submit_updates once with all fields. A verifier checks every quote; if it
  rejects fields, fix those and call submit_updates again with all fields.

{RULES}"""

UPDATE_TOOLS = [
    {"name": "search_filing",
     "description": "Search the new filing (main document and exhibits). Returns the best-matching passages (id, label, opening words).",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "k": {"type": "integer", "default": 5}},
                      "required": ["query"]}},
    {"name": "read_passage",
     "description": "Full text of one passage by its id (e.g. \"D1-3\").",
     "input_schema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "submit_updates",
     "description": "Submit the fields: each as {value, section, quote}; null value if the filing does not state it.",
     "input_schema": {"type": "object", "properties": {"fields": {"type": "object"}}, "required": ["fields"]}},
]

CARD_SYSTEM = f"""You read the press release that announces a merger, before the merger agreement is public, and fill a
preliminary deal card for a merger-arbitrage portfolio manager. The passages are marked [PR-1], [PR-2], ...

{RULES}

Fields
{{field_list}}

Return one JSON object {{"fields": {{...}}}} with every field above, and nothing else."""

NOTE_SYSTEM = """You write a short "what changed" note for the portfolio manager of a merger arbitrage fund after a new SEC filing
about a deal the fund holds. You receive FACTS (JSON) computed in code: the filing, the event types, the fields that changed
(before, after, the verbatim quote), the timing forecast and the returns before and after, and the urgency.

Rules
- Use only FACTS. Every number you write (prices, percentages, amounts, days, dates) must appear in FACTS as given there.
  Do not compute, convert or annualize anything yourself. Never compare a spread or a return with a probability.
- Say what changed, then what it means for the position in one sentence. Plain and short. No advice beyond the facts.

Return one JSON object and nothing else:
{"headline": "at most 12 words", "what_changed": "1-3 sentences", "so_what": "1 sentence"}"""


# ------------------------------------------------------------------ LLM steps
def _cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n] + " [...]"


def triage_input(ctx: dict, f: dict, docs: dict | None) -> str:
    """What the triage model sees: form, date, filer, exhibit list and text openings. Never the 8-K item numbers."""
    lines = [f"Deal: {ctx['target']} (target), {ctx.get('buyer') or 'buyer not yet known'} (buyer), announced {ctx['announce_date']}.",
             f"New filing: form {f['form']}, filed {f['filing_date']} by {', '.join(f.get('filed_by') or []) or 'unknown'}"
             f" ({'the target' if f.get('role') == 'target' else 'the buyer'}'s filing list)."]
    ex = [d for d in (docs or {}).get("docs", []) if d["sequence"] != "1" and not d["type"].startswith(("GRAPHIC", "EX-101", "ZIP", "XML", "JSON"))]
    if ex:
        lines.append("Exhibits: " + "; ".join(f"{d['type']} {d.get('description') or ''}".strip() for d in ex[:15]))
    budget = 16000
    for d in (docs or {}).get("docs", []):
        if "text" not in d or not d["text"].strip() or not (d["sequence"] == "1" or d["type"].startswith(("EX-99", "EX-2"))):
            continue
        n = 9000 if d["sequence"] == "1" else 4000
        chunk = mask_items(_cut(d["text"], min(n, budget)))
        lines.append(f"\n[{d['type']}{' main document' if d['sequence'] == '1' else ''}]\n{chunk}")
        budget -= len(chunk)
        if budget <= 500:
            break
    return "\n".join(lines)


def triage(ctx: dict, f: dict, docs: dict | None, t: Tally) -> dict:
    user = triage_input(ctx, f, docs)
    r = llm.call(C.EXTRACT_MODEL, [{"role": "user", "content": user}], system=TRIAGE_SYSTEM, max_tokens=1500,
                 effort=C.EXTRACT_EFFORT, tag="monitor:triage")
    t.add(r, "triage")
    try:
        obj = llm.parse_json(r.text)
    except ValueError:
        obj = {}
    ev = [e for e in (obj.get("events") or []) if e in EVENTS]
    out = {"relevant": bool(obj.get("relevant")), "events": ev, "summary": str(obj.get("summary") or "")[:400],
           "evidence": obj.get("evidence"), "by": f"model ({C.EXTRACT_MODEL})"}
    if not out["relevant"]:
        out["events"] = []
    if out["evidence"]:
        out["evidence_valid"] = norm(str(out["evidence"])).strip(" .\"'") in norm(user)
    return out


def run_update(ctx: dict, f: dict, chunks: list[Chunk], names: list[str], t: Tally) -> dict:
    """The v3 pattern on one filing: search / read / submit, one verifier retry; only the fields in `names`."""
    R = Retriever(chunks)
    by = {c.id: c for c in chunks}
    msg = (f"Deal: {ctx['target']} (target), {ctx.get('buyer') or 'buyer'} (buyer). New filing: form {f['form']}, filed "
           f"{f['filing_date']}. Report these fields from this filing only:\n{_field_lines(names)}\nStart by searching the filing.")
    messages = [{"role": "user", "content": msg}]
    trace, subs, verdicts, done, nudged = [], [], [], False, False
    for turn in range(MAX_TURNS):
        r = llm.call(C.EXTRACT_MODEL, messages, system=UPDATE_SYSTEM, tools=UPDATE_TOOLS, max_tokens=6000, effort=C.EXTRACT_EFFORT,
                     tag=f"monitor:update:{turn}", extra={"cache_control": {"type": "ephemeral"}})
        t.add(r, f"update:{turn}")
        messages.append(llm.assistant_turn(r))
        if not r.tool_uses:
            if r.stop_reason == "max_tokens" or nudged:
                break
            nudged = True
            messages.append({"role": "user", "content": "Call submit_updates now with every field."})
            continue
        results = []
        for tu in r.tool_uses:
            name, inp = tu["name"], tu.get("input") or {}
            if name == "search_filing":
                hits = R.search(str(inp.get("query", "")), k=max(1, min(int(inp.get("k", 5) or 5), 8)))
                content = json.dumps([{"id": h["id"], "label": h["label"], "opening": h["snippet"][:200]} for h in hits])
                trace.append({"step": "search", "query": inp.get("query"), "hits": [h["id"] for h in hits]})
            elif name == "read_passage":
                cid = str(inp.get("id", "")).strip()
                c = by.get(cid) or next(iter(resolve(cid, chunks)), None)
                content = f"[{c.id}] {c.label}\n{c.text}" if c else f"No passage with id {cid!r}. Use ids returned by search_filing."
                trace.append({"step": "read", "id": c.id if c else cid})
            elif name == "submit_updates":
                fields = inp.get("fields") if isinstance(inp.get("fields"), dict) else {k: v for k, v in inp.items() if k in names}
                v = verify_updates(fields, names, chunks)
                subs.append(fields); verdicts.append(v)
                failed = [n for n, x in v["fields"].items() if x["status"] == "fail"]
                trace.append({"step": "submit", "n": len(subs), "pass": v["summary"]["pass"], "fail": failed})
                if not failed or len(subs) >= 2:
                    content, done = "Accepted. Thank you.", True
                else:
                    content = failures_message(v).replace("submit_terms", "submit_updates")
            else:
                content = f"Unknown tool {name}."
            results.append({"type": "tool_result", "tool_use_id": tu["id"], "content": content})
        if turn == MAX_TURNS - 4 and not subs:
            results.append({"type": "text", "text": "Few turns are left: call submit_updates with what you have found (null where "
                                                    "the filing does not state a field)."})
        messages.append({"role": "user", "content": results})
        if done:
            break
    if not subs and messages[-1]["role"] == "user":            # out of turns: one call that must submit
        r = llm.call(C.EXTRACT_MODEL, messages, system=UPDATE_SYSTEM, tools=UPDATE_TOOLS, max_tokens=6000, effort=C.EXTRACT_EFFORT,
                     tag="monitor:update:forced", extra={"tool_choice": {"type": "tool", "name": "submit_updates"}})
        t.add(r, "update:forced")
        for tu in r.tool_uses:
            if tu["name"] == "submit_updates":
                inp = tu.get("input") or {}
                fields = inp.get("fields") if isinstance(inp.get("fields"), dict) else {}
                subs.append(fields); verdicts.append(verify_updates(fields, names, chunks))
                trace.append({"step": "submit", "n": len(subs), "forced": True, "pass": verdicts[-1]["summary"]["pass"]})
    if not subs:
        return {"verify": verify_updates({}, names, chunks), "error": "no submission", "trace": trace}
    final = verdicts[-1]
    if len(verdicts) == 2:                       # per field: the second answer if it passes, else the first if it passed
        for n in names:
            if final["fields"][n]["status"] != "pass" and verdicts[0]["fields"][n]["status"] == "pass":
                final["fields"][n] = verdicts[0]["fields"][n]
    return {"verify": final, "error": None, "trace": trace, "submissions": len(subs)}


def preliminary_card(ctx: dict, f: dict, docs: dict, t: Tally) -> dict:
    """Stage 0: the press release alone -> offer, consideration, expected closing, approvals named; verified."""
    pr = next((d for d in docs["docs"] if d["type"].startswith("EX-99") and "text" in d), None) or \
        next((d for d in docs["docs"] if d["sequence"] == "1" and "text" in d), None)
    chunks = chunk_press_release(pr["text"]) if pr else []
    body = "\n\n---\n\n".join(f"[{c.id}] Press release ({c.part}/{c.parts})\n{c.text}" for c in chunks)
    system = CARD_SYSTEM.replace("{field_list}", _field_lines(CARD_FIELDS))
    msgs = [{"role": "user", "content": f"{body}\n\n---\n\nTarget: {ctx['target']}. Fill every field."}]
    ver = None
    for attempt in (1, 2):
        r = llm.call(C.EXTRACT_MODEL, msgs, system=system, max_tokens=3000, effort=C.EXTRACT_EFFORT, tag=f"monitor:card:{attempt}")
        t.add(r, f"card:{attempt}")
        try:
            obj = llm.parse_json(r.text)
            fields = obj.get("fields", obj)
        except ValueError:
            fields = {}
        v = verify_updates(fields, CARD_FIELDS, chunks)
        if ver is not None:                                    # keep first-pass answers that passed
            for n in CARD_FIELDS:
                if v["fields"][n]["status"] != "pass" and ver["fields"][n]["status"] == "pass":
                    v["fields"][n] = ver["fields"][n]
        ver = v
        failed = [n for n, x in v["fields"].items() if x["status"] == "fail"]
        if not failed:
            break
        msgs = msgs + [llm.assistant_turn(r), {"role": "user", "content": failures_message(v).replace("call submit_terms again",
                                                                                                         "return the whole JSON again")}]
    return {"status": "agreement pending", "source": {"accession": f["accession"], "form": f["form"], "filing_date": f["filing_date"],
                                                       "document": pr["filename"] if pr else None},
            "verify": ver, "passages": {c.id: c.text for c in chunks}}


# ------------------------------------------------------------------ diff, recompute, urgency (code)
def _same(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-6 * max(1.0, abs(float(a)))
    if isinstance(a, list) and isinstance(b, list):
        return {norm(x).lower() for x in a} == {norm(x).lower() for x in b}
    return norm(str(a)).lower().strip(" .") == norm(str(b)).lower().strip(" .")


FREE_TEXT = {"regulatory_delay", "financing_status", "litigation", "competing_bid"}
_ABSENT = re.compile(r"(?i)^\W*(the\s+)?(filing|document|8-k|it)\s+(does\s+not|doesn't|did\s+not)|^\W*(no|none)\b|"
                     r"\bnot\s+(described|disclosed|stated|mentioned)\b")


def _facts_in(text: str) -> set:
    t = norm(text)
    return {round(x, 6) for x in numbers_in(t)} | {d.isoformat() for d in dates_in(t)}


def _same_window(a, b, announce: str | None) -> bool:
    """Two statements of the expected closing that parse to the same window are the same statement."""
    if not announce or a is None or b is None:
        return False
    ga, gb = timing.parse_expected_closing(str(a), announce), timing.parse_expected_closing(str(b), announce)
    return bool(ga and gb and ga["lo"] == gb["lo"] and ga["hi"] == gb["hi"])


def diff(terms: dict, verified: dict, source: dict, announce: str | None = None) -> tuple[dict, list[dict]]:
    """Apply the verified values of one update to the current terms. Only values that passed the verifier change the
    state; a list field (approvals received) grows by its new items; an expected closing that parses to the same window
    is unchanged; a free-text field (litigation, financing, delay, competing bid) changes only when the new text carries
    a number or date the old one does not, and a statement of absence ("the filing does not describe ...") is no value.
    Returns (new terms, changes)."""
    new, changes = dict(terms), []
    for n, r in verified.items():
        if r["status"] != "pass":
            continue
        old = (terms.get(n) or {}).get("value")
        val = r["value"]
        if n in FREE_TEXT and _ABSENT.search(str(val)):
            continue
        if isinstance(val, list) and isinstance(old, list):
            add = [x for x in val if norm(x).lower() not in {norm(y).lower() for y in old}]
            if not add:
                continue
            val = old + add
        elif _same(old, val):
            continue
        elif n == "expected_closing" and _same_window(old, val, announce):
            continue
        elif n in FREE_TEXT and old is not None and not (_facts_in(str(val)) - _facts_in(str(old))):
            continue
        new[n] = {"value": val, "status": "pass", "section_id": r["section_id"], "section_label": r["section_label"],
                  "quote": r["quote"], "source": source}
        changes.append({"field": n, "name": NICE.get(n, n), "before": old, "after": val, "quote": r["quote"],
                        "section": r["section_label"], "source": source})
    return new, changes


def recompute(state: dict, as_of: str, price: float | None = None, quote_live: bool = True) -> dict:
    """Timing forecast and returns from the current terms, as of a date (code only)."""
    terms = {k: v.get("value") for k, v in state["terms"].items()}
    if terms.get("closing_date"):
        return {"status": "closed", "as_of": as_of, "closing_date": terms["closing_date"]}
    if terms.get("terminated"):
        return {"status": "terminated", "as_of": as_of}
    b = state.get("base") or {}
    ann = state["announce_date"]
    g = timing.parse_expected_closing(terms.get("expected_closing"), ann, b.get("fiscal_year_end", "1231"))
    fred = market.fred_features(ann)
    dv = b.get("deal_value_usd")
    feats = timing.features_from_terms(terms, b.get("sic", ""), dv / 1e6 if dv else None, g, fred)
    tm = timing.load().predict(feats, ann)
    elapsed = max((date.fromisoformat(as_of[:10]) - date.fromisoformat(ann[:10])).days, 0)
    remaining = max(tm["days"] - elapsed, 10.0)
    ov = returns.offer_value(terms, b.get("acquirer_price"))["value"]
    src = "entered" if price else None
    tk = b.get("ticker")
    if price is None and tk and quote_live:
        q = market.close_on_or_after(tk, as_of) if as_of < date.today().isoformat() else market.last_price(tk)
        if q:
            price, src = q["price"], f"{q['source']} on {q['date']}"
    rt = returns.compute(ov, price, b.get("unaffected_price"), remaining)
    keep = ("offer_value", "price", "spread", "annualized_spread", "p_break", "break_even_p_break", "expected_return",
            "expected_annualized_return")
    return {"status": "pending", "as_of": as_of, "forecast_close": tm["date"], "forecast_days": tm["days"],
            "remaining_days": round(remaining, 1), "stated_closing": g["text"] if g else None, "price_source": src,
            **{k: rt.get(k) for k in keep}}


ACTION_EVENTS = {"termination": "agreement terminated", "price_change": "price change", "regulatory_delay": "second request or other delay",
                 "competing_bid": "competing bid", "outside_date_extension": "outside date extended"}
INFO_EVENTS = {"shareholder_vote", "approval_received", "proxy_or_tender_document", "closing", "agreement_amendment", "financing",
               "litigation", "announcement", "other"}
PRICE_FIELDS = {"offer_price_per_share", "cash_per_share", "exchange_ratio"}


def urgency(events: list[str], changes: list[dict], state: dict, as_of: str) -> tuple[str, list[str]]:
    """action: termination, price change, second request or other delay, competing bid, outside date extended or passed;
    info: dates, approvals received, proxy or tender documents (and the other deal events); none otherwise."""
    why = [ACTION_EVENTS[e] for e in events if e in ACTION_EVENTS]
    fields = {c["field"] for c in changes}
    if fields & PRICE_FIELDS and "price change" not in why:
        why.append("price change (verified)")
    if "outside_date" in fields and state.get("base_done") and "outside date extended" not in why:
        why.append("outside date changed (verified)")
    if "terminated" in fields and "agreement terminated" not in why:
        why.append("agreement terminated (verified)")
    od = parse_date((state["terms"].get("outside_date") or {}).get("value"))
    done = (state["terms"].get("closing_date") or {}).get("value") or (state["terms"].get("terminated") or {}).get("value")
    if od and date.fromisoformat(as_of[:10]) > od and not done and not state.get("outside_passed_flagged"):
        why.append(f"outside date {od.isoformat()} passed without a closing")
        state["outside_passed_flagged"] = True
    if why:
        return "action", why
    info = [e.replace("_", " ") for e in events if e in INFO_EVENTS]
    if info or changes:
        return "info", info or ["fields changed"]
    return "none", []


# ------------------------------------------------------------------ the note ("what changed")
def _fmt(name: str, v) -> str:
    if v is None:
        return "not stated"
    if name in FIELD:
        return memo.fmt_value(name, v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, list):
        return ", ".join(v) if v else "none"
    return str(v)


def _num(v, kind: str) -> str | None:
    if v is None:
        return None
    return memo.usd(v, True) if kind == "usd" else memo.pct(v, 1 if kind == "pct1" else 2)


def note_facts(ctx: dict, f: dict, events: list[str], changes: list[dict], before: dict | None, after: dict, level: str, why: list[str]) -> dict:
    def side(x: dict | None) -> dict | None:
        if not x:
            return None
        if x.get("status") != "pending":
            return {"status": x.get("status"), "closing_date": x.get("closing_date")}
        return {"forecast_close": x.get("forecast_close"), "price": _num(x.get("price"), "usd"), "offer_value": _num(x.get("offer_value"), "usd"),
                "spread": _num(x.get("spread"), "pct"), "annualized_spread": _num(x.get("annualized_spread"), "pct1"),
                "expected_annualized_return": _num(x.get("expected_annualized_return"), "pct1"),
                "stated_expected_closing": x.get("stated_closing")}
    return {"deal": {"target": ctx["target"], "buyer": ctx.get("buyer"), "announced": ctx["announce_date"]},
            "filing": {"form": f["form"], "filed": f["filing_date"], "filed_by": f.get("filed_by")},
            "events": [e.replace("_", " ") for e in events],
            "changes": [{"field": c["name"], "before": _fmt(c["field"], c["before"]), "after": _fmt(c["field"], c["after"]),
                         "quote": c["quote"]} for c in changes],
            "before": side(before), "after": side(after), "urgency": level, "urgency_reasons": why}


def note_check(prose, facts: dict) -> list[str]:
    if not isinstance(prose, dict) or not prose.get("what_changed"):
        return ["the reply is not the requested JSON object"]
    nums, years = memo.allowed_numbers(facts)
    out = []
    for k in ("headline", "what_changed", "so_what"):
        for v in memo_violations(str(prose.get(k, "")), nums, years):
            out.append(f"number {v['token']!r} is not in FACTS (\"...{v['context']}...\")")
    out += memo.break_risk_violations({"summary": "", "risks": [], "thesis_breakers": [prose.get("what_changed", ""), prose.get("so_what", "")],
                                       "monitoring": []}, {"break_risk": None})
    return out


def write_note(facts: dict, t: Tally) -> dict:
    msgs = [{"role": "user", "content": "FACTS:\n" + json.dumps(facts, indent=1) + "\n\nWrite the note."}]
    gate, prose, problems = "human review", None, []
    for attempt in (1, 2):
        r = llm.call(C.MEMO_MODEL, msgs, system=NOTE_SYSTEM, max_tokens=2000, effort=C.MEMO_EFFORT, tag=f"monitor:note:{attempt}")
        t.add(r, f"note:{attempt}")
        try:
            prose = llm.parse_json(r.text)
        except ValueError:
            prose = None
        problems = note_check(prose, facts)
        if not problems:
            gate = "ship" if attempt == 1 else "ship after rewrite"
            break
        msgs = msgs + [llm.assistant_turn(r), {"role": "user", "content": "A checker found these problems:\n- " + "\n- ".join(problems) +
                                               "\nRewrite the whole JSON, using only numbers and dates that appear in FACTS."}]
    return {"prose": prose, "gate": gate, "problems": problems, "model": C.MEMO_MODEL}


# ------------------------------------------------------------------ watchlist
def load_watchlist() -> dict:
    return json.loads(WATCHLIST.read_text()) if WATCHLIST.exists() else {}


def save_watchlist(wl: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    WATCHLIST.write_text(json.dumps(wl, indent=1, default=str))


def new_entry(slug: str, target_cik: str, announce_date: str, buyer_ciks: list[str] | None = None, target: str | None = None,
              buyer: str | None = None) -> dict:
    """A watched deal: CIKs of target and buyer, the last accession seen, the current terms, the last memo or note."""
    return {"deal": slug, "target_cik": edgar.cik10(target_cik), "buyer_ciks": [edgar.cik10(c) for c in buyer_ciks or []],
            "target": target, "buyer": buyer, "announce_date": announce_date, "last_accession": {}, "last_check": None,
            "stage": "watching", "card": None, "base": None, "base_done": False, "terms": {}, "position": None,
            "last_memo": None, "status": "pending"}


# ------------------------------------------------------------------ one filing
def _passages_used(chunks: list[Chunk], ver: dict) -> dict:
    ids = {r["section_id"] for r in ver["fields"].values() if r.get("section_id")}
    return {c.id: {"label": c.label, "text": c.text} for c in chunks if c.id in ids}


def process(entry: dict, f: dict, live: bool = True, notes: bool = True, base_memo: bool = False, quote_live: bool = True,
            log=print) -> dict:
    """Triage -> (stage 0 card | base run | update) -> diff -> timing and returns -> urgency -> note, for one filing."""
    t = Tally()
    t0 = time.monotonic()
    role = f["role"]
    ctx = {"target": entry.get("target") or "the target", "buyer": entry.get("buyer"), "announce_date": entry["announce_date"]}
    ev = {"accession": f["accession"], "form": f["form"], "filing_date": f["filing_date"], "acceptance": f["acceptance"],
          "role": role, "cik": f["cik"], "url": f["url"], "filed_by": f.get("filed_by"), "exhibits": f.get("exhibits"),
          "items": f.get("items"),            # kept for the record and the backtest's ground truth; never shown to the triage
          "changes": [], "urgency": "none", "urgency_reasons": [], "note": None, "update": None, "stage_change": None}
    docs = None
    form = f["form"].strip().upper()
    if not SKIP_FORMS.match(form) and form not in DELIST_FORMS:
        docs = filing_documents(f["cik"], f["accession"], live=live)
    names = [entry.get("target") or "", _name_key(entry.get("target") or "")]
    tri = rule_triage(f, role, mentions(docs, names) if (docs and role == "buyer") else None)
    if tri is None and docs is None:
        tri = {"relevant": False, "events": [], "summary": "Filing documents unavailable.", "by": "rule: no documents", "evidence": None}
    if tri is None:
        tri = triage(ctx, f, docs, t)
    if entry["status"] != "pending" and tri["relevant"]:
        tri = {**tri, "note": f"deal already {entry['status']}"}
    ev["triage"] = tri
    events = tri["events"] if tri["relevant"] else []
    as_of = f["filing_date"]
    before = entry.get("position")
    # stage 0 and the base run
    if docs is not None and role == "target" and not entry["base_done"] and has_agreement(docs):
        log(f"  {f['filing_date']} {f['form']}: merger agreement -> base run")
        from . import pipeline
        try:
            run = pipeline.run(cik=entry["target_cik"], announce_date=f["filing_date"], versions=("v3",), write_memo=base_memo,
                               as_of=as_of, log=lambda m: None)
        except Exception as e:  # noqa: BLE001 - recorded; the card stays
            ev["stage_change"] = {"to": "base run failed", "error": f"{type(e).__name__}: {e}"}
            run = None
        if run:
            entry["base_done"], entry["stage"] = True, "agreement"
            terms = {n: {**v, "source": {"accession": f["accession"], "form": f["form"], "filing_date": f["filing_date"], "by": "base run"}}
                     for n, v in run["terms"].items()}
            kept = []
            if entry.get("card"):                     # the base run replaces the card; card values fill only what it left unstated
                for n, r in entry["card"]["verify"]["fields"].items():
                    if r["status"] == "pass" and n in terms and terms[n]["status"] == "not stated":
                        terms[n] = {"value": r["value"], "status": "pass", "section_id": r["section_id"], "section_label": r["section_label"],
                                    "quote": r["quote"], "source": {**entry["card"]["source"], "by": "preliminary card"}}
                        kept.append(n)
            entry["terms"] = terms
            entry["target"] = entry.get("target") or run["deal"]["company"]
            entry["buyer"] = entry.get("buyer") or (run["terms"].get("acquirer") or {}).get("value")
            mk = run["market"]
            entry["base"] = {"slug": run["slug"], "accession": f["accession"], "sic": run["deal"].get("sic"),
                             "fiscal_year_end": run["deal"].get("fiscal_year_end", "1231"), "ticker": mk.get("target_ticker"),
                             "deal_value_usd": mk.get("deal_value_usd"), "unaffected_price": run["returns"].get("unaffected_price"),
                             "acquirer_price": mk.get("acquirer_price"), "verify": run["extraction"]["verify"]["summary"],
                             "usage": run["usage"]["extraction"]["v3"], "memo_gate": (run.get("memo") or {}).get("gate"),
                             "pipeline_version": run["pipeline_version"]}
            if run.get("memo"):
                entry["last_memo"] = {"kind": "memo", "filing_date": f["filing_date"], "markdown": run["memo"]["markdown"],
                                      "gate": run["memo"]["gate"], "cost_usd": run["memo"]["cost_usd"]}
            entry["card_replaced"] = bool(entry.get("card"))
            ev["stage_change"] = {"to": "agreement: base run", "replaced_card": bool(entry.get("card")), "kept_from_card": kept,
                                  "verify": run["extraction"]["verify"]["summary"], "slug": run["slug"],
                                  "cached_calls": run["usage"]["extraction"]["v3"].get("cached_calls"),
                                  "base_cost_usd": run["usage"]["extraction"]["v3"]["cost_usd"],
                                  "memo": (run.get("memo") or {}).get("markdown")}
            ev["base_terms"] = {n: {k: v[k] for k in ("value", "status", "section_label", "quote")} for n, v in run["terms"].items()}
            ev["base_sections"] = run.get("sections", {})
            entry["position"] = recompute(entry, as_of, quote_live=quote_live)
            ev["position"] = entry["position"]
            ev["urgency"], ev["urgency_reasons"] = "info", ["merger agreement filed: full base run"]
    elif (docs is not None and role == "target" and not entry["base_done"] and not entry.get("card") and "announcement" in events):
        log(f"  {f['filing_date']} {f['form']}: press release before the agreement -> preliminary card")
        card = preliminary_card(ctx, f, docs, t)
        entry["card"], entry["stage"] = card, "agreement pending"
        for n, r in card["verify"]["fields"].items():
            if r["status"] == "pass":
                entry["terms"][n] = {"value": r["value"], "status": "pass", "section_id": r["section_id"], "section_label": r["section_label"],
                                     "quote": r["quote"], "source": {**card["source"], "by": "preliminary card"}}
        if not entry.get("buyer") and (card["verify"]["fields"].get("acquirer") or {}).get("status") == "pass":
            entry["buyer"] = card["verify"]["fields"]["acquirer"]["value"]
        ev["stage_change"] = {"to": "agreement pending: preliminary card", "verify": card["verify"]["summary"]}
        ev["card"] = {n: {k: r[k] for k in ("value", "status", "section_label", "quote", "reasons")} for n, r in card["verify"]["fields"].items()}
        ev["card_passages"] = card["passages"]
        ev["urgency"], ev["urgency_reasons"] = "info", ["deal announced: preliminary card (agreement pending)"]
    elif events and entry["status"] == "pending":
        if entry["base_done"] or entry.get("card"):            # the deal is known: a repeated announcement is not news
            events = [e for e in events if e != "announcement"]
        names_upd = []
        for e in events:
            for n in EVENT_FIELDS.get(e, []):
                if n not in names_upd:
                    names_upd.append(n)
        if names_upd and docs is not None:
            chunks = filing_chunks(docs)
            if chunks:
                up = run_update(ctx, f, chunks, names_upd, t)
                ver = up["verify"]
                ev["update"] = {"fields": {n: {k: r[k] for k in ("value", "status", "section_label", "quote", "reasons")} for n, r in ver["fields"].items()},
                                "summary": ver["summary"], "error": up.get("error"), "trace": up.get("trace"),
                                "passages": _passages_used(chunks, ver)}
                src = {"accession": f["accession"], "form": f["form"], "filing_date": f["filing_date"], "by": "update"}
                entry["terms"], ev["changes"] = diff(entry["terms"], ver["fields"], src, entry["announce_date"])
        if "closing" in events and not (entry["terms"].get("closing_date") or {}).get("value") and form in DELIST_FORMS:
            pass                                          # a delisting form alone: noted, no quoted closing date
        ev["urgency"], ev["urgency_reasons"] = urgency(events, ev["changes"], entry, as_of)
        if entry["base_done"] and (ev["changes"] or ev["urgency"] == "action"):
            entry["position"] = recompute(entry, as_of, quote_live=quote_live)
        ev["position"] = entry.get("position")
        if (entry["terms"].get("closing_date") or {}).get("value"):
            entry["status"] = "closed"
        elif (entry["terms"].get("terminated") or {}).get("value"):
            entry["status"] = "terminated"
        if notes and (ev["changes"] or ev["urgency"] == "action"):
            facts = note_facts(ctx, f, events, ev["changes"], before, entry.get("position") or {}, ev["urgency"], ev["urgency_reasons"])
            nt = write_note(facts, t)
            ev["note"] = {**nt, "facts": facts}
            entry["last_memo"] = {"kind": "note", "filing_date": f["filing_date"], "prose": nt["prose"], "gate": nt["gate"]}
    if ev["note"] is None:
        ev["note_text"] = "no material change" if not ev["stage_change"] else None
    ev["usage"] = {**t.totals(), "wall_seconds": round(time.monotonic() - t0, 2)}
    ev["calls"] = t.calls
    return ev


# ------------------------------------------------------------------ a deal's run
def run_monitor(entry: dict, until: str | None = None, live: bool = True, notes: bool = True, base_memo: bool = False,
                quote_live: bool = True, max_age_hours: float = 1.0, log=print, budget_stop: float | None = None) -> list[dict]:
    """Every new filing of the target and the buyers since the last check, oldest first."""
    since0 = entry.get("since") or entry["announce_date"]
    got = []
    for role, cik in [("target", entry["target_cik"])] + [("buyer", c) for c in entry["buyer_ciks"]]:
        seen = entry["last_accession"].get(cik)
        for r in list_new_filings(cik, since=seen or since0, until=until, live=live, max_age_hours=max_age_hours):
            r["role"] = role
            got.append(r)
    got.sort(key=lambda r: (r["acceptance"], r["accession"]))
    seen_acc, timeline = set(), []
    for f in got:
        if f["accession"] in seen_acc:                     # a filing listed under both CIKs counts once (as the target's)
            continue
        seen_acc.add(f["accession"])
        if entry["status"] != "pending" and f["role"] == "buyer":
            entry["last_accession"][f["cik"]] = f["accession"]
            continue
        if budget_stop is not None and llm.spent() >= budget_stop:
            log(f"budget stop at ledger ${llm.spent():.3f}")
            break
        ev = process(entry, f, live=live, notes=notes, base_memo=base_memo, quote_live=quote_live, log=log)
        timeline.append(ev)
        entry["last_accession"][f["cik"]] = f["accession"]
        tri = ev["triage"]
        log(f"  {f['filing_date']} {f['form']:<12} {'REL' if tri['relevant'] else '   '} {','.join(tri['events']):<36} "
            f"{ev['urgency']:<6} changes={len(ev['changes'])} ${ev['usage']['cost_usd']:.4f}")
    entry["last_check"] = datetime.now().isoformat(timespec="seconds")
    return timeline


def totals(timeline: list[dict]) -> dict:
    calls = [c for ev in timeline for c in ev["calls"]]
    by = {}
    for c in calls:
        k = c["tag"].split(":")[0]
        by.setdefault(k, {"calls": 0, "cost_usd": 0.0})
        by[k]["calls"] += 1
        by[k]["cost_usd"] = round(by[k]["cost_usd"] + c["cost_usd"], 6)
    return {"filings": len(timeline), "to_model": sum(1 for ev in timeline if ev["triage"]["by"].startswith("model")),
            "relevant": sum(1 for ev in timeline if ev["triage"]["relevant"]),
            "action": sum(1 for ev in timeline if ev["urgency"] == "action"), "info": sum(1 for ev in timeline if ev["urgency"] == "info"),
            "notes": sum(1 for ev in timeline if ev["note"]), "llm_calls": len(calls),
            "cost_usd": round(sum(c["cost_usd"] for c in calls), 6), "cached_calls": sum(1 for c in calls if c["cached"]),
            "by_step": by, "llm_seconds": round(sum(c["seconds"] for c in calls), 1),
            "base_cost_usd": round(sum((ev.get("stage_change") or {}).get("base_cost_usd") or 0 for ev in timeline), 6)}


def save_replay(entry: dict, timeline: list[dict]) -> str:
    MON_REPLAYS.mkdir(parents=True, exist_ok=True)
    out = {"schema": 1, "pipeline_version": PIPELINE_VERSION, "created": datetime.now().isoformat(timespec="seconds"),
           "entry": {k: v for k, v in entry.items() if k != "card"}, "card": entry.get("card", {}) and {
               k: v for k, v in entry["card"].items() if k != "passages"}, "timeline": timeline, "totals": totals(timeline)}
    path = MON_REPLAYS / f"{entry['deal']}.json"
    path.write_text(json.dumps(out, indent=1, default=str))
    return str(path)


def list_monitor_replays() -> list[dict]:
    out = []
    for p in sorted(MON_REPLAYS.glob("*.json")):
        try:
            r = json.loads(p.read_text())
        except json.JSONDecodeError:
            continue
        out.append({"deal": r["entry"]["deal"], "target": r["entry"].get("target"), "path": p, "created": r.get("created")})
    return out


def load_monitor_replay(deal: str) -> dict | None:
    for r in list_monitor_replays():
        if r["deal"].upper() == deal.upper():
            return json.loads(r["path"].read_text())
    return None


# ------------------------------------------------------------------ CLI
def _entry_for(deal: str | None, cik: str | None, since: str | None, buyer_ciks: list[str]) -> dict:
    wl = load_watchlist()
    if deal and deal.upper() in wl and not cik:
        e = wl[deal.upper()]
        if buyer_ciks:
            e["buyer_ciks"] = sorted({*e["buyer_ciks"], *(edgar.cik10(c) for c in buyer_ciks)})
        return e
    from . import pipeline
    base = pipeline.load_replay(deal) if deal and not cik else None
    if base:
        d = base["deal"]
        e = new_entry(deal.upper(), d["cik"], since or d["announce_date"], buyer_ciks, d["company"], (base["terms"].get("acquirer") or {}).get("value"))
    elif cik:
        e = new_entry((deal or f"CIK{int(cik)}").upper(), cik, since or date.today().isoformat(), buyer_ciks)
    else:
        raise SystemExit(f"unknown deal {deal!r}: give --cik and --since")
    e["since"] = since or e["announce_date"]
    return e


def print_timeline(timeline: list[dict], head: str = "") -> None:
    if head:
        print(head)
    for ev in timeline:
        tri = ev["triage"]
        mark = {"action": "!!", "info": " i", "none": "  "}[ev["urgency"]]
        print(f"{mark} {ev['filing_date']} {ev['form']:<14} {('relevant: ' + ', '.join(tri['events'])) if tri['relevant'] else 'irrelevant':<46} "
              f"{tri['summary'][:90]}")
        if ev.get("stage_change"):
            print(f"      -> {ev['stage_change']['to']}")
        for c in ev["changes"]:
            print(f"      {c['name']}: {_fmt(c['field'], c['before'])} -> {_fmt(c['field'], c['after'])}  “{(c['quote'] or '')[:100]}”")
        if ev.get("note"):
            p = ev["note"]["prose"] or {}
            print(f"      note ({ev['note']['gate']}): {p.get('headline', '')} {p.get('what_changed', '')}")
        elif ev.get("note_text"):
            print(f"      {ev['note_text']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Monitor a deal from announcement to closing (pipeline 1.4)")
    ap.add_argument("--deal", help="watchlist name or a recorded deal (ticker or slug)")
    ap.add_argument("--cik", help="target CIK (new watchlist entry)")
    ap.add_argument("--buyer-cik", action="append", default=[], help="buyer CIK (repeatable)")
    ap.add_argument("--since", help="start date for a new entry (default: the announcement)")
    ap.add_argument("--until", help="last filing date to process (backtests)")
    ap.add_argument("--replay", action="store_true", help="print the recorded timeline (no key or network)")
    ap.add_argument("--record", action="store_true", help="save the timeline under replays/monitor/")
    ap.add_argument("--memo", action="store_true", help="write the base memo when the agreement arrives")
    ap.add_argument("--no-notes", action="store_true")
    ap.add_argument("--restart", action="store_true", help="forget the watchlist state of this deal and start again")
    ap.add_argument("--quiet", action="store_true", help="print only filings that went to the model")
    a = ap.parse_args(argv)
    if a.replay or not llm.has_key():
        r = load_monitor_replay(a.deal or "") if a.deal else None
        if r is None:
            print("No recorded timeline. Recorded: " + ", ".join(x["deal"] for x in list_monitor_replays()), file=sys.stderr)
            return 2
        tot = r["totals"]
        print_timeline(r["timeline"], f"(recorded {r['created'][:10]}, pipeline {r['pipeline_version']}) {r['entry'].get('target')}: "
                                      f"{tot['filings']} filings, {tot['relevant']} relevant, {tot['action']} action, "
                                      f"${tot['cost_usd']:.4f} LLM cost")
        return 0
    if a.restart and a.deal:
        wl = load_watchlist()
        wl.pop(a.deal.upper(), None)
        save_watchlist(wl)
        (STATE_DIR / f"{a.deal.upper()}_timeline.json").unlink(missing_ok=True)
    e = _entry_for(a.deal, a.cik, a.since, a.buyer_cik)
    tl = run_monitor(e, until=a.until, notes=not a.no_notes, base_memo=a.memo, log=(lambda m: None) if a.quiet else print)
    wl = load_watchlist()
    wl[e["deal"]] = e
    save_watchlist(wl)
    tpath = STATE_DIR / f"{e['deal']}_timeline.json"
    full = (json.loads(tpath.read_text()) if tpath.exists() else []) + tl
    tpath.write_text(json.dumps(full, indent=1, default=str))
    print_timeline([ev for ev in tl if not a.quiet or ev["triage"]["by"].startswith("model") or ev["triage"]["relevant"]],
                   f"{e.get('target')}: {len(tl)} new filings")
    if a.record:
        print("recorded:", save_replay(e, full))
    return 0


if __name__ == "__main__":
    sys.exit(main())
