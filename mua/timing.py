"""timing tool: days from announcement to closing, from inputs the agent has at announcement.

Inputs (all public at announcement): the extracted terms (structure, consideration, approvals, votes, financing
condition, fees, outside date, go-shop, CVR, collar), the parties' stated expected closing (parsed in code), deal
size (offer x shares outstanding from SEC XBRL), the target's industry (SIC from EDGAR) and P1's FRED market
context. Model: LightGBM on log days with an 80% interval (quantile models, split-conformal calibration), as in P1.

Two model files, the app says which one is loaded:
  models/local/timing_real.txt   trained by scripts/train_timing.py on P1's deals 2001-2018 (licensed: git-ignored)
  models/timing_standin.txt      the same model trained on P1's synthetic sample, so the public repo runs
"""
from __future__ import annotations

import json
import math
import re
from datetime import date, datetime, timedelta

import numpy as np

from . import config as C
from .market import FRED_FEATURES

TERM_FEATURES = ["tender", "cons_stock", "cons_mixed", "log_value", "sector_bank", "sector_insurance", "sector_utility",
                 "sector_telecom", "sector_pharma", "sector_tech", "reg_hsr", "reg_foreign", "reg_cfius", "reg_fcc", "reg_bank",
                 "reg_insurance", "reg_utility", "financing_condition", "target_vote", "acquirer_vote", "go_shop", "cvr",
                 "collar", "fee_target_pct", "fee_reverse_pct", "outside_months", "guide_days", "guide_lo_days", "guide_hi_days"]
FEATURES = TERM_FEATURES + FRED_FEATURES
REAL = C.MODELS_LOCAL / "timing_real.txt"
STANDIN = C.MODELS / "timing_standin.txt"


def sectors(sic) -> dict:
    try:
        s = int(str(sic)[:4])
    except (TypeError, ValueError):
        return {k: np.nan for k in ("sector_bank", "sector_insurance", "sector_utility", "sector_telecom", "sector_pharma", "sector_tech")}
    s2, s3 = s // 100, s // 10
    return {"sector_bank": float(s2 in (60, 61)), "sector_insurance": float(s2 in (63, 64)), "sector_utility": float(s2 == 49),
            "sector_telecom": float(s2 == 48), "sector_pharma": float(s3 == 283), "sector_tech": float(s2 == 73)}


# ------------------------------------------------------------------ stated expected closing
_Q = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
          "eleven": 11, "twelve": 12, "fifteen": 15, "eighteen": 18, "twenty-four": 24}


def _qrange(y: int, q: int) -> tuple[date, date]:
    start = date(y, 3 * (q - 1) + 1, 1)
    end = date(y + (q == 4), (3 * q) % 12 + 1, 1) - timedelta(days=1)
    return start, end


def _add_months(d: date, m: int) -> date:
    y, mo = divmod(d.month - 1 + m, 12)
    yy, mm = d.year + y, mo + 1
    import calendar
    return date(yy, mm, min(d.day, calendar.monthrange(yy, mm)[1]))


def _year(s: str) -> int:
    y = int(s)
    return 2000 + y if y < 100 else y


def parse_expected_closing(text: str | None, announce: str, fiscal_year_end: str = "1231") -> dict | None:
    """Stated expected closing -> window (lo, hi) and its midpoint in days after the announcement.
    Calendar and fiscal quarters/halves, mid/early/late/end of year, "by"/"before", "within N months"."""
    if not text:
        return None
    a = datetime.strptime(announce[:10], "%Y-%m-%d").date()
    t = text.lower().replace("–", "-").replace("—", "-")
    fye_m = int(str(fiscal_year_end or "1231")[:2]) if str(fiscal_year_end or "").isdigit() else 12
    wins: list[tuple[date, date]] = []

    def fiscal_q(fy: int, q: int) -> tuple[date, date]:
        start_m = fye_m % 12 + 1                                    # first month of the fiscal year
        fy_start = date(fy - 1 if start_m > 1 else fy, start_m, 1)
        s = _add_months(fy_start, 3 * (q - 1))
        return s, _add_months(s, 3) - timedelta(days=1)
    for m in re.finditer(r"\b(?:q([1-4])|([1-4])q|(first|second|third|fourth|1st|2nd|3rd|4th)\s+(?:fiscal\s+)?quarter)\s*(?:of\s+)?"
                         r"(fiscal\s+(?:year\s+)?|fy\s*)?'?(\d{2,4})\b", t):
        q = int(m.group(1) or m.group(2) or _Q[m.group(3)])
        y = _year(m.group(5))
        wins.append(fiscal_q(y, q) if m.group(4) and fye_m != 12 else _qrange(y, q))
    for m in re.finditer(r"\bq([1-4])\s+fy\s*'?(\d{2,4})\b|\bfy\s*'?(\d{2,4})\s+q([1-4])\b", t):
        q, y = (int(m.group(1)), _year(m.group(2))) if m.group(1) else (int(m.group(4)), _year(m.group(3)))
        wins.append(fiscal_q(y, q) if fye_m != 12 else _qrange(y, q))
    for m in re.finditer(r"\b(?:(first|second|1st|2nd)\s+half|h([12])|([12])h)\s*(?:of\s+)?(fiscal\s+(?:year\s+)?|fy\s*)?'?(\d{2,4})\b", t):
        h = 1 if (m.group(1) in ("first", "1st") or m.group(2) == "1" or m.group(3) == "1") else 2
        y = _year(m.group(5))
        if m.group(4) and fye_m != 12:
            s = fiscal_q(y, 1 if h == 1 else 3)[0]
            wins.append((s, _add_months(s, 6) - timedelta(days=1)))
        else:
            wins.append((date(y, 1, 1), date(y, 6, 30)) if h == 1 else (date(y, 7, 1), date(y, 12, 31)))
    for m in re.finditer(r"\b(early|mid|middle of|late|end of|the end of|year[- ]end|by the end of|by year[- ]end)\s*[- ]?\s*(?:calendar\s+)?(?:year\s+)?'?(\d{4})\b", t):
        y, w = int(m.group(2)), m.group(1)
        if w == "early":
            wins.append((date(y, 1, 1), date(y, 4, 30)))
        elif w in ("mid", "middle of"):
            wins.append((date(y, 5, 1), date(y, 8, 31)))
        elif w == "late":
            wins.append((date(y, 9, 1), date(y, 12, 31)))
        elif w.startswith("by"):
            wins.append((a, date(y, 12, 31)))
        else:
            wins.append((date(y, 10, 1), date(y, 12, 31)))
    for m in re.finditer(r"\b(\d{4})\s+year[- ]end\b", t):
        y = int(m.group(1)); wins.append((date(y, 10, 1), date(y, 12, 31)))
    for m in re.finditer(r"\bwithin\s+(\d+|[a-z\-]+)\s+(?:to\s+(\d+|[a-z\-]+)\s+)?months\b", t):
        n1 = int(m.group(1)) if m.group(1).isdigit() else _WORDS.get(m.group(1))
        if n1:
            wins.append((a, _add_months(a, n1)))
    for m in re.finditer(r"\b(?:in\s+)?(\d+|[a-z\-]+)\s+to\s+(\d+|[a-z\-]+)\s+months\b", t):
        n1 = int(m.group(1)) if m.group(1).isdigit() else _WORDS.get(m.group(1))
        n2 = int(m.group(2)) if m.group(2).isdigit() else _WORDS.get(m.group(2))
        if n1 and n2:
            wins.append((_add_months(a, n1), _add_months(a, n2)))
    if not wins:
        m = re.search(r"\b(?:in|during|calendar(?:\s+year)?|by)\s+(?:calendar\s+year\s+)?(\d{4})\b", t)
        if m:
            y = int(m.group(1))
            wins.append((max(a, date(y, 1, 1)), date(y, 12, 31)))
    if not wins:
        return None
    lo, hi = min(w[0] for w in wins), max(w[1] for w in wins)
    lo, hi = max(lo, a), max(hi, a + timedelta(days=1))
    mid = lo + (hi - lo) / 2
    return {"lo": lo.isoformat(), "hi": hi.isoformat(), "mid": mid.isoformat(), "lo_days": (lo - a).days, "hi_days": (hi - a).days,
            "days": (mid - a).days, "text": text}


# ------------------------------------------------------------------ features from the agent's terms
def _v(terms: dict, k: str):
    x = (terms or {}).get(k)
    return x.get("value") if isinstance(x, dict) else x


def _b(x) -> float:
    return float("nan") if x is None else float(bool(x))


def outside_months(terms: dict) -> float:
    od, ad = _v(terms, "outside_date"), _v(terms, "agreement_date")
    try:
        d1 = datetime.strptime(str(od)[:10], "%Y-%m-%d").date()
        d0 = datetime.strptime(str(ad)[:10], "%Y-%m-%d").date()
        return (d1 - d0).days / 30.44
    except (TypeError, ValueError):
        m = re.search(r"(\d+)\s+months", str(od or ""))
        return float(m.group(1)) if m else float("nan")


def features_from_terms(terms: dict, sic: str, deal_value_m: float | None, guide: dict | None, fred: dict) -> dict:
    regs = " ".join(str(x) for x in (_v(terms, "sector_regulators") or [])).lower()
    foreign = _v(terms, "other_antitrust_or_foreign_approvals")
    cons = _v(terms, "consideration_type")
    f = {
        "tender": float("nan") if _v(terms, "structure") is None else float(_v(terms, "structure") == "tender_offer"),
        "cons_stock": float("nan") if cons is None else float(cons == "stock"),
        "cons_mixed": float("nan") if cons is None else float(cons == "mixed"),
        "log_value": math.log(deal_value_m) if deal_value_m and deal_value_m > 0 else float("nan"),
        **sectors(sic),
        "reg_hsr": _b(_v(terms, "hsr_required")),
        "reg_foreign": float("nan") if foreign is None else float(len(foreign) > 0),
        "reg_cfius": _b(_v(terms, "cfius_required")),
        "reg_fcc": float("fcc" in regs or "communications commission" in regs),
        "reg_bank": float(any(w in regs for w in ("federal reserve", "occ", "fdic", "comptroller", "bank", "banking"))),
        "reg_insurance": float("insurance" in regs),
        "reg_utility": float(any(w in regs for w in ("ferc", "energy regulatory", "utility", "public service", "nrc", "nuclear"))),
        "financing_condition": _b(_v(terms, "financing_condition")),
        "target_vote": _b(_v(terms, "target_shareholder_vote")),
        "acquirer_vote": _b(_v(terms, "acquirer_shareholder_vote")),
        "go_shop": float(_v(terms, "go_shop_days") is not None),
        "cvr": float(_v(terms, "cvr") is not None),
        "collar": float(_v(terms, "collar") is not None),
        "fee_target_pct": float("nan"), "fee_reverse_pct": float("nan"),
        "outside_months": outside_months(terms),
        "guide_days": float(guide["days"]) if guide else float("nan"),
        "guide_lo_days": float(guide["lo_days"]) if guide else float("nan"),
        "guide_hi_days": float(guide["hi_days"]) if guide else float("nan"),
    }
    for k, src in (("fee_target_pct", "target_termination_fee_usd"), ("fee_reverse_pct", "reverse_termination_fee_usd")):
        x = _v(terms, src)
        if x is not None and deal_value_m:
            try:
                f[k] = float(x) / 1e6 / deal_value_m
            except (TypeError, ValueError):
                pass
    f.update({k: float(fred.get(k, float("nan"))) for k in FRED_FEATURES})
    return f


# ------------------------------------------------------------------ model
class TimingModel:
    def __init__(self, path, meta: dict):
        import lightgbm as lgb
        self.meta = meta
        self.kind = meta.get("kind", "standin")
        self.boosters = [lgb.Booster(model_file=str(path))]
        extra = [path.with_name(path.stem + f"_{q}.txt") for q in ("q10", "q90")]
        self.q = [lgb.Booster(model_file=str(p)) for p in extra] if all(p.exists() for p in extra) else None

    @property
    def label(self) -> str:
        return self.meta.get("label", self.kind)

    def predict(self, feats: dict, announce: str) -> dict:
        x = np.array([[feats.get(k, np.nan) for k in self.meta["features"]]], dtype=float)
        mu = float(np.mean([b.predict(x)[0] for b in self.boosters]))
        a = datetime.strptime(announce[:10], "%Y-%m-%d").date()
        days = float(np.exp(mu))
        out = {"days": round(days, 1), "date": (a + timedelta(days=round(days))).isoformat(), "model": self.kind, "model_label": self.label}
        if self.q:
            Q = float(self.meta.get("conformal_q", 0.0))
            lo, hi = float(np.exp(self.q[0].predict(x)[0] - Q)), float(np.exp(self.q[1].predict(x)[0] + Q))
            lo, hi = min(lo, days), max(hi, days)
            out.update(lo_days=round(lo, 1), hi_days=round(hi, 1), lo_date=(a + timedelta(days=round(lo))).isoformat(),
                       hi_date=(a + timedelta(days=round(hi))).isoformat(), interval="80% (conformal)")
        return out


_LOADED = None


def load() -> TimingModel:
    """The model trained on P1's real deals if it is on this machine, else the synthetic stand-in."""
    global _LOADED
    if _LOADED is None:
        path = REAL if REAL.exists() else STANDIN
        meta = json.loads(path.with_suffix(".json").read_text())
        _LOADED = TimingModel(path, meta)
    return _LOADED
