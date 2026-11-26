"""write_memo: a one-page investment-committee memo (Markdown + JSON) for the PM.

Code builds FACTS (every number, already formatted) and renders the tables; the LLM writes only the prose
(summary, three risks tied to cited sections, what would break the thesis, dated monitoring triggers) and must
not introduce a number that is not in FACTS. A deterministic check then decides, as in a compliance gate:
ship (all numbers and dates trace to FACTS, cited sections exist), rewrite once with the violations, or human review.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta

from . import config as C
from . import llm
from .chunking import Chunk, resolve
from .schema import FIELD
from .verifier import memo_violations, numbers_in

SYSTEM = """You write the prose of a one-page investment-committee memo for the portfolio manager of a merger arbitrage fund.
You receive FACTS (JSON) computed in code: the deal terms with the agreement sections they come from, the timing
forecast, the market-implied break risk, expected returns, and candidate monitoring dates.

Rules
- Use only FACTS. Every number you write (prices, percentages, amounts, days, dates) must appear in FACTS as given there.
  Do not compute, add, convert or annualize anything yourself.
- Tie each risk to the terms it comes from and cite their section ids exactly as listed in FACTS ("section" fields).
- Monitoring dates must be taken from FACTS.candidate_dates (or null for an event without a known date).
- Break risk: the summary weighs P1's break probability against the break-even, as FACTS.break_risk.verdict states it.
  The raw market-implied probability may appear only as a secondary figure and only with its explanation
  (FACTS.break_risk.raw_market_implied_note). Never compare a spread or a return with a probability.
- Be specific to this deal, short and plain. No boilerplate, no advice beyond what the numbers show.

Return one JSON object and nothing else:
{"summary": "2-3 sentences: the deal, P1's break probability against the break-even (FACTS.break_risk), the main risk",
 "risks": [{"title": "...", "why": "1-2 sentences", "sections": ["..."]}, {"...": "..."}, {"...": "..."}],
 "thesis_breakers": ["...", "..."],
 "monitoring": [{"date": "YYYY-MM-DD or null", "trigger": "..."}]}
Exactly 3 risks, 2-4 thesis breakers, 3-6 monitoring items."""

KEY_TERMS = ["offer_price_per_share", "cash_per_share", "exchange_ratio", "consideration_type", "collar", "cvr", "structure",
             "target_shareholder_vote", "acquirer_shareholder_vote", "hsr_required", "other_antitrust_or_foreign_approvals",
             "cfius_required", "sector_regulators", "financing_condition", "target_termination_fee_usd",
             "reverse_termination_fee_usd", "reverse_fee_trigger", "outside_date", "outside_date_extension", "go_shop_days",
             "expected_closing", "specific_performance"]
NICE = {"offer_price_per_share": "Offer price per share", "cash_per_share": "Cash per share", "exchange_ratio": "Exchange ratio",
        "consideration_type": "Consideration", "collar": "Collar", "cvr": "CVR / deferred payment", "structure": "Structure",
        "target_shareholder_vote": "Target shareholder vote", "acquirer_shareholder_vote": "Acquirer shareholder vote",
        "hsr_required": "HSR clearance", "other_antitrust_or_foreign_approvals": "Other antitrust / foreign approvals",
        "cfius_required": "CFIUS", "sector_regulators": "Sector regulators", "financing_condition": "Financing condition",
        "target_termination_fee_usd": "Target termination fee", "reverse_termination_fee_usd": "Reverse termination fee",
        "reverse_fee_trigger": "Reverse fee trigger", "outside_date": "Outside date", "outside_date_extension": "Outside date extension",
        "go_shop_days": "Go-shop", "expected_closing": "Stated expected closing", "specific_performance": "Specific performance",
        "acquirer": "Acquirer", "agreement_date": "Agreement date", "unaffected_price": "Unaffected price", "go_shop_reduced_fee_usd": "Go-shop fee"}


# ------------------------------------------------------------------ formatting (code decides every digit)
def usd(v: float | None, per_share: bool = False) -> str:
    if v is None:
        return "n/a"
    if per_share:
        return f"${v:,.2f}"
    if abs(v) >= 1e9:
        return f"${v / 1e9:,.2f} billion"
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.1f} million"
    return f"${v:,.0f}"


def pct(v: float | None, d: int = 2) -> str:
    return "n/a" if v is None else f"{v * 100:.{d}f}%"


def fmt_value(name: str, v) -> str:
    if v is None:
        return "not stated"
    t = FIELD[name].type if name in FIELD else "string"
    if name in ("offer_price_per_share", "cash_per_share", "unaffected_price"):
        return usd(float(v), per_share=True)
    if name.endswith("_usd"):
        return usd(float(v))
    if t == "bool":
        return "yes" if v else "no"
    if name == "go_shop_days":
        return f"{float(v):g} days" if not isinstance(v, str) or v[:1].isdigit() and "-" not in v else f"until {v}"
    if name == "exchange_ratio":
        return f"{float(v):g} acquirer shares per share"
    if isinstance(v, list):
        return ", ".join(v) if v else "none"
    return str(v).replace("_", " ") if t.startswith("enum:") else str(v)


def _d(s: str) -> date:
    return datetime.strptime(s[:10], "%Y-%m-%d").date()


# ------------------------------------------------------------------ facts
def build_facts(run: dict) -> dict:
    terms, ver = run["terms"], run["extraction"]["verify"]["fields"]
    deal, tm, rt, mk = run["deal"], run["timing"], run["returns"], run["market"]
    rows = []
    for n in KEY_TERMS:
        r = ver[n]
        if r["status"] == "not stated":
            continue
        rows.append({"term": NICE[n], "value": fmt_value(n, r["value"]), "section": r["section_id"], "section_label": r["section_label"],
                     "check": "verified" if r["status"] == "pass" else "FAILED verification: " + "; ".join(r["reasons"])})
    cand = []
    g = run.get("stated_closing")
    ag = (terms.get("agreement_date") or {}).get("value")
    gs = (terms.get("go_shop_days") or {}).get("value")
    if gs is not None and ag:
        try:
            end = _d(gs) if isinstance(gs, str) and "-" in gs else _d(ag) + timedelta(days=int(float(gs)))
            cand.append({"date": end.isoformat(), "what": "go-shop period ends"})
        except (TypeError, ValueError):
            pass
    if g:
        cand += [{"date": g["lo"], "what": "start of the stated closing window"}, {"date": g["hi"], "what": "end of the stated closing window"}]
    if tm.get("date"):
        cand.append({"date": tm["date"], "what": "model forecast of the closing date"})
    if tm.get("hi_date"):
        cand.append({"date": tm["hi_date"], "what": "upper end of the 80% closing interval"})
    od = (terms.get("outside_date") or {}).get("value")
    if od and len(str(od)) == 10 and str(od)[4] == "-":
        cand.append({"date": od, "what": "outside date (before extensions)"})
    cand.sort(key=lambda x: x["date"])
    facts = {
        "deal": {"target": deal["company"], "ticker": deal.get("ticker"), "acquirer": (terms.get("acquirer") or {}).get("value"),
                 "announced": deal["announce_date"], "agreement_date": ag, "industry": deal.get("sic_description"),
                 "deal_value": usd(mk.get("deal_value_usd")) if mk.get("deal_value_usd") else "n/a"},
        "terms": rows,
        "timing": {"model": tm.get("model_label"), "forecast_close": tm.get("date"), "forecast_days": f"{tm['days']:.0f}" if tm.get("days") else None,
                   "interval_80": f"{tm['lo_date']} to {tm['hi_date']}" if tm.get("lo_date") else None,
                   "stated_expected_closing": (f"{g['text']} ({g['lo']} to {g['hi']})" if g else "not stated"),
                   "outside_date": fmt_value("outside_date", od)},
        "market": {"price": usd(rt.get("price"), True) if rt.get("price") else "n/a", "price_source": mk.get("price_source"),
                   "offer_value": usd(rt.get("offer_value"), True) if rt.get("offer_value") else "n/a", "offer_basis": mk.get("offer_basis"),
                   "unaffected_price": usd(rt.get("unaffected_price"), True) if rt.get("unaffected_price") else "n/a",
                   "spread": pct(rt.get("spread")), "annualized_spread": pct(rt.get("annualized_spread"), 1),
                   "market_implied_p_mkt": pct(rt.get("p_mkt"), 1), "p_adverse_break": pct(rt.get("p_break"), 1),
                   "p_break_source": rt.get("p_break_source"), "loss_if_break": pct(rt.get("loss_if_break")),
                   "downside_price": usd(rt.get("downside_price"), True) if rt.get("downside_price") else "n/a"},
        "returns": {"expected_return": pct(rt.get("expected_return")), "expected_days": f"{rt['expected_days']:.0f}" if rt.get("expected_days") else None,
                    "expected_annualized_return": pct(rt.get("expected_annualized_return"), 1),
                    "break_even_p_break": pct(rt.get("break_even_p_break"), 1), "p_topped": pct(rt.get("p_topped"))},
        "break_risk": break_risk(rt),
        "candidate_dates": cand,
        "not_found_or_review": [NICE.get(n, n) + (" (not stated)" if r["status"] == "not stated" else " (failed verification)")
                                for n, r in ver.items() if r["status"] != "pass" and n in KEY_TERMS],
    }
    return facts


def break_risk(rt: dict) -> dict | None:
    """P1's break probability against the break-even, decided in code (pipeline 1.3). The raw market-implied
    probability is kept only as a secondary figure with its assumption spelled out."""
    pb, be, pm = rt.get("p_break"), rt.get("break_even_p_break"), rt.get("p_mkt")
    if pb is None or be is None:
        return None
    calibrated = "logistic" in (rt.get("p_break_source") or "")
    name = "calibrated break probability" if calibrated else "historical break probability"
    gap = abs(be - pb) * 100
    side = ("below", "pays for") if pb < be else ("above", "does not pay for")
    out = {"p_break": pct(pb, 1), "p_break_kind": name, "p_break_source": rt.get("p_break_source"), "break_even": pct(be, 1),
           "gap": f"{gap:.1f} percentage points",
           "verdict": f"P1's {name} ({pct(pb, 1)}) is {side[0]} the break-even ({pct(be, 1)}) by {gap:.1f} percentage points: "
                      f"the spread {side[1]} the modelled break risk."}
    if pm is not None and rt.get("unaffected_price") and rt.get("price"):
        fall = 1 - rt["unaffected_price"] / rt["price"]
        out["raw_market_implied"] = pct(pm, 1)
        out["raw_market_implied_note"] = (f"The raw market-implied probability ({pct(pm, 1)}) assumes that a break sends the price "
                                          f"back to the unaffected {usd(rt['unaffected_price'], True)} (a {pct(fall, 1)} fall); P1's "
                                          f"day-1 market logistic, fitted on 2001-2018 deals, turns it into the calibrated {pct(pb, 1)}.")
    return out


def allowed_numbers(facts: dict) -> tuple[list[float], set[int]]:
    s = json.dumps(facts)
    nums = numbers_in(s)
    years = {int(x) for x in nums if 1990 <= x <= 2100 and float(x).is_integer()}
    return nums, years


def check(prose: dict, facts: dict, chunks: list[Chunk]) -> list[str]:
    """Violations: numbers not in FACTS, cited sections that do not exist, dates not among the candidates."""
    if not isinstance(prose, dict):
        return ["the reply is not a JSON object"]
    nums, years = allowed_numbers(facts)
    out = []
    texts = [prose.get("summary", "")] + [f"{r.get('title', '')} {r.get('why', '')}" for r in prose.get("risks", [])] \
        + list(prose.get("thesis_breakers", [])) + [m.get("trigger", "") for m in prose.get("monitoring", [])]
    for t in texts:
        for v in memo_violations(str(t), nums, years):
            out.append(f"number {v['token']!r} is not in FACTS (\"...{v['context']}...\")")
    for r in prose.get("risks", []):
        for s in r.get("sections", []) or []:
            if not resolve(str(s), chunks):
                out.append(f"risk {r.get('title', '')!r} cites section {s!r}, which does not exist")
    cands = {c["date"] for c in facts["candidate_dates"]}
    for m in prose.get("monitoring", []):
        d = m.get("date")
        if d not in (None, "", "null") and d not in cands:
            out.append(f"monitoring date {d} is not one of FACTS.candidate_dates")
    if len(prose.get("risks", [])) != 3:
        out.append(f"{len(prose.get('risks', []))} risks instead of 3")
    out += break_risk_violations(prose, facts)
    return out


_CH = r"(?:[^.;:]|(?<=\d)\.(?=\d))"           # any character of the same clause (a decimal point does not end it)
_PROB = r"probabilit\w*|break-even|p\(break\)|p_mkt"
_CMP = r"\b(?:above|below|beyond|exceed\w*|over|under|than|past|higher|lower|greater|less)\b"
_SPREAD_VS_PROB = [
    re.compile(rf"\bspreads?\b(?:(?!{_PROB}){_CH}){{0,80}}?{_CMP}{_CH}{{0,60}}?(?:{_PROB})", re.I),
    re.compile(rf"(?:{_PROB})(?:(?!spread){_CH}){{0,80}}?{_CMP}(?:(?!{_PROB}){_CH}){{0,60}}?\bspreads?\b", re.I),
]
_EXPLAINED = re.compile(r"(?i)unaffected|falls? back|fell back|sends? the price|raw|assum")


def _sentences(text: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z(])", str(text)) if x.strip()]


def _has_pct(sentence: str, value: str | None) -> bool:
    if not value or value == "n/a":
        return False
    v = float(value.rstrip("%"))
    return any(abs(float(x) - v) <= 0.051 for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|percent)", sentence))


def break_risk_violations(prose: dict, facts: dict) -> list[str]:
    """Pipeline 1.3 rules: the summary weighs P1's break probability against the break-even; the raw market-implied
    probability appears only with its explanation and never alone against the break-even; no spread is compared
    with a probability."""
    out, br = [], facts.get("break_risk")
    texts = [("summary", prose.get("summary", ""))] + [(f"risk {i + 1}", f"{r.get('title', '')}. {r.get('why', '')}") for i, r in enumerate(prose.get("risks", []))] \
        + [("thesis breaker", t) for t in prose.get("thesis_breakers", [])] + [("monitoring", m.get("trigger", "")) for m in prose.get("monitoring", [])]
    if br:
        summ = str(prose.get("summary", ""))
        if not (_has_pct(summ, br["p_break"]) and _has_pct(summ, br["break_even"])):
            out.append(f"the summary must weigh P1's {br['p_break_kind']} ({br['p_break']}) against the break-even ({br['break_even']})")
        raw = br.get("raw_market_implied")
        for where, t in texts:
            for sent in _sentences(t):
                if raw and _has_pct(sent, raw) and not _has_pct(sent, br["p_break"]):
                    if _has_pct(sent, br["break_even"]):
                        out.append(f"{where}: the raw market-implied probability ({raw}) is set against the break-even instead of "
                                   f"P1's {br['p_break_kind']} ({br['p_break']}): \"{sent[:160]}\"")
                    elif not _EXPLAINED.search(sent):
                        out.append(f"{where}: the raw market-implied probability ({raw}) appears without its explanation: \"{sent[:160]}\"")
    for where, t in texts:
        for sent in _sentences(t):
            if any(rx.search(sent) for rx in _SPREAD_VS_PROB):
                out.append(f"{where}: a spread is compared with a probability: \"{sent[:160]}\"")
    return out


def write(run: dict, chunks: list[Chunk], model: str | None = None, effort: str | None = None) -> dict:
    model, effort = model or C.MEMO_MODEL, effort or C.MEMO_EFFORT
    facts = build_facts(run)
    msgs = [{"role": "user", "content": "FACTS:\n" + json.dumps(facts, indent=1) + "\n\nWrite the memo prose."}]
    calls, gate, prose, problems = [], "ship", None, []
    for attempt in (1, 2):
        r = llm.call(model, msgs, system=SYSTEM, max_tokens=6000, effort=effort, tag=f"memo:{attempt}")
        calls.append({"tag": f"memo:{attempt}", **r.summary()})
        try:
            prose = llm.parse_json(r.text)
        except ValueError:
            prose = None
        problems = check(prose, facts, chunks)
        if not problems:
            gate = "ship" if attempt == 1 else "ship after rewrite"
            break
        gate = "human review"
        msgs = msgs + [llm.assistant_turn(r), {"role": "user", "content": "A checker found these problems:\n- " + "\n- ".join(problems) +
                                               "\nRewrite the whole JSON, using only numbers and dates that appear in FACTS."}]
    md = render(run, facts, prose if isinstance(prose, dict) else {}, gate, problems)
    return {"facts": facts, "prose": prose, "gate": gate, "problems": problems, "markdown": md, "calls": calls, "model": model,
            "cost_usd": round(sum(c["cost_usd"] for c in calls), 6), "seconds": round(sum(c["seconds"] for c in calls), 2)}


def render(run: dict, f: dict, p: dict, gate: str, problems: list[str]) -> str:
    d, m, t, r = f["deal"], f["market"], f["timing"], f["returns"]
    ex = run["extraction"]
    status = {"ship": "numbers checked", "ship after rewrite": "numbers checked after one rewrite"}.get(gate, "HUMAN REVIEW: numbers check failed")
    L = [f"# {d['target']}{' (' + d['ticker'] + ')' if d.get('ticker') else ''}: merger arbitrage underwriting memo", "",
         f"Announced {d['announced']} · acquirer {d.get('acquirer') or 'n/a'} · as of {run['as_of']} · terms read by {ex['version']} "
         f"({ex['model']}) · {status}", ""]
    if p.get("summary"):
        L += [f"**Summary.** {p['summary']}", ""]
    L += ["## Deal snapshot", "", "| | |", "|---|---|",
          f"| Offer value per share | {m['offer_value']} ({m['offer_basis']}) |",
          f"| Target price | {m['price']} ({m['price_source']}) |",
          f"| Spread · annualized | {m['spread']} · {m['annualized_spread']} |",
          f"| Deal value | {d['deal_value']} |", f"| Industry | {d.get('industry') or 'n/a'} |", "",
          "## Key terms (each verified against the cited section)", "", "| Term | Value | Section | Check |", "|---|---|---|---|"]
    for row in f["terms"]:
        val = str(row["value"]).replace("|", "/")
        L.append(f"| {row['term']} | {val[:160]} | {row['section_label'] or row['section'] or ''} | "
                 f"{'✓' if row['check'] == 'verified' else '✗ ' + row['check'][:80]} |")
    L += ["", "## Timing", "", "| | |", "|---|---|",
          f"| Model forecast | {t['forecast_close'] or 'n/a'} ({t['forecast_days'] or '?'} days); 80% interval {t['interval_80'] or 'n/a'} |",
          f"| Stated expected closing | {t['stated_expected_closing']} |", f"| Outside date | {t['outside_date']} |",
          f"| Timing model | {t['model']} |", "",
          "## Break risk and downside", "", "| | |", "|---|---|",
          f"| P(adverse break), P1 | {m['p_adverse_break']} ({m['p_break_source']}) |",
          f"| Raw market-implied probability | {m['market_implied_p_mkt']} (if a break sent the price back to the unaffected {m['unaffected_price']}; not P1's estimate) |",
          f"| Loss if it breaks | {m['loss_if_break']} (P1 sizing value) → downside price {m['downside_price']} |", "",
          "## Expected return", "", "| | |", "|---|---|",
          f"| Expected return · expected holding days | {r['expected_return']} · {r['expected_days'] or 'n/a'} |",
          f"| **Expected annualized return** | **{r['expected_annualized_return']}** |",
          f"| Break-even break probability (spread / (spread + loss)) | {r['break_even_p_break']} vs P1's {m['p_adverse_break']} |",
          f"| Verdict (computed) | {(f.get('break_risk') or {}).get('verdict', 'n/a: no price')} |", ""]
    if run["returns"].get("sensitivity") and not run["returns"].get("price"):
        L += ["No price: expected annualized return at other spreads.", "", "| Spread | Price | P(break) | Expected annualized return |", "|---|---|---|---|"]
        for s in run["returns"]["sensitivity"]:
            L.append(f"| {pct(s['spread'], 1)} | {usd(s['price'], True)} | {pct(s['p_break'], 1)} | {pct(s['expected_annualized_return'], 1)} |")
        L.append("")
    if p.get("risks"):
        L += ["## Top 3 risks", ""]
        for i, k in enumerate(p["risks"], 1):
            secs = sorted({"press release" if str(x).upper().startswith("PR") else re.sub(r"-p\d+$", "", str(x)) for x in k.get("sections", [])})
            L.append(f"{i}. **{k.get('title', '')}** {k.get('why', '')} ({'; '.join(secs)})")
        L.append("")
    if p.get("thesis_breakers"):
        L += ["## What would break the thesis", ""] + [f"- {x}" for x in p["thesis_breakers"]] + [""]
    if p.get("monitoring"):
        L += ["## Monitoring triggers", "", "| Date | Trigger |", "|---|---|"]
        L += [f"| {x.get('date') or 'no date'} | {x.get('trigger', '')} |" for x in p["monitoring"]] + [""]
    if f["not_found_or_review"]:
        L += ["## Not found or needing review", "", "- " + "\n- ".join(f["not_found_or_review"]), ""]
    if problems and gate == "human review":
        L += ["## Memo check: open problems", "", "- " + "\n- ".join(problems), ""]
    return "\n".join(L)
