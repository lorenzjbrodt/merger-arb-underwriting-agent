"""Public market inputs: share prices (yfinance), shares outstanding (SEC XBRL), market context (FRED).
Every function returns None (never raises) when a source is unavailable, and says where a number came from."""
from __future__ import annotations

import io
import json
import time
import warnings
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import requests

from . import config as C

import logging
logging.getLogger("yfinance").setLevel(logging.CRITICAL)

FRED_DIR = C.DATA / "fred"
FRED_SERIES = ["VIXCLS", "DBAA", "DAAA", "DGS10", "NASDAQCOM"]
FRED_FEATURES = ["mkt_vix", "mkt_vix_chg_30d", "mkt_baa_aaa_spread", "mkt_baa_10y_spread", "mkt_ust10y",
                 "mkt_equity_ret_3m", "mkt_equity_ret_12m"]


# ------------------------------------------------------------------ prices
def _yf_history(ticker: str, start: date, end: date) -> pd.DataFrame | None:
    try:
        import yfinance as yf
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            h = yf.Ticker(ticker).history(start=start.isoformat(), end=end.isoformat(), auto_adjust=False)
        return complete_bars(h)
    except Exception:  # noqa: BLE001
        return None


def complete_bars(h: pd.DataFrame | None) -> pd.DataFrame | None:
    """Daily bars with a close. During the trading day yfinance returns today's unfinished bar with a NaN close
    (pipeline 1.2 fix: 1.1 passed that NaN on as the price)."""
    if h is None or not len(h):
        return None
    h = h[h["Close"].notna()]
    return h if len(h) else None


def last_price(ticker: str) -> dict | None:
    """Latest close (yfinance)."""
    h = _yf_history(ticker, date.today() - timedelta(days=10), date.today() + timedelta(days=1))
    if h is None:
        return None
    return {"price": float(h["Close"].iloc[-1]), "date": h.index[-1].date().isoformat(), "source": f"yfinance close of {ticker}"}


def close_on_or_after(ticker: str, d: str, days: int = 7) -> dict | None:
    d0 = datetime.strptime(d[:10], "%Y-%m-%d").date()
    h = _yf_history(ticker, d0, d0 + timedelta(days=days))
    if h is None:
        return None
    return {"price": float(h["Close"].iloc[0]), "date": h.index[0].date().isoformat(), "source": f"yfinance close of {ticker}"}


def close_before(ticker: str, d: str, days: int = 10) -> dict | None:
    d0 = datetime.strptime(d[:10], "%Y-%m-%d").date()
    h = _yf_history(ticker, d0 - timedelta(days=days), d0)
    if h is None:
        return None
    return {"price": float(h["Close"].iloc[-1]), "date": h.index[-1].date().isoformat(), "source": f"yfinance close of {ticker}"}


# ------------------------------------------------------------------ SEC XBRL
def shares_outstanding(cik: str, before: str) -> dict | None:
    """Latest dei:EntityCommonStockSharesOutstanding reported on or before `before` (data.sec.gov companyfacts)."""
    from .edgar import cik10, fetch
    c = cik10(cik)
    path = C.EDGAR_CACHE / "companyfacts" / f"CIK{c}.json"
    try:
        if not path.exists() or time.time() - path.stat().st_mtime > 7 * 86400:
            raw = fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c}.json")
            if not raw:
                return None
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        facts = json.loads(path.read_text())
        rows = facts.get("facts", {}).get("dei", {}).get("EntityCommonStockSharesOutstanding", {}).get("units", {}).get("shares", [])
        rows = [r for r in rows if r.get("end") and r["end"] <= before[:10]]
        if not rows:
            return None
        r = max(rows, key=lambda r: (r["end"], r.get("filed", "")))
        # a company with several share classes reports one row per class at the same date: add them up
        same = [x for x in rows if x["end"] == r["end"] and x.get("accn") == r.get("accn")]
        return {"shares": float(sum(x["val"] for x in same)), "as_of": r["end"], "form": r.get("form"),
                "source": f"SEC XBRL dei:EntityCommonStockSharesOutstanding ({r.get('form')}, as of {r['end']})"}
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ FRED
def _series(name: str, need_through: date | None = None) -> pd.Series | None:
    FRED_DIR.mkdir(parents=True, exist_ok=True)
    path = FRED_DIR / f"{name}.csv"
    stale = not path.exists() or time.time() - path.stat().st_mtime > 86400
    if stale:
        try:
            r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={name}&cosd=1999-01-01",
                             headers={"User-Agent": "merger-arb-underwriting-agent/0.1"}, timeout=30)
            if r.status_code == 200 and r.text.startswith("observation_date"):
                path.write_text(r.text)
        except requests.RequestException:
            pass
    if not path.exists():
        p1 = C.P1_ROOT / "data" / "external" / "fred" / f"{name}.csv"      # public FRED data cached by Project 1
        if p1.exists():
            path.write_text(p1.read_text())
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df.columns = ["date", "value"]
    s = pd.Series(pd.to_numeric(df["value"], errors="coerce").to_numpy(), index=pd.to_datetime(df["date"]))
    return s.dropna().sort_index()


def _asof(s: pd.Series, d: pd.Timestamp, lag_days: int = 0) -> float:
    key = d - pd.Timedelta(days=lag_days)
    pos = s.index.searchsorted(key, side="left") - 1          # strictly before the date
    return float(s.iloc[pos]) if pos >= 0 else float("nan")


def fred_features(announce_date: str) -> dict:
    """P1's market-context features as of the announcement date (last observation strictly before it)."""
    d = pd.Timestamp(announce_date[:10])
    s = {k: _series(k) for k in FRED_SERIES}
    out = {k: float("nan") for k in FRED_FEATURES}
    if all(v is not None for v in s.values()):
        out["mkt_vix"] = _asof(s["VIXCLS"], d)
        out["mkt_vix_chg_30d"] = out["mkt_vix"] - _asof(s["VIXCLS"], d, 30)
        out["mkt_baa_aaa_spread"] = _asof(s["DBAA"], d) - _asof(s["DAAA"], d)
        out["mkt_baa_10y_spread"] = _asof(s["DBAA"], d) - _asof(s["DGS10"], d)
        out["mkt_ust10y"] = _asof(s["DGS10"], d)
        out["mkt_equity_ret_3m"] = _asof(s["NASDAQCOM"], d) / _asof(s["NASDAQCOM"], d, 91) - 1
        out["mkt_equity_ret_12m"] = _asof(s["NASDAQCOM"], d) / _asof(s["NASDAQCOM"], d, 365) - 1
    return out


def fred_features_bulk(dates: pd.Series) -> pd.DataFrame:
    s = {k: _series(k) for k in FRED_SERIES}

    def asof(name, lag=0):
        ser = s[name]
        key = (pd.to_datetime(dates) - pd.Timedelta(days=lag)).to_numpy()
        pos = ser.index.searchsorted(key, side="left") - 1
        out = np.full(len(key), np.nan)
        ok = pos >= 0
        out[ok] = ser.to_numpy()[pos[ok]]
        return out
    M = pd.DataFrame(index=dates.index)
    M["mkt_vix"] = asof("VIXCLS")
    M["mkt_vix_chg_30d"] = M["mkt_vix"] - asof("VIXCLS", 30)
    M["mkt_baa_aaa_spread"] = asof("DBAA") - asof("DAAA")
    M["mkt_baa_10y_spread"] = asof("DBAA") - asof("DGS10")
    M["mkt_ust10y"] = asof("DGS10")
    M["mkt_equity_ret_3m"] = asof("NASDAQCOM") / asof("NASDAQCOM", 91) - 1
    M["mkt_equity_ret_12m"] = asof("NASDAQCOM") / asof("NASDAQCOM", 365) - 1
    return M[FRED_FEATURES]
