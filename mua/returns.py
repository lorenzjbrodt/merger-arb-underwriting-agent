"""Return calculator: arithmetic in code, following P1's src/expected_return.py.

  spread              offer value / price - 1
  p_mkt               (offer value - price) / (offer value - unaffected price), clipped to [0, 1]
  P(adverse break)    P1's day-1 market logistic on p_mkt and the clipped spread (models/p1_constants.json)
  P(topped), bump     P1 historical values; loss if it breaks 31.21% (P1's sizing value)
  P(close)            1 - P(break) - P(topped)
  expected return     P(close) x spread + P(topped) x (spread + bump) - P(break) x loss
  expected days       P(close) x days to close + P(topped) x days to a topping bid + P(break) x days to a break (min 15)
  expected annualized return = expected return / (expected days / 365)
  annualized spread   spread / (days to close / 365)
  break-even P(break) spread / (spread + loss)
"""
from __future__ import annotations

import json
import math

from . import config as C

P1 = json.loads((C.MODELS / "p1_constants.json").read_text())


def _v(terms: dict, k: str):
    x = (terms or {}).get(k)
    return x.get("value") if isinstance(x, dict) else x


def offer_value(terms: dict, acquirer_price: float | None = None) -> dict:
    """Value per target share of the consideration today (cash + exchange ratio x acquirer price)."""
    cons = _v(terms, "consideration_type")
    cash = _v(terms, "cash_per_share")
    ratio = _v(terms, "exchange_ratio")
    head = _v(terms, "offer_price_per_share")
    if cons == "cash" or (not ratio and (cash or head)):
        v = cash if cash else head
        return {"value": float(v) if v else None, "basis": "cash per share" if v else "not stated"}
    if ratio and acquirer_price:
        v = float(cash or 0) + float(ratio) * float(acquirer_price)
        return {"value": v, "basis": f"{float(cash or 0):.2f} cash + {float(ratio):g} x acquirer price {float(acquirer_price):.2f}"}
    if head:
        return {"value": float(head), "basis": "headline value at signing (acquirer price unavailable)"}
    return {"value": None, "basis": "not stated"}


def p_break_model(p_mkt: float, spread: float) -> float:
    b = P1["break_model"]
    lo, hi = b["spread_clip"]
    z = b["intercept"] + b["c_p_mkt"] * p_mkt + b["c_spread"] * min(max(spread, lo), hi)
    return 1.0 / (1.0 + math.exp(-z))


def compute(offer: float | None, price: float | None, unaffected: float | None, days_to_close: float | None) -> dict:
    """All return numbers for one deal at one price. Missing inputs give None, never an invented number."""
    out = {"offer_value": offer, "price": price, "unaffected_price": unaffected, "days_to_close": days_to_close,
           "loss_if_break": P1["loss_if_break"], "p_topped": P1["p_topped"], "topping_bump": P1["topping_bump"],
           "days_to_break": P1["days_to_break_mean"], "days_to_topping": P1["days_to_topping_mean"], "notes": []}
    if not offer or not price:
        out["notes"].append("no offer value or no price: spread and returns not computed")
        return out
    spread = offer / price - 1
    out["spread"] = spread
    out["break_even_p_break"] = spread / (spread + P1["loss_if_break"]) if spread > -P1["loss_if_break"] else None
    out["downside_price"] = price * (1 - P1["loss_if_break"])
    if unaffected and offer > unaffected:
        out["p_mkt"] = min(max((offer - price) / (offer - unaffected), 0.0), 1.0)
        out["p_break"] = p_break_model(out["p_mkt"], spread)
        out["p_break_source"] = "P1 day-1 market logistic (p_mkt and spread)"
    else:
        out["p_mkt"] = None
        out["p_break"] = P1["p_adverse_break_historical"]
        out["p_break_source"] = "P1 historical adverse-break rate (no unaffected price, so no market-implied probability)"
        out["notes"].append("break probability is the historical average: the unaffected price is missing")
    if days_to_close:
        pc = min(max(1 - out["p_break"] - P1["p_topped"], 0.0), 1.0)
        er = pc * spread + P1["p_topped"] * (spread + P1["topping_bump"]) - out["p_break"] * P1["loss_if_break"]
        ed = max(pc * days_to_close + P1["p_topped"] * P1["days_to_topping_mean"] + out["p_break"] * P1["days_to_break_mean"], 15.0)
        out.update(p_close=pc, expected_return=er, expected_days=ed, expected_annualized_return=er / (ed / 365.0),
                   annualized_spread=spread / (days_to_close / 365.0))
    else:
        out["notes"].append("no time-to-closing forecast: annualized numbers not computed")
    return out


def sensitivity(offer: float | None, unaffected: float | None, days_to_close: float | None,
                spreads=(0.005, 0.01, 0.02, 0.03, 0.05)) -> list[dict]:
    """What the deal returns at a range of prices (useful when no live price is available)."""
    if not offer:
        return []
    rows = []
    for s in spreads:
        r = compute(offer, offer / (1 + s), unaffected, days_to_close)
        rows.append({"spread": s, "price": offer / (1 + s), "p_break": r.get("p_break"), "expected_annualized_return": r.get("expected_annualized_return"),
                     "annualized_spread": r.get("annualized_spread"), "break_even_p_break": r.get("break_even_p_break")})
    return rows
