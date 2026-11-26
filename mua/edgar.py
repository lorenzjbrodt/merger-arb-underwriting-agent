"""SEC EDGAR: ticker -> CIK, the filing history, and the deal's announcement documents.

Sources, in order, for a filing's documents:
  1. this repo's cache        data/edgar_cache/filings/<cik10>/<accession>.json.gz
  2. the local mirror         Project 1's cache of public filings (read only; MUA_P1_ROOT)
  3. www.sec.gov              the complete submission text file; needs SEC_USER_AGENT (403 otherwise)
data.sec.gov (submissions) and efts.sec.gov (search) answer without a contact address.
Requests are throttled to at most config.SEC_MAX_PER_SEC per second.
"""
from __future__ import annotations

import gzip
import json
import re
import shutil
import threading
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

from . import config as C

FIL_DIR = C.EDGAR_CACHE / "filings"
SUB_DIR = C.EDGAR_CACHE / "submissions"
MIRROR = C.P1_ROOT / "data" / "edgar_cache" / "filings"
BINARY_EXT = (".pdf", ".jpg", ".jpeg", ".gif", ".png", ".xls", ".xlsx", ".zip", ".xml", ".xsd", ".js", ".css")
TENDER_FORMS = ("SC TO-T", "SC TO-T/A", "SC 14D9", "SC 14D9/A", "SC TO-C", "SC14D9C")
PR_FORMS = ("8-K", "425", "DEFA14A", "SC TO-C", "SC14D9C", "SC 14D9", "SC TO-T")
AGREEMENT_TITLE = re.compile(
    r"AGREEMENT\s+AND\s+PLAN\s+OF\s+(MERGER|REORGANIZATION|AMALGAMATION|CONSOLIDATION)|PLAN\s+AND\s+AGREEMENT\s+OF\s+MERGER|"
    r"\bMERGER\s+AGREEMENT\b|AGREEMENT\s+OF\s+MERGER|TRANSACTION\s+AGREEMENT|BUSINESS\s+COMBINATION\s+AGREEMENT|"
    r"ARRANGEMENT\s+AGREEMENT", re.I)
AMENDMENT_TITLE = re.compile(r"^\W*(FIRST|SECOND|THIRD|\w+)?\s*AMENDMENT\b|AMENDMENT\s+NO\.", re.I)


class EdgarError(RuntimeError):
    pass


class EdgarBlocked(EdgarError):
    """www.sec.gov refused the request (no contact address in the User-Agent)."""


class _Limiter:
    def __init__(self, per_sec: float):
        self.dt, self.lock, self.next = 1.0 / per_sec, threading.Lock(), 0.0

    def wait(self) -> None:
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.dt
        if t > now:
            time.sleep(t - now)


_LIMIT = _Limiter(C.SEC_MAX_PER_SEC)
_session = None


def _sess() -> requests.Session:
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": C.SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"})
    return _session


def fetch(url: str, tries: int = 4) -> bytes | None:
    """GET with throttling and backoff. None on 404; EdgarBlocked on 403 from www.sec.gov."""
    delay = 1.5
    for attempt in range(tries):
        _LIMIT.wait()
        try:
            r = _sess().get(url, timeout=60)
        except requests.RequestException as e:
            if attempt == tries - 1:
                raise EdgarError(f"network error for {url}: {e}") from e
            time.sleep(delay); delay *= 2
            continue
        if r.status_code == 200:
            return r.content
        if r.status_code == 404:
            return None
        if r.status_code == 403 and "www.sec.gov" in url:
            raise EdgarBlocked("www.sec.gov returned 403: set SEC_USER_AGENT (\"Your Name your-contact-address\") "
                               "in .env or the environment")
        if r.status_code in (403, 429, 500, 502, 503):
            time.sleep(delay * (3 if r.status_code in (403, 429) else 1)); delay *= 2
            continue
        raise EdgarError(f"HTTP {r.status_code} for {url}")
    raise EdgarError(f"giving up on {url}")


def cik10(cik: str | int) -> str:
    return str(int(str(cik).strip())).zfill(10)


# ------------------------------------------------------------------ identifiers
def lookup(query: str) -> list[dict]:
    """EDGAR company search (efts): [{cik, name, tickers}] best first."""
    from urllib.parse import quote
    raw = fetch(f"https://efts.sec.gov/LATEST/search-index?keysTyped={quote(query)}")
    hits = json.loads(raw or b"{}").get("hits", {}).get("hits", [])
    return [{"cik": cik10(h["_id"]), "name": h["_source"].get("entity", ""), "tickers": (h["_source"].get("tickers") or "")} for h in hits]


def ticker_to_cik(ticker: str) -> str:
    t = ticker.strip().upper()
    path = C.EDGAR_CACHE / "company_tickers.json"
    if not path.exists():
        try:
            raw = fetch("https://www.sec.gov/files/company_tickers.json")
            if raw:
                path.write_bytes(raw)
        except EdgarBlocked:
            pass
    if path.exists():
        for row in json.loads(path.read_text()).values():
            if row.get("ticker", "").upper() == t:
                return cik10(row["cik_str"])
    for h in lookup(t):
        if t in [x.strip().upper() for x in h["tickers"].split(",")]:
            return h["cik"]
    raise EdgarError(f"no CIK found for ticker {ticker}")


def submissions(cik: str, max_age_hours: float = 12.0) -> dict:
    """Company facts and the full filing history (recent block plus older pages), cached."""
    c = cik10(cik)
    path = SUB_DIR / f"CIK{c}.json"
    fresh = path.exists() and (time.time() - path.stat().st_mtime) < max_age_hours * 3600
    if not fresh:
        try:
            raw = fetch(f"https://data.sec.gov/submissions/CIK{c}.json")
            if raw:
                SUB_DIR.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        except EdgarError:
            if not path.exists():
                raise
    if not path.exists():
        raise EdgarError(f"no submissions for CIK {c}")
    sub = json.loads(path.read_text())
    for f in sub.get("filings", {}).get("files", []):
        p = SUB_DIR / f["name"]
        if not p.exists():
            try:
                raw = fetch(f"https://data.sec.gov/submissions/{f['name']}")
                if raw:
                    p.write_bytes(raw)
            except EdgarError:
                continue
    return sub


def filings_table(sub: dict) -> list[dict]:
    blocks = [sub.get("filings", {}).get("recent", {})]
    for f in sub.get("filings", {}).get("files", []):
        p = SUB_DIR / f["name"]
        if p.exists():
            blocks.append(json.loads(p.read_text()))
    out = []
    for b in blocks:
        n = len(b.get("accessionNumber", []))
        for i in range(n):
            out.append({"accession": b["accessionNumber"][i], "form": b["form"][i], "filing_date": b["filingDate"][i],
                        "report_date": (b.get("reportDate") or [""] * n)[i], "items": (b.get("items") or [""] * n)[i],
                        "primary_document": (b.get("primaryDocument") or [""] * n)[i]})
    out.sort(key=lambda r: (r["filing_date"], r["accession"]))
    return out


def filing_url(cik: str, accession: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{accession}-index.htm"


def doc_url(cik: str, accession: str, filename: str) -> str:
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{filename}"


# ------------------------------------------------------------------ documents
_DOC_RE = re.compile(r"<DOCUMENT>(.*?)</DOCUMENT>", re.S | re.I)


def _tag(block: str, tag: str) -> str:
    m = re.search(rf"<{tag}>([^\n<]*)", block, re.I)
    return m.group(1).strip() if m else ""


def parse_submission(raw: str, form: str) -> list[dict]:
    """Split a complete submission text file into documents; keep the primary, EX-99.* and EX-2.*."""
    docs = []
    for m in _DOC_RE.finditer(raw):
        block = m.group(1)
        head = block[:2000]
        dtype, seq, fname, desc = (_tag(head, t) for t in ("TYPE", "SEQUENCE", "FILENAME", "DESCRIPTION"))
        dtype = dtype.upper()
        keep = seq == "1" or dtype == form.upper() or dtype.startswith("EX-99") or dtype == "EX-2" or dtype.startswith("EX-2.")
        if not keep or fname.lower().endswith(BINARY_EXT):
            continue
        tm = re.search(r"<TEXT>(.*)", block, re.S | re.I)
        text = re.sub(r"</TEXT>\s*$", "", tm.group(1) if tm else "", flags=re.I)
        if text.lstrip()[:200].lower().startswith(("begin 6", "<pdf>")):
            continue
        docs.append({"type": dtype, "sequence": seq, "filename": fname, "description": desc, "primary": seq == "1", "text": text})
    return docs


def load_filing(cik: str, accession: str, form: str = "8-K", live: bool = True) -> dict | None:
    """Documents of one filing: repo cache, then the Project 1 mirror, then www.sec.gov."""
    c = cik10(cik)
    path = FIL_DIR / c / f"{accession}.json.gz"
    if path.exists():
        return json.load(gzip.open(path, "rt"))
    mp = MIRROR / c / f"{accession}.json.gz"
    if mp.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(mp, path)
        d = json.load(gzip.open(path, "rt"))
        d["source"] = "mirror"
        return d
    if not live:
        return None
    url = f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{accession.replace('-', '')}/{accession}.txt"
    raw = fetch(url)
    docs = parse_submission(raw.decode("latin-1", errors="replace"), form) if raw else []
    payload = {"cik": c, "accession": accession, "form": form, "url": url, "missing": raw is None, "docs": docs, "source": "live"}
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh)
    return payload


def doc_title(html: str, n: int = 6000) -> str:
    from .chunking import html_to_text
    return html_to_text(html[: n * 6])[:n]


# ------------------------------------------------------------------ the announcement
@dataclass
class Announcement:
    cik: str
    company: str
    tickers: list[str]
    sic: str
    sic_description: str
    exchange: list[str]
    agreement: dict                       # {accession, form, filing_date, filename, url, html, source}
    press_release: dict | None            # same keys, or None
    announce_date: str                    # filing date of the agreement 8-K (or the date given)
    tender_filings: list[dict] = field(default_factory=list)
    closing: dict | None = None           # {date, evidence, accession} when EDGAR shows the deal closed
    fiscal_year_end: str = "1231"
    notes: list[str] = field(default_factory=list)

    def public(self) -> dict:
        d = self.__dict__.copy()
        d["agreement"] = {k: v for k, v in self.agreement.items() if k != "html"}
        d["press_release"] = {k: v for k, v in self.press_release.items() if k != "html"} if self.press_release else None
        return d


def _d(s: str) -> date:
    return datetime.strptime(s[:10], "%Y-%m-%d").date()


def _is_agreement(doc: dict) -> bool:
    if not (doc["type"] == "EX-2" or doc["type"].startswith("EX-2.")):
        return False
    head = doc_title(doc["text"], 3000)
    first = head.strip()[:300]
    return bool(AGREEMENT_TITLE.search(head)) and not AMENDMENT_TITLE.search(first)


def _looks_like_pr(doc: dict) -> bool:
    if not doc["type"].startswith("EX-99"):
        return False
    t = doc_title(doc["text"], 8000).lower()
    return any(w in t for w in ("merger", "to acquire", "acquisition of", "will acquire", "to be acquired", "definitive agreement"))


def find_announcement(cik: str, announce_date: str | None = None, live: bool = True) -> Announcement:
    """The 8-K that files the merger agreement (EX-2.x), its press release, and tender-offer filings."""
    sub = submissions(cik)
    rows = filings_table(sub)
    c = cik10(cik)
    cands = [r for r in rows if r["form"] in ("8-K", "8-K/A") and "1.01" in (r["items"] or "")]
    if announce_date:
        a = _d(announce_date)
        cands = [r for r in cands if a - timedelta(days=3) <= _d(r["filing_date"]) <= a + timedelta(days=10)]
        cands.sort(key=lambda r: abs((_d(r["filing_date"]) - a).days))
    else:
        cands.sort(key=lambda r: r["filing_date"], reverse=True)
        cands = cands[:12]
    notes, agreement, filing = [], None, None
    blocked = None
    for r in cands:
        try:
            f = load_filing(c, r["accession"], r["form"], live=live)
        except EdgarBlocked as e:
            blocked = e
            continue
        if not f:
            continue
        for doc in f.get("docs", []):
            if _is_agreement(doc):
                agreement, filing = doc, {**r, "source": f.get("source", "cache")}
                break
        if agreement:
            break
    if agreement is None:
        if blocked:
            raise blocked
        raise EdgarError(f"no merger agreement (EX-2.x) found in the 8-K filings of CIK {c}"
                         + (f" around {announce_date}" if announce_date else ""))
    ag = {"accession": filing["accession"], "form": filing["form"], "filing_date": filing["filing_date"],
          "filename": agreement["filename"], "url": doc_url(c, filing["accession"], agreement["filename"]),
          "index_url": filing_url(c, filing["accession"]), "html": agreement["text"], "source": filing["source"]}
    ann = announce_date or filing["filing_date"]
    # press release: EX-99.x of the same filing, else another filing within two days
    pr = None
    f = load_filing(c, filing["accession"], filing["form"], live=live)
    for doc in f.get("docs", []):
        if _looks_like_pr(doc):
            pr = {"accession": filing["accession"], "form": filing["form"], "filing_date": filing["filing_date"],
                  "filename": doc["filename"], "url": doc_url(c, filing["accession"], doc["filename"]),
                  "index_url": filing_url(c, filing["accession"]), "html": doc["text"], "source": filing["source"]}
            break
    if pr is None:
        fd = _d(filing["filing_date"])
        near = [r for r in rows if r["form"] in PR_FORMS and abs((_d(r["filing_date"]) - fd).days) <= 2 and r["accession"] != filing["accession"]]
        for r in near:
            try:
                g = load_filing(c, r["accession"], r["form"], live=live)
            except EdgarBlocked:
                continue
            for doc in (g or {}).get("docs", []):
                if _looks_like_pr(doc):
                    pr = {"accession": r["accession"], "form": r["form"], "filing_date": r["filing_date"], "filename": doc["filename"],
                          "url": doc_url(c, r["accession"], doc["filename"]), "index_url": filing_url(c, r["accession"]),
                          "html": doc["text"], "source": g.get("source", "cache")}
                    break
            if pr:
                break
    if pr is None:
        notes.append("no press release found next to the agreement; expected closing may be missing")
    a0 = _d(ann)
    tender = [{"form": r["form"], "filing_date": r["filing_date"], "accession": r["accession"], "url": filing_url(c, r["accession"])}
              for r in rows if r["form"] in TENDER_FORMS and a0 - timedelta(days=1) <= _d(r["filing_date"]) <= a0 + timedelta(days=120)]
    return Announcement(cik=c, company=sub.get("name", ""), tickers=sub.get("tickers", []) or [], sic=str(sub.get("sic", "")),
                        sic_description=sub.get("sicDescription", ""), exchange=sub.get("exchanges", []) or [],
                        agreement=ag, press_release=pr, announce_date=ann, tender_filings=tender,
                        closing=closing_info(rows, ann, c), notes=notes,
                        fiscal_year_end=str(sub.get("fiscalYearEnd") or "1231"))


def closing_info(rows: list[dict], announce_date: str, cik: str) -> dict | None:
    """When EDGAR shows the target was acquired: the completion 8-K (Item 2.01 together with a delisting, change of
    control or rights item; its event date), else the exchange's Form 25 or the Form 15 deregistration."""
    a = _d(announce_date)
    after = [r for r in rows if _d(r["filing_date"]) > a]
    for r in after:
        items = set((r["items"] or "").split(","))
        if r["form"] in ("8-K", "8-K/A") and "2.01" in items and items & {"3.01", "5.01", "3.03", "5.03"}:
            d0 = r["report_date"] or r["filing_date"]
            return {"date": d0, "evidence": f"8-K Items {r['items']} (completion of the acquisition), filed {r['filing_date']}",
                    "accession": r["accession"], "url": filing_url(cik, r["accession"])}
    for forms, lab in ((("25-NSE", "25"), "Form 25 (delisting)"), (("15-12B", "15-12G", "15-15D"), "Form 15 (deregistration)")):
        for r in after:
            if r["form"] in forms:
                return {"date": r["filing_date"], "evidence": f"{lab}, filed {r['filing_date']}", "accession": r["accession"],
                        "url": filing_url(cik, r["accession"])}
    return None


def full_text_search(q: str, forms: str = "8-K", start: str = "2024-01-01", end: str | None = None, page_from: int = 0) -> dict:
    """EDGAR full-text search (efts.sec.gov)."""
    from urllib.parse import quote
    end = end or date.today().isoformat()
    url = (f"https://efts.sec.gov/LATEST/search-index?q={quote(q)}&forms={quote(forms)}&dateRange=custom"
           f"&startdt={start}&enddt={end}&from={page_from}")
    return json.loads(fetch(url) or b"{}")


def mirror_available() -> bool:
    return MIRROR.exists()


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=str))
