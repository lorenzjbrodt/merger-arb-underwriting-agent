"""The workflow, orchestrated in Python: the LLM only reads (extract_terms) and writes (write_memo).

  find_filings -> chunk -> extract_terms (v0..v3) -> verifier -> prices -> timing tool -> return calculator -> write_memo
Every step's inputs and outputs go into one run record (JSON), which the CLI prints, the app shows, and
`--record` saves under replays/ so the app can replay it without a key or network.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date, datetime, timedelta

from . import PIPELINE_VERSION
from . import config as C
from . import edgar, llm, market, memo, returns, timing
from .chunking import chunk_agreement, chunk_press_release, html_to_text
from .extract import Deal, extract
from .retrieval import EMBED_ERROR, Retriever

_TICK = re.compile(r"\((?:NYSE|NASDAQ|Nasdaq|NYSE American|NYSE Arca|Nasdaq GS|NASDAQ GS|Nasdaq Global Select Market)\s*:\s*([A-Z][A-Z.\-]{0,6})\)")


def load_deal(cik: str | None = None, ticker: str | None = None, announce_date: str | None = None) -> tuple[Deal, edgar.Announcement]:
    if not cik:
        cik = edgar.ticker_to_cik(ticker)
    a = edgar.find_announcement(cik, announce_date)
    pr_text = html_to_text(a.press_release["html"]) if a.press_release else ""
    chunks = (chunk_press_release(pr_text) if pr_text else []) + chunk_agreement(html_to_text(a.agreement["html"]))
    meta = a.public()
    meta["pr_tickers"] = _TICK.findall(pr_text)
    return Deal(a.cik, a.company, a.announce_date, chunks, meta, pr_text), a


_GENERIC = {"the", "inc", "inc.", "corp", "corp.", "corporation", "company", "co", "holdings", "group", "plc", "ltd", "n.v.", "s.a."}


def _tickers(a: edgar.Announcement, deal: Deal, ticker: str | None, pr_text: str) -> tuple[str | None, str | None]:
    """(target ticker, acquirer ticker): the input, else EDGAR; a press-release ticker counts as the target's only
    when the target's name stands right before it (a buyer's press release lists the buyer's ticker first)."""
    target = ticker or (a.tickers[0] if a.tickers else None)
    word = next((w for w in re.split(r"[\s,]+", deal.company) if w.lower().strip(".") not in _GENERIC and len(w) > 2), deal.company)
    own, other = [], []
    for m in _TICK.finditer(pr_text):
        (own if word.lower() in pr_text[max(0, m.start() - 90):m.start()].lower() else other).append(m.group(1))
    if not target and own:
        target = own[0]
    acq = next((t for t in other if t != target), None)
    return target, acq


def _elapsed(announce: str, as_of: str) -> int:
    return max((datetime.strptime(as_of[:10], "%Y-%m-%d").date() - datetime.strptime(announce[:10], "%Y-%m-%d").date()).days, 0)


def run(cik: str | None = None, ticker: str | None = None, announce_date: str | None = None, versions: tuple = ("v3",),
        memo_version: str | None = None, price: float | None = None, as_of: str | None = None, assume_spread: float | None = None,
        write_memo: bool = True, record: bool = False, slug: str | None = None, log=print) -> dict:
    t0 = time.monotonic()
    deal, a = load_deal(cik, ticker, announce_date)
    log(f"filings: {a.company} | agreement {a.agreement['filename']} ({a.agreement['source']}) | press release "
        f"{a.press_release['filename'] if a.press_release else 'none'} | {len(deal.chunks)} passages")
    R = Retriever(deal.chunks)
    ext = {}
    for v in versions:
        ext[v] = extract(v, deal, retriever=R)
        s, u = ext[v]["verify"]["summary"], ext[v]["usage"]
        log(f"{v}: pass {s['pass']}, fail {s['fail']}, not stated {s['not_stated']} | {u['llm_calls']} calls, "
            f"{u['input_tokens']:,} in / {u['output_tokens']:,} out tokens, ${u['cost_usd']:.4f}, {u['llm_seconds']:.0f}s")
    mv = memo_version or versions[-1]
    rec = ext[mv]
    ver = rec["verify"]["fields"]
    terms = {n: {"value": r["value"] if r["status"] == "pass" else None, "status": r["status"], "section_id": r["section_id"],
                 "section_label": r["section_label"], "quote": r["quote"]} for n, r in ver.items()}
    target_t, acq_t = _tickers(a, deal, ticker, deal.pr_text)
    as_of = as_of or date.today().isoformat()
    historical = as_of < date.today().isoformat()
    mk: dict = {"target_ticker": target_t, "acquirer_ticker": acq_t}
    # acquirer price for stock and mixed deals
    acq_px = None
    if acq_t and (terms["exchange_ratio"]["value"] or terms["consideration_type"]["value"] in ("stock", "mixed")):
        q = market.close_on_or_after(acq_t, as_of) if historical else market.last_price(acq_t)
        if q:
            acq_px = q["price"]
            mk.update(acquirer_price=q["price"], acquirer_price_date=q["date"], acquirer_price_source=q["source"])
    ov = returns.offer_value(terms, acq_px)
    mk["offer_basis"] = ov["basis"]
    # target price: manual, then the quote source, then an explicitly labelled illustrative price
    px, src = None, None
    if price:
        px, src = float(price), "entered manually"
    elif target_t:
        q = market.close_on_or_after(target_t, as_of) if historical else market.last_price(target_t)
        if q:
            px, src = q["price"], f"{q['source']} on {q['date']}"
    if px is not None and ov["value"] and abs(ov["value"] / px - 1) > 0.5:      # a quote for the wrong security
        mk["price_rejected"] = f"{px:.2f} from {src}: implies a spread of {ov['value'] / px - 1:.0%}"
        px, src = None, None
    if px is None and assume_spread is not None and ov["value"]:
        px = ov["value"] / (1 + assume_spread)
        src = (f"ILLUSTRATIVE: no quote for this delisted target; price set so the spread is {assume_spread * 100:.2f}% "
               "(P1's median day-1 spread of completed all-cash deals)")
    mk.update(price=px, price_source=src or "not available: enter the current price")
    unaff = terms["unaffected_price"]["value"]
    mk["unaffected_source"] = "press release" if unaff else None
    if not unaff and target_t:
        q = market.close_before(target_t, deal.announce_date)
        if q:
            unaff, mk["unaffected_source"] = q["price"], f"{q['source']} before the announcement"
    sh = market.shares_outstanding(deal.cik, deal.announce_date)
    if sh and ov["value"]:
        mk.update(shares_outstanding=sh["shares"], shares_source=sh["source"], deal_value_usd=sh["shares"] * ov["value"])
    # timing
    g = timing.parse_expected_closing(terms["expected_closing"]["value"], deal.announce_date, a.fiscal_year_end)
    fred = market.fred_features(deal.announce_date)
    feats = timing.features_from_terms({k: v["value"] for k, v in terms.items()}, a.sic, (mk.get("deal_value_usd") or 0) / 1e6 or None, g, fred)
    tm = timing.load().predict(feats, deal.announce_date)
    remaining = max(tm["days"] - _elapsed(deal.announce_date, as_of), 10.0)
    tm["remaining_days"] = round(remaining, 1)
    rt = returns.compute(ov["value"], px, unaff, remaining)
    rt["sensitivity"] = returns.sensitivity(ov["value"], unaff, remaining)
    log(f"timing: {tm['date']} ({tm['days']:.0f} days; {tm['model']}) | price {px if px is None else round(px, 2)} | "
        f"spread {rt.get('spread')} | P(break) {rt.get('p_break')} | expected annualized return {rt.get('expected_annualized_return')}")
    out = {"schema": 1, "pipeline_version": PIPELINE_VERSION, "created": datetime.now().isoformat(timespec="seconds"), "as_of": as_of,
           "deal": {**deal.meta, "company": deal.company, "cik": deal.cik, "announce_date": deal.announce_date, "ticker": target_t,
                    "fiscal_year_end": a.fiscal_year_end, "sic_description": a.sic_description, "sic": a.sic, "passages": len(deal.chunks)},
           "versions": ext, "extraction": {"version": mv, "model": rec["model"], "verify": rec["verify"]}, "terms": terms,
           "market": mk, "stated_closing": g, "timing": {**tm, "features": feats}, "returns": rt,
           "retrieval": {"method": R.method, "embedding_error": EMBED_ERROR}}
    if write_memo:
        out["memo"] = memo.write(out, deal.chunks)
        log(f"memo: {out['memo']['gate']} | ${out['memo']['cost_usd']:.4f}, {out['memo']['seconds']:.0f}s")
    used = {r["section_id"] for v in ext.values() for r in v["verify"]["fields"].values() if r.get("section_id")}
    used |= {s.get("id") for v in ext.values() for s in v.get("trace", []) if s.get("step") == "read" and s.get("id")}
    for v in ext.values():
        for hits in (v.get("retrieved") or {}).values():
            used |= {h["id"] for h in hits}
    by = deal.by_id
    out["sections"] = {i: {"label": by[i].label, "text": by[i].text} for i in sorted(used) if i in by}
    out["usage"] = {"extraction": {v: e["usage"] for v, e in ext.items()},
                    "memo": {"cost_usd": out.get("memo", {}).get("cost_usd", 0.0), "seconds": out.get("memo", {}).get("seconds", 0.0)},
                    "wall_seconds": round(time.monotonic() - t0, 1), "ledger_total_usd": round(llm.spent(), 4)}
    slug = slug or f"{(target_t or 'CIK' + str(int(deal.cik))).upper()}_{deal.announce_date}"
    out["slug"] = slug
    path = C.RUNS / slug / "run.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, default=str))
    if "memo" in out:
        (C.RUNS / slug / "memo.md").write_text(out["memo"]["markdown"])
    if record:
        save_replay(out)
    return out


# ------------------------------------------------------------------ replays
def save_replay(out: dict) -> None:
    C.REPLAYS.mkdir(exist_ok=True)
    (C.REPLAYS / f"{out['slug']}.json").write_text(json.dumps(out, indent=1, default=str))
    if "memo" in out:
        (C.RESULTS / "memos").mkdir(parents=True, exist_ok=True)
        (C.RESULTS / "memos" / f"{out['slug']}.md").write_text(out["memo"]["markdown"])


def list_replays() -> list[dict]:
    out = []
    for p in sorted(C.REPLAYS.glob("*.json")):
        try:
            r = json.loads(p.read_text())
        except json.JSONDecodeError:
            continue
        out.append({"slug": r.get("slug", p.stem), "company": r["deal"]["company"], "ticker": r["deal"].get("ticker"),
                     "cik": r["deal"]["cik"], "announce_date": r["deal"]["announce_date"], "versions": list(r.get("versions", {})), "path": p})
    return out


def load_replay(query: str) -> dict | None:
    q = query.strip().upper()
    for r in list_replays():
        keys = {r["slug"].upper(), (r["ticker"] or "").upper(), str(int(r["cik"])), r["cik"]}
        if q in keys or q.lstrip("0") in keys:
            return json.loads(r["path"].read_text())
    return None
