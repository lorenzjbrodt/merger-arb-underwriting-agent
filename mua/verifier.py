"""Deterministic checks between the LLM and the PM. No LLM here.

Per extracted field: pass / fail / not stated.
  - present:  every field of the contract is returned (null = explicitly "not stated");
  - type:     the value has the field's type (number, date, true/false, one of the allowed words, list);
  - quote:    the quote appears verbatim in the cited section (whitespace, quote marks and dashes normalized);
  - numbers:  every number, amount and date in the value appears in the quote.
For the memo: every number in the prose equals a number computed in code (rounding to the precision shown).
"""
from __future__ import annotations

import re
from datetime import date

from .chunking import Chunk, defined_term_at, resolve
from .schema import FIELD, NAMES

_TRANS = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "`": "'", "–": "-", "—": "-", "‑": "-", "−": "-",
                        " ": " ", " ": " "})


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).translate(_TRANS)).strip()


# ------------------------------------------------------------------ numbers and dates in text
_MULT = {"thousand": 1e3, "million": 1e6, "mm": 1e6, "billion": 1e9, "bn": 1e9}
_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?:\s*(thousand|million|billion|mm|bn)\b)?", re.I)
_UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
          "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_WORDNUM = re.compile(r"\b(?:(one|two|three)\s+hundred(?:\s+and)?\s+)?(?:(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
                      r"(?:[-\s](one|two|three|four|five|six|seven|eight|nine))?|(one|two|three|four|five|six|seven|eight|nine|ten|"
                      r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen))\b", re.I)
_MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                       "october", "november", "december"], 1)}
_MON_RE = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
_DATE1 = re.compile(_MON_RE + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", re.I)
_DATE2 = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_DATE3 = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?" + _MON_RE + r",?\s+(\d{4})", re.I)
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def _month(s: str) -> int:
    s = s.lower().rstrip(".")
    return next(v for k, v in _MONTHS.items() if k.startswith(s[:3]))


def numbers_in(text: str) -> list[float]:
    t = norm(text)
    out = []
    for m in _NUM.finditer(t):
        base = float(m.group(1).replace(",", "") + (m.group(2) or ""))
        out.append(base)
        if m.group(3):
            out.append(base * _MULT[m.group(3).lower()])
    for m in _WORDNUM.finditer(t):
        v = 0
        if m.group(1):
            v += _UNITS[m.group(1).lower()] * 100
        if m.group(2):
            v += _TENS[m.group(2).lower()] + (_UNITS[m.group(3).lower()] if m.group(3) else 0)
        if m.group(4):
            v += _UNITS[m.group(4).lower()]
        out.append(float(v))
    return out


def dates_in(text: str) -> set[date]:
    t = norm(text)
    out = set()
    for m in _DATE1.finditer(t):
        try:
            out.add(date(int(m.group(3)), _month(m.group(1)), int(m.group(2))))
        except ValueError:
            pass
    for m in _DATE3.finditer(t):
        try:
            out.add(date(int(m.group(3)), _month(m.group(2)), int(m.group(1))))
        except ValueError:
            pass
    for m in _DATE2.finditer(t):
        try:
            out.add(date(int(m.group(3)), int(m.group(1)), int(m.group(2))))
        except ValueError:
            pass
    for m in _ISO.finditer(t):
        try:
            out.add(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        except ValueError:
            pass
    return out


def parse_date(v) -> date | None:
    if isinstance(v, date):
        return v
    m = _ISO.fullmatch(str(v).strip()) if v is not None else None
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _num_match(v: float, pool: list[float]) -> bool:
    return any(abs(q - v) <= 1e-6 * max(1.0, abs(v)) for q in pool)


# ------------------------------------------------------------------ value types
def coerce(name: str, v):
    """The value in its field's type, or raise ValueError."""
    t = FIELD[name].type
    if v is None:
        return None
    if t == "number":
        if isinstance(v, bool):
            raise ValueError("expected a number")
        return float(str(v).replace(",", "").replace("$", "")) if isinstance(v, str) else float(v)
    if t == "bool":
        if isinstance(v, bool):
            return v
        if str(v).lower() in ("true", "false"):
            return str(v).lower() == "true"
        raise ValueError("expected true or false")
    if t.startswith("enum:"):
        allowed = t[5:].split(",")
        if str(v) not in allowed:
            raise ValueError(f"expected one of {allowed}")
        return str(v)
    if t == "date":
        d = parse_date(v)
        if d is None:
            raise ValueError("expected a date YYYY-MM-DD")
        return d.isoformat()
    if t == "list":
        if isinstance(v, str):
            return [v]
        if not isinstance(v, list):
            raise ValueError("expected a list")
        return [str(x) for x in v]
    if t == "number_or_date":
        d = parse_date(v)
        if d:
            return d.isoformat()
        return float(str(v).replace(",", "")) if isinstance(v, str) else float(v)
    return str(v)          # string, date_or_text


def value_numbers(name: str, v) -> tuple[list[float], list[date]]:
    """Numbers and dates in a value that the quote must contain."""
    t = FIELD[name].type
    if v is None or t in ("bool",) or t.startswith("enum:"):
        return [], []
    if t == "number":
        return [float(v)], []
    d = parse_date(v) if isinstance(v, str) else None
    if d:
        return [], [d]
    if t == "number_or_date":
        return [float(v)], []
    text = " ".join(v) if isinstance(v, list) else str(v)
    # cross-references ("Section 8.1(d)", "Sections 7.1(b) and 7.1(c)") are not deal figures: not required in the quote
    text = re.sub(r"(?:Sections?|§§?)\s*\d+(?:\.\d+)*(?:\([a-zA-Z0-9]+\))*(?:\s*(?:,|and|or|through|to)\s*\d+(?:\.\d+)*(?:\([a-zA-Z0-9]+\))*)*",
                  " ", text)
    nums = [float(x.replace(",", "")) for x in re.findall(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)", norm(text))]
    return nums, sorted(dates_in(text))


def is_null(v) -> bool:
    return v is None or v == "" or v == [] or (isinstance(v, str) and v.strip().lower() in ("null", "none", "not stated", "n/a"))


# ------------------------------------------------------------------ the field check
def check_field(name: str, obj, chunks: list[Chunk], markers: dict[str, str] | None = None) -> dict:
    res = {"field": name, "status": "fail", "reasons": [], "value": None, "section": None, "section_id": None,
           "section_label": None, "quote": None}
    if not isinstance(obj, dict) or "value" not in obj:
        res["reasons"].append("missing: the field was not returned")
        return res
    raw, sec, quote = obj.get("value"), obj.get("section"), obj.get("quote")
    res.update(section=sec, quote=quote)
    if is_null(raw):
        res.update(status="not stated", value=None)
        return res
    try:
        val = coerce(name, raw)
    except (ValueError, TypeError) as e:
        res["value"] = raw
        res["reasons"].append(f"type: {e}")
        return res
    res["value"] = val
    if not quote or not sec:
        res["reasons"].append("no quote or no section given")
        return res
    targets = resolve(sec, chunks, markers)
    if not targets:
        res["reasons"].append(f"cited section {sec!r} does not exist")
        return res
    fams = {c.id.split("-p")[0] for c in targets}            # the cited section is the whole section: its parts are
    targets = [c for c in chunks if c.id.split("-p")[0] in fams]   # only how the chunker split a long section
    res["section_id"] = targets[0].id
    res["section_label"] = targets[0].short_label
    hay = norm(" ".join(c.text for c in targets))
    needle = norm(quote).strip(" .\"'")
    term, context = None, ""
    for c in targets:
        flat = norm(c.text)
        i = flat.find(needle) if needle else -1
        if i >= 0:
            res["section_id"] = c.id
            term = defined_term_at(flat, i) if "“" in c.heading or "definition" in c.heading.lower() else None
            if term:
                res["section_label"] = f"{c.short_label} (definition of “{term}”)"
            context = flat[max(0, i - 400):i + len(needle) + 200]
            break
    if not needle or needle not in hay:
        elsewhere = [c.id for c in chunks if needle and needle in norm(c.text)]
        msg = f"quote not found verbatim in {targets[0].short_label}"
        if elsewhere:
            msg += f" (it appears in {', '.join(elsewhere[:3])})"
        res["reasons"].append(msg)
        return res
    nums, dts = value_numbers(name, val)
    qn, qd = numbers_in(quote), dates_in(quote)
    missing = [x for x in nums if not _num_match(x, qn) and not (dts and x == float(int(x)) and 1900 < x < 2200)]
    missing += [d.isoformat() for d in dts if d not in qd]
    if missing:
        res["reasons"].append(f"value has {', '.join(str(int(x) if isinstance(x, float) and x.is_integer() else x) for x in missing)} "
                              "but the quote does not")
        return res
    why = meaning_check(name, term, context)
    if why:
        res["reasons"].append(why)
        return res
    res["status"] = "pass"
    return res


# Meaning rules: a few deterministic checks on WHERE a grounded quote comes from (found in the first runs: EA's 45-day
# "Window Shop Period", in which the target may only answer unsolicited bids, was read as a go-shop).
_GO_SHOP_TERM = re.compile(r"(?i)go[\s\-]?shop|no[\s\-]?shop period start|solicitation period|excluded party")


def meaning_check(name: str, term: str | None, context: str) -> str | None:
    if name not in ("go_shop_days", "go_shop_reduced_fee_usd"):
        return None
    if re.search(r"(?i)window[\s\-]?shop", f"{term or ''} {context}") and not re.search(r"(?i)go[\s\-]?shop", context):
        return "meaning: the quote is about a window-shop period (the target may only answer unsolicited bids), not a go-shop"
    if name == "go_shop_days" and term and not _GO_SHOP_TERM.search(term):
        return f"meaning: the quote comes from the definition of “{term}”, which is not a go-shop term"
    return None


def verify(fields: dict | None, chunks: list[Chunk], markers: dict[str, str] | None = None) -> dict:
    fields = fields if isinstance(fields, dict) else {}
    per = {n: check_field(n, fields.get(n), chunks, markers) for n in NAMES}
    st = [r["status"] for r in per.values()]
    missing = sum(1 for r in per.values() if r["status"] == "fail" and r["reasons"] and r["reasons"][0].startswith("missing"))
    fail = st.count("fail") - missing
    given = st.count("pass") + fail                       # fields with a value (missing ones are not answers)
    return {"fields": per, "summary": {"pass": st.count("pass"), "fail": fail, "missing": missing, "not_stated": st.count("not stated"),
                                       "given": given, "pass_rate": round(st.count("pass") / given, 3) if given else None}}


def failures_message(result: dict) -> str:
    """The verifier's answer to the agent: which fields failed and why."""
    bad = [r for r in result["fields"].values() if r["status"] == "fail"]
    if not bad:
        return "All fields passed the verifier."
    lines = [f"- {r['field']}: {'; '.join(r['reasons'])}" for r in bad]
    return ("The verifier rejected these fields:\n" + "\n".join(lines) +
            "\nFix them (search and read again; quote character for character from read_section output, or return null if the "
            "documents do not state the term) and call submit_terms again with all fields.")


# ------------------------------------------------------------------ memo numbers
_TOKEN = re.compile(r"(?<![\w.\-/])(\$)?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s*(%|percent|bn|billion|million|m\b|days?|months?|bps)?", re.I)
_REF = re.compile(r"(Sections?|§|Rule|Item|Form|Article|Schedule|Exhibit|Annex|S-|PR-|Part)\s*$", re.I)


def memo_violations(text: str, allowed: list[float], years: set[int]) -> list[dict]:
    """Numbers in memo prose that do not match a number computed in code (within the precision shown)."""
    out = []
    t = norm(text)
    for m in _TOKEN.finditer(t):
        before = t[max(0, m.start() - 12):m.start()]
        if _REF.search(before) or re.search(r"\d\.$", before) or re.search(r"[A-Za-z]-$", before):
            continue                                       # a section or form reference, not a figure
        whole, dec, unit = m.group(2), m.group(3) or "", (m.group(4) or "").lower()
        v = float(whole.replace(",", "") + dec)
        if not dec and not m.group(1) and not unit:
            if 1 <= v <= 10:
                continue                                   # counts ("three risks", "2 approvals")
            if int(v) in years:
                continue
        step = 10 ** -len(dec[1:]) if dec else 1.0
        cands = [v]
        if unit in ("bn", "billion"):
            cands = [v * 1e9, v * 1e3, v]                  # $1.2 billion against dollars or millions
        elif unit in ("million", "m"):
            cands = [v * 1e6, v]
        tol = step / 2 + 1e-9
        ok = any(abs(c - a) <= tol * (c / v if v else 1) for c in cands for a in allowed)
        if not ok:
            out.append({"token": m.group(0).strip(), "context": t[max(0, m.start() - 40):m.end() + 30]})
    return out


def reverify(stored: dict, chunks: list[Chunk]) -> dict:
    """Re-check stored verifier output against the documents with the current rules (no LLM call): each answer
    is re-submitted with the passage id it was resolved to."""
    raw = {}
    for n in NAMES:
        f = stored.get(n) or {}
        if any(r.startswith("missing") for r in f.get("reasons", [])):
            continue
        if f.get("status") == "not stated" or f.get("value") is None and not f.get("reasons"):
            raw[n] = {"value": None, "section": None, "quote": None}
        else:
            raw[n] = {"value": f.get("value"), "section": f.get("section_id") or f.get("section"), "quote": f.get("quote")}
    return verify(raw, chunks)
