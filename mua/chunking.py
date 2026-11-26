"""Merger agreement and press release -> chunks that keep section numbers and headings.

A chunk is one numbered section of the agreement (Section 8.3 Termination Fees), split into parts of
at most MAX_CHARS at paragraph breaks when it is long; definition sections are split at the defined
terms so that "Company Termination Fee" means ... is its own retrievable passage. The table of
contents is detected (a dense run of headings) and kept out of the chunks; headings must appear in
increasing order, which drops cross-references that happen to start a line.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

MAX_CHARS = 3500
PR_MAX_CHARS = 2500

_BLOCK = ["p", "div", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "center", "blockquote", "pre", "dt", "dd", "title"]


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\xa0", " ").replace("​", "").replace(" ", " ").replace(" ", " ").replace(" ", " ")
    lines = [re.sub(r"[ \t\f\v]+", " ", ln).strip() for ln in text.split("\n")]
    out, blank = [], 0
    for ln in lines:
        if ln:
            out.append(ln); blank = 0
        else:
            blank += 1
            if blank == 1:
                out.append("")
    return "\n".join(out).strip()


def html_to_text(html: str) -> str:
    """EDGAR HTML (or plain text) -> text with one line per block element."""
    if "<" not in html[:5000] or not re.search(r"</?(p|div|font|span|table|br|html|body)\b", html[:20000], re.I):
        return normalize_text(re.sub(r"<[^>]{0,200}>", " ", html))
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(["ix:header"]):
        t.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for tag in soup.find_all(_BLOCK):
        tag.insert_before("\n")
        tag.insert_after("\n")
    for td in soup.find_all(["td", "th"]):
        td.insert_after(" ")
    return normalize_text(soup.get_text())


@dataclass
class Chunk:
    id: str                 # "8.3", "8.3-p2", "PRE", "EXA", "PR-1"
    doc: str                # "agreement" | "press_release"
    section: str            # "8.3" (as numbered in the document), "Preamble", "Exhibit A", "Press release"
    heading: str
    article: str
    article_title: str
    text: str
    part: int = 1
    parts: int = 1

    @property
    def short_label(self) -> str:
        """Section number and title, without the part or the list of defined terms."""
        if self.doc == "press_release":
            return "Press release"
        title = self.heading.split(": “")[0].strip() if not self.heading.startswith("“") else ""
        if re.match(r"^\d", self.section):
            return f"Section {self.section} {title}".strip()
        return f"{self.section} {title}".strip() if title and title != self.section else self.section

    @property
    def label(self) -> str:
        if self.doc == "press_release":
            return f"Press release ({self.part}/{self.parts})"
        terms = re.findall(r"“([^”]+)”", self.heading)
        base = self.short_label
        if len(terms) > 1:
            base += f" (definitions “{terms[0]}” to “{terms[-1]}”)"
        elif terms:
            base += f" (definition of “{terms[0]}”)"
        return base + (f" (part {self.part}/{self.parts})" if self.parts > 1 else "")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["label"] = self.label
        return d


def canon(num: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", num))


_SEC = re.compile(r"^(?:Section|SECTION|Sec\.|SEC\.|§)\s*(\d{1,2}(?:\.\d{1,3}){1,2})\.?(?=\s|$)\s*(.*)$")
_NUM = re.compile(r"^(\d{1,2}\.\d{1,3}(?:\.\d{1,3})?)\.?\s*([A-Z][A-Za-z][^\n]*)$")
_ART = re.compile(r"^(?:ARTICLE|Article)\s+([IVXLC]+|\d{1,2})\b\.?\s*(.*)$")
_ART2 = re.compile(r"^(?:SECTION|Section)\s+(\d{1,2})\.?\s+([A-Z][A-Z0-9 ,;:&'’\-()]{3,})$")
_NUMLINE = re.compile(r"^(?:Section|SECTION|§)?\s*(\d{1,2}\.\d{1,3}(?:\.\d{1,3})?)\.?$")
_SIG = re.compile(r"\n\s*(IN WITNESS WHEREOF|\[[^\]\n]{0,80}signature pages?\s+follows?[^\]\n]{0,40}\])", re.I)
_TAIL = re.compile(r"^(?:EXHIBIT|Exhibit|ANNEX|Annex|SCHEDULE)\s+([A-Z0-9][\w.\-]*)\s*$")
_DEF = re.compile(r"^[“\"]([^”\"]{2,90})[”\"]\s+(?:means|shall mean|has the meaning|shall have the meaning|have the meaning|is defined)", re.M)
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _roman(s: str) -> int:
    if s.isdigit():
        return int(s)
    tot, prev = 0, 0
    for ch in reversed(s.upper()):
        v = _ROMAN.get(ch, 0)
        tot = tot - v if v < prev else tot + v
        prev = max(prev, v)
    return tot


def _title(rest: str) -> tuple[str, bool]:
    """Heading text from the rest of a heading line (plus its continuation); True if it looks like a title."""
    rest = re.sub(r"\s+", " ", rest).strip()
    if not rest:
        return "", False
    m = re.match(r"^(.{2,160}?)(?:\.\s|\.$|:\s|$)", rest)
    head = (m.group(1) if m else rest[:140]).strip().rstrip(".")
    ok = bool(re.match(r"^[A-Z“\"]", head)) and not re.match(r"^(of|and|or|to|in|shall|hereof|hereto|through)\b", head) \
        and not re.match(r"^\d", head) and len(head) >= 3
    return head, ok


def _headings(lines: list[str], offs: list[int]) -> list[dict]:
    """Candidate article, section and exhibit headings (filtered later by position, gap and order)."""
    heads = []
    n = len(lines)
    for i, ln in enumerate(lines):
        m = _ART.match(ln) or _ART2.match(ln)
        if m and (m.group(2) == "" or m.group(2)[:1].isupper()):
            title = m.group(2).strip()
            if not title:
                for j in range(i + 1, min(i + 4, n)):
                    if lines[j]:
                        if len(lines[j]) < 100 and lines[j].upper() == lines[j]:
                            title = lines[j]
                        break
            heads.append({"kind": "article", "num": m.group(1), "title": re.sub(r"\s+", " ", title).rstrip("."), "pos": offs[i], "line": i})
            continue
        m = _NUMLINE.match(ln)
        if m:                                                      # "1.1" alone, title on the next line
            j = next((k for k in range(i + 1, min(i + 3, n)) if lines[k]), None)
            if j is not None and len(lines[j]) < 160:
                nxt = next((k for k in range(j + 1, min(j + 3, n)) if lines[k]), None)
                rest = lines[j] + (f" {lines[nxt]}" if "." not in lines[j] and nxt is not None else "")
                head, ok = _title(rest)
                if ok:
                    heads.append({"kind": "section", "num": m.group(1), "title": head, "pos": offs[i], "line": i})
            continue
        m = _SEC.match(ln) or _NUM.match(ln)
        if m:
            rest = m.group(2).strip()
            if "." not in rest and i + 1 < n and lines[i + 1]:          # a title wrapped onto the next line(s)
                rest = f"{rest} {lines[i + 1]}"
                if "." not in lines[i + 1] and i + 2 < n and lines[i + 2]:
                    rest = f"{rest} {lines[i + 2]}"
            head, ok = _title(rest)
            if ok:
                heads.append({"kind": "section", "num": m.group(1), "title": head, "pos": offs[i], "line": i})
            continue
        m = _TAIL.match(ln)
        if m:
            heads.append({"kind": "tail", "num": m.group(1), "title": f"{ln.split()[0].title()} {m.group(1)}", "pos": offs[i], "line": i})
    return heads


def _body_start(heads: list[dict], text: str, sig: int) -> int:
    """Where the operative text begins: the occurrence of the first section number (1.1 / 1.01) with the
    most text after it (the table of contents repeats every heading a few lines apart), moved back to
    its article heading. Only headings before the signature block count (exhibits restart numbering)."""
    secs = [h for h in heads if h["kind"] == "section" and h["pos"] < sig]
    if not secs:
        return 0
    first = min(canon(h["num"]) for h in secs)
    cands = [k for k, h in enumerate(secs) if canon(h["num"]) == first]

    def gap(k):
        return (secs[k + 1]["pos"] if k + 1 < len(secs) else sig) - secs[k]["pos"]
    pos = secs[max(cands, key=gap)]["pos"]
    arts = [h for h in heads if h["kind"] == "article" and pos - 3000 <= h["pos"] <= pos]
    return arts[-1]["pos"] if arts else pos


def _lis(keys: list[tuple]) -> list[int]:
    """Indices of the longest strictly increasing subsequence (headings in document order)."""
    n = len(keys)
    if n == 0:
        return []
    best, prev = [1] * n, [-1] * n
    for i in range(n):
        for j in range(i):
            if keys[j] < keys[i] and best[j] + 1 > best[i]:
                best[i], prev[i] = best[j] + 1, j
    i = max(range(n), key=lambda k: (best[k], -k))
    out = []
    while i != -1:
        out.append(i); i = prev[i]
    return out[::-1]


def _split_parts(text: str, limit: int) -> list[str]:
    if len(text) <= limit:
        return [text]
    paras, parts, cur = re.split(r"\n", text), [], ""
    for p in paras:
        while len(p) > limit:                                       # a single huge paragraph: cut at sentences
            cut = p.rfind(". ", 0, limit)
            cut = cut + 1 if cut > limit // 3 else limit
            if cur:
                parts.append(cur); cur = ""
            parts.append(p[:cut]); p = p[cut:].lstrip()
        if len(cur) + len(p) + 1 > limit and cur:
            parts.append(cur); cur = p
        else:
            cur = f"{cur}\n{p}" if cur else p
    if cur:
        parts.append(cur)
    return parts


def _split_definitions(text: str, limit: int) -> list[tuple[str, str]]:
    """Split at defined terms; each part is labelled with the terms it defines."""
    starts = [m.start() for m in _DEF.finditer(text)]
    if len(starts) < 5:
        return [("", t) for t in _split_parts(text, limit)]
    pieces = [text[:starts[0]]] + [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]
    out, cur, terms = [], "", []
    for piece in pieces:
        m = _DEF.match(piece)
        if len(cur) + len(piece) > limit and cur:
            out.append((", ".join(terms), cur)); cur, terms = "", []
        if len(piece) > limit:
            for sub in _split_parts(piece, limit):
                out.append((m.group(1) if m else "", sub))
            continue
        cur += piece
        if m:
            terms.append(f"“{m.group(1)}”")
    if cur:
        out.append((", ".join(terms), cur))
    return out


def _chunk_agreement(text: str) -> list[Chunk]:
    lines = text.split("\n")
    offs, p = [], 0
    for ln in lines:
        offs.append(p); p += len(ln) + 1
    heads = _headings(lines, offs)
    sigs = [m.start() for m in _SIG.finditer(text)]
    first_sig = next((x for x in sigs if x > 0.2 * len(text)), len(text))
    body = _body_start(heads, text, first_sig)
    sig = next((x for x in sigs if x > body), len(text))
    inside = [h for h in heads if body <= h["pos"] < sig and h["kind"] in ("article", "section")]
    # drop index-table cross-references: a real heading is followed by some text before the next candidate
    gaps = [(inside[k + 1]["pos"] if k + 1 < len(inside) else sig) - h["pos"] for k, h in enumerate(inside)]
    inside = [h for h, g in zip(inside, gaps) if h["kind"] == "article" or g >= 60]
    secs = [h for h in inside if h["kind"] == "section"]
    arts = [h for h in inside if h["kind"] == "article"]
    secs = [secs[k] for k in _lis([canon(h["num"]) for h in secs])]      # the longest run of increasing numbers
    arts = [arts[k] for k in _lis([(_roman(h["num"]),) for h in arts])]
    kept = []
    for h in secs:
        a = next((x for x in reversed(arts) if x["pos"] <= h["pos"]), None)
        kept.append({**h, "art": a["num"] if a else "", "art_title": a["title"] if a else ""})
    tails = [h for h in heads if h["kind"] == "tail" and h["pos"] >= sig]
    chunks: list[Chunk] = []
    # preamble and recitals: from the agreement's opening words (after the table of contents) to Article I
    front = text[:body]
    w = front.find("WHEREAS")
    if w < 0:
        w = max(0, len(front) - 3000)
    opening = [mm.start() for mm in re.finditer(r"(?i)\bthis\s+agreement and plan of merger|\bthis\s+agreement\b|^agreement and plan of merger", front[:w + 1], re.M)]
    pre_from = opening[-1] if opening and w - opening[-1] < 4000 else max(0, w - 1500)
    pre = front[pre_from:].strip()
    if pre:
        for k, part in enumerate(_split_parts(pre, MAX_CHARS), 1):
            chunks.append(Chunk("PRE" if k == 1 else f"PRE-p{k}", "agreement", "Preamble", "Parties and recitals", "", "", part, k))
    used: set[str] = set()
    for i, h in enumerate(kept):
        end = kept[i + 1]["pos"] if i + 1 < len(kept) else sig
        body_text = text[h["pos"]:end].strip()
        cid = h["num"]
        while cid in used:
            cid += "x"
        used.add(cid)
        n_defs = len(_DEF.findall(body_text))
        pieces = _split_definitions(body_text, MAX_CHARS) if n_defs >= 5 else [("", t) for t in _split_parts(body_text, MAX_CHARS)]
        for k, (terms, part) in enumerate(pieces, 1):
            hd = re.sub(r"\s+", " ", h["title"] + (f": {terms}" if terms else ""))
            chunks.append(Chunk(cid if k == 1 else f"{cid}-p{k}", "agreement", h["num"], hd[:300], h["art"], h["art_title"], part, k))
    tail_heads = tails or ([{"pos": sig, "title": "Signatures and exhibits", "num": "SIG"}] if sig < len(text) else [])
    if tail_heads and tail_heads[0]["pos"] > sig + 200:
        tail_heads = [{"pos": sig, "title": "Signatures", "num": "SIG"}] + tail_heads
    for i, h in enumerate(tail_heads):
        end = tail_heads[i + 1]["pos"] if i + 1 < len(tail_heads) else len(text)
        cid = "SIG" if h["num"] == "SIG" else "EX" + re.sub(r"\W", "", h["num"]).upper()
        while cid in used:
            cid += "x"
        used.add(cid)
        t = text[h["pos"]:end].strip()
        n_defs = len(_DEF.findall(t))
        pieces = _split_definitions(t, MAX_CHARS) if n_defs >= 5 else [("", x) for x in _split_parts(t, MAX_CHARS)]
        for k, (terms, part) in enumerate(pieces, 1):
            chunks.append(Chunk(cid if k == 1 else f"{cid}-p{k}", "agreement", h["title"], re.sub(r"\s+", " ", terms)[:300], "", "", part, k))
    fam: dict[str, int] = {}
    for c in chunks:
        fam[c.id.split("-p")[0]] = fam.get(c.id.split("-p")[0], 0) + 1
    for c in chunks:
        c.parts = fam[c.id.split("-p")[0]]
    return chunks


def _n_sections(chunks: list[Chunk]) -> int:
    return sum(1 for c in chunks if c.part == 1 and re.match(r"^\d", c.section))


def _reflow(text: str) -> str:
    """Text with almost no line breaks (image-based filings with a hidden text layer): break before
    headings so that they start a line."""
    t = re.sub(r"\s+(?=(?:ARTICLE|Article)\s+(?:[IVXLC]+|\d{1,2})\b)", "\n", text)
    t = re.sub(r"(?<=[.;:”\"])\s+(?=(?:Section|SECTION)\s+\d{1,2}\.\d{1,3}\.?\s+[A-Z])", "\n", t)
    t = re.sub(r"(?<=[.;:”\"])\s+(?=\d{1,2}\.\d{1,3}\.?\s+[A-Z][a-z]+(?:\s+[A-Z&][a-z]*)*\.)", "\n", t)
    return re.sub(r"\s+(?=IN WITNESS WHEREOF)", "\n", t)


def chunk_agreement(text: str) -> list[Chunk]:
    """Sections when the numbering can be read; otherwise fixed-size passages (ids T1, T2, ...)."""
    chunks = _chunk_agreement(text)
    n = _n_sections(chunks)
    if n >= 10 or (n >= 3 and len(text) < 60_000):         # short documents legitimately have few sections
        return chunks
    if text.count("\n") < len(text) / 400:
        again = _chunk_agreement(_reflow(text))
        if _n_sections(again) >= 10:
            return again
    parts = _split_parts(text, MAX_CHARS)
    return [Chunk(f"T{k}", "agreement", f"Passage {k}", "section numbering not detected", "", "", x, 1, 1)
            for k, x in enumerate(parts, 1)]


def chunk_press_release(text: str) -> list[Chunk]:
    parts = _split_parts(text.strip(), PR_MAX_CHARS)
    return [Chunk(f"PR-{k}", "press_release", "Press release", "", "", "", p, k, len(parts)) for k, p in enumerate(parts, 1)]


def resolve(cited: str | None, chunks: list[Chunk], markers: dict[str, str] | None = None) -> list[Chunk]:
    """Chunks a citation points to: a chunk id, an [S#] marker, a section number (all its parts),
    or the press release."""
    if not cited:
        return []
    s = str(cited).strip().strip("[]").strip()
    by_id = {c.id: c for c in chunks}
    if markers and s.upper() in markers:
        s = markers[s.upper()]
    if s in by_id:
        fam = s.split("-p")[0]
        return [c for c in chunks if c.id.split("-p")[0] == fam] if "-p" not in s else [by_id[s]]
    low = s.lower()
    if "press" in low or low.startswith("pr"):
        if re.match(r"^pr-\d+$", low) and s.upper() in by_id:
            return [by_id[s.upper()]]
        return [c for c in chunks if c.doc == "press_release"]
    m = re.search(r"(\d{1,2}(?:\.\d{1,3}){1,2})", s)
    if m:
        cn = canon(m.group(1))
        hit = [c for c in chunks if c.doc == "agreement" and re.match(r"^\d", c.section) and canon(c.section) == cn]
        if hit:
            return hit
    if low.startswith(("preamble", "recital")):
        return [c for c in chunks if c.section == "Preamble"]
    m = re.match(r"(?i)^(exhibit|annex|schedule)\s+(\S+)", s)
    if m:
        return [c for c in chunks if c.section.lower() == f"{m.group(1)} {m.group(2)}".lower()]
    m = re.match(r"(?i)^article\s+([ivxlc]+|\d+)$", s)
    if m:
        return [c for c in chunks if c.article.upper() == m.group(1).upper()]
    return []


_DEF_FLAT = re.compile(r'"([^"]{2,90})"\s+(?:means|shall mean|has the meaning|shall have the meaning|have the meaning)')


def defined_term_at(flat_text: str, pos: int) -> str | None:
    """The defined term whose definition contains position `pos` of a whitespace-normalized text."""
    last = None
    for m in _DEF_FLAT.finditer(flat_text):
        if m.start() > pos:
            break
        last = m.group(1)
    return last
