"""Labeling packets for blind hand labels -> eval/packets/<deal_id>.html, eval/labels_template.csv.

Each packet shows, for every label field, the sections found by PLAIN KEYWORD SEARCH (fixed regular expressions,
independent of the agent's retrieval and of any LLM), with their section numbers, the keywords highlighted, and links
to the filing on EDGAR. No agent output appears in a packet.

    python eval/make_packets.py
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua.pipeline import load_deal  # noqa: E402
from mua.schema import LABEL_FIELDS  # noqa: E402

PATTERNS = {
    "offer_price": r"\$\s?\d{1,4}(?:\.\d{1,4})?\s+(?:per share|in cash)|Merger Consideration|Offer Price|Per Share (?:Cash )?(?:Price|Consideration)",
    "consideration_type": r"Exchange Ratio|in cash, without interest|shares? of (?:Parent|Acquiror|Buyer|[A-Z][a-z]+) (?:Common Stock|Class A)|Merger Consideration",
    "structure": r"tender offer|exchange offer|Minimum Condition|Section 251\(h\)|Stockholders?['’]? Meeting|Stockholder Approval",
    "target_fee_usd_m": r"Company Termination Fee|Termination Fee|termination fee",
    "reverse_fee_usd_m": r"Parent Termination Fee|Reverse Termination Fee|reverse termination fee|Parent Fee",
    "outside_date": r"End Date|Outside Date|Termination Date|on or before [A-Z][a-z]+ \d{1,2}, \d{4}",
    "hsr_required": r"HSR Act|Hart-Scott-Rodino|waiting period",
    "other_approvals": r"CFIUS|European Commission|foreign (?:antitrust|investment)|Competition Act|Federal Reserve|\bFCC\b|\bFERC\b|"
                       r"insurance (?:regulator|commissioner|department)|Regulatory Approvals?|Requisite Regulatory|Investment Canada|"
                       r"public (?:utility|service) commission|Surface Transportation Board|\bOCC\b|\bFDIC\b",
    "financing_condition": r"financing condition|Debt Commitment Letter|Equity Commitment Letter|not (?:subject to|conditioned (?:up)?on)[^.]{0,60}financing|Financing",
    "go_shop_days": r"[Gg]o[- ][Ss]hop|No[- ]Shop Period Start Date|[Ww]indow[- ][Ss]hop|Excluded Party",
    "shareholder_vote": r"Company Stockholder Approval|Requisite Company Vote|Stockholder Approval|[Ss]tockholders?['’]? [Mm]eeting|Section 251\(h\)|written consent",
}
NICE = {"offer_price": "Offer price per share (USD)", "consideration_type": "Consideration type (cash / stock / mixed)",
        "structure": "Structure (one-step merger / tender offer)", "target_fee_usd_m": "Target termination fee (USD m)",
        "reverse_fee_usd_m": "Reverse termination fee (USD m)", "outside_date": "Outside date (before extensions)",
        "hsr_required": "HSR clearance required", "other_approvals": "Other approvals required (foreign antitrust, CFIUS, sector regulators)",
        "financing_condition": "Financing condition", "go_shop_days": "Go-shop period (days)", "shareholder_vote": "Target shareholder vote required"}
CSS = """body{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#1d1d1f}
h1{font-size:22px;margin-bottom:4px}h2{font-size:18px;margin-top:34px;border-top:1px solid #ddd;padding-top:16px}
.meta{color:#555}.p{border:1px solid #e3e3e3;border-radius:6px;padding:10px 14px;margin:10px 0;background:#fafafa}
.p b{display:block;margin-bottom:6px}.ctx{white-space:pre-wrap;font-size:13.5px;margin:6px 0}mark{background:#fff2a8}
nav a{margin-right:12px}.note{background:#eef5ff;padding:8px 12px;border-radius:6px}"""


def contexts(text: str, rx: re.Pattern, width: int = 450, max_hits: int = 3) -> list[str]:
    spans, out = [], []
    for m in rx.finditer(text):
        a, b = max(0, m.start() - width), min(len(text), m.end() + width)
        if spans and a <= spans[-1][1]:
            spans[-1] = (spans[-1][0], b)
        else:
            spans.append((a, b))
        if len(spans) >= max_hits:
            break
    for a, b in spans:
        seg = html.escape(text[a:b])
        seg = re.sub(rx.pattern.replace("'", "&#x27;"), lambda m: f"<mark>{m.group(0)}</mark>", seg, flags=rx.flags)
        out.append(("…" if a > 0 else "") + seg + ("…" if b < len(text) else ""))
    return out


def packet(row: dict) -> str:
    deal, a = load_deal(cik=row["cik"], announce_date=row["announce_date"])
    links = [f'<a href="{html.escape(a.agreement["index_url"])}">filing index</a>',
             f'<a href="{html.escape(a.agreement["url"])}">merger agreement ({html.escape(a.agreement["filename"])})</a>']
    if a.press_release:
        links.append(f'<a href="{html.escape(a.press_release["url"])}">press release ({html.escape(a.press_release["filename"])})</a>')
    L = [f"<!doctype html><html><head><meta charset='utf-8'><title>{row['deal_id']} labeling packet</title><style>{CSS}</style></head><body>",
         f"<h1>{row['deal_id']}: {html.escape(deal.company)}</h1>",
         f"<p class='meta'>CIK {int(deal.cik)} · agreement filed {deal.announce_date} · EDGAR: {' · '.join(links)}</p>",
         "<p class='note'>Plain keyword search over the agreement and the press release (fixed regular expressions, no AI). "
         "Label from the documents; open the full filing when a passage is not enough. Record the answer in "
         "<code>eval/labels_template.csv</code> (vocabulary in <code>eval/README.md</code>).</p>",
         "<nav>" + "".join(f"<a href='#{f}'>{NICE[f].split(' (')[0]}</a>" for f in LABEL_FIELDS) + "</nav>"]
    pr = [c for c in deal.chunks if c.doc == "press_release"]
    if pr:
        L.append(f"<h2>Press release, opening</h2><div class='p'><div class='ctx'>{html.escape(pr[0].text[:2200])}</div></div>")
    for f in LABEL_FIELDS:
        rx = re.compile(PATTERNS[f])
        scored = []
        for c in deal.chunks:
            n = len(rx.findall(c.text)) + 3 * len(rx.findall(c.label))
            if n:
                scored.append((n, c))
        scored.sort(key=lambda x: -x[0])
        L.append(f"<h2 id='{f}'>{NICE[f]}</h2>")
        if not scored:
            L.append("<p>No passage matches the keywords: check the full agreement.</p>")
        for n, c in scored[:4]:
            ctx = "".join(f"<div class='ctx'>{x}</div>" for x in contexts(c.text, rx))
            L.append(f"<div class='p'><b>{html.escape(c.label)}</b>{ctx}</div>")
    L.append("</body></html>")
    return "\n".join(L)


def main() -> None:
    rows = list(csv.DictReader(open(ROOT / "eval" / "deals.csv")))
    out = ROOT / "eval" / "packets"
    out.mkdir(exist_ok=True)
    for r in rows:
        (out / f"{r['deal_id']}.html").write_text(packet(r))
        print("packet", r["deal_id"], r["company"])
    with open(ROOT / "eval" / "labels_template.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["deal_id", "company"] + LABEL_FIELDS + ["notes"])
        for r in rows:
            w.writerow([r["deal_id"], r["company"]] + [""] * len(LABEL_FIELDS) + [""])
    print("wrote eval/labels_template.csv")


if __name__ == "__main__":
    main()
