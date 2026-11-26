"""Select the 20 evaluation deals -> eval/deals.csv (public identifiers only).

Candidates: every 8-K in the local mirror of public SEC filings filed 2024-01-01 to 2026-12-31 that carries a merger
agreement (EX-2.x titled Agreement and Plan of Merger or similar). Excluded: blank-check companies (SIC 6770), the
three development deals of Milestone 2 (EA, Cidara, Kenvue), and duplicate filings of the same target.
Strata (a keyword heuristic for sampling only, not a label): structure (tender offer if the agreement has a
"Minimum Condition" and commences an offer) x consideration (stock if "Exchange Ratio", cash if "in cash, without
interest"; both = mixed). Quotas below; random within a stratum with a fixed seed; at least 6 deals EDGAR shows closed.

    python eval/select_deals.py
"""
from __future__ import annotations

import csv
import gzip
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua import edgar  # noqa: E402
from mua.chunking import html_to_text  # noqa: E402

QUOTA = {("one_step_merger", "cash"): 6, ("one_step_merger", "stock"): 5, ("one_step_merger", "mixed"): 3,
         ("tender_offer", "cash"): 6}
DEV = {"0000712515", "0001610618", "0001944048"}
SEED = 15071


def heuristics(text: str) -> tuple[str, str]:
    tender = "Minimum Condition" in text and bool(re.search(r"commence[^.]{0,250}(tender|exchange) offer|the Offer\b", text))
    # stock: a share ratio in the consideration ("0.5237 of a share of Parent Common Stock", "1.8663 shares of ...")
    stock = bool(re.search(r"\b\d{0,2}\.\d{2,6}\s*(?:\(the [“\"][^”\"]{0,30}[”\"]\)\s*)?(?:of\s+(?:a|one)\s+(?:fully paid\s+)?(?:validly issued\s+)?share|"
                           r"(?:fully paid and nonassessable |validly issued )?(?:shares|ordinary shares))\s+of\b", text))
    cash = bool(re.search(r"in cash, without interest|Per Share Cash|Cash Consideration", text))
    cons = "mixed" if (stock and cash) else ("stock" if stock else "cash")
    return ("tender_offer" if tender else "one_step_merger"), cons


def candidates() -> list[dict]:
    out, seen = [], set()
    for p in sorted(edgar.MIRROR.glob("*/*.json.gz")):
        d = json.load(gzip.open(p, "rt"))
        if d.get("form") not in ("8-K", "8-K/A") or not ("2024-01-01" <= d.get("filing_date", "") <= "2026-12-31"):
            continue
        ag = next((x for x in d.get("docs", []) if edgar._is_agreement(x)), None)
        if not ag or d["cik"] in DEV or d["cik"] in seen:
            continue
        seen.add(d["cik"])
        text = html_to_text(ag["text"])
        st, cons = heuristics(text)
        out.append({"cik": d["cik"], "accession": d["accession"], "filing_date": d["filing_date"], "filename": ag["filename"],
                    "structure_hint": st, "consideration_hint": cons})
    return out


def main() -> None:
    cands = candidates()
    print(f"{len(cands)} candidate targets in the mirror")
    rng = random.Random(SEED)
    rng.shuffle(cands)
    picked, counts = [], {k: 0 for k in QUOTA}
    for c in cands:
        k = (c["structure_hint"], c["consideration_hint"])
        if counts.get(k, 99) >= QUOTA.get(k, 0):
            continue
        sub = edgar.submissions(c["cik"])
        if str(sub.get("sic")) == "6770":
            continue
        rows = edgar.filings_table(sub)
        cl = edgar.closing_info(rows, c["filing_date"], c["cik"])
        c.update(company=sub.get("name", ""), tickers=";".join(sub.get("tickers") or []), sic=sub.get("sic", ""),
                 status="closed" if cl else "not closed on EDGAR", closing_date=cl["date"] if cl else "",
                 closing_evidence=cl["evidence"] if cl else "")
        picked.append(c)
        counts[k] += 1
        if len(picked) == sum(QUOTA.values()):
            break
    picked.sort(key=lambda c: (c["filing_date"], c["cik"]))
    rows = []
    for i, c in enumerate(picked, 1):
        rows.append({"deal_id": f"E{i:02d}", "company": c["company"], "cik": c["cik"], "tickers_now": c["tickers"], "sic": c["sic"],
                     "announce_date": c["filing_date"], "agreement_accession": c["accession"], "agreement_document": c["filename"],
                     "agreement_url": edgar.doc_url(c["cik"], c["accession"], c["filename"]),
                     "filing_index_url": edgar.filing_url(c["cik"], c["accession"]),
                     "stratum_hint": f"{c['structure_hint']} / {c['consideration_hint']} (keyword heuristic, not a label)",
                     "status": c["status"], "closing_date": c["closing_date"], "closing_evidence": c["closing_evidence"]})
    path = ROOT / "eval" / "deals.csv"
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    closed = sum(r["status"] == "closed" for r in rows)
    print(f"wrote {path} with {len(rows)} deals ({closed} closed); strata {counts}")


if __name__ == "__main__":
    main()
