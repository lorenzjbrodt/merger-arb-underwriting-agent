"""Export the few Project 1 aggregates the return calculator needs -> models/p1_constants.json.

Reads Project 1's local, licensed files read-only (CRSP prices, Capital IQ deal table, outcome labels);
writes only aggregates: three coefficients of P1's day-1 market logistic and a handful of sample means.
Nothing deal-level leaves this script.

  P(adverse break)   P1's day-1 "market logistic" (src/day1_signals.py, one_origin: LogisticRegression(C=1) on the
                     market-implied probability p_mkt and the day-1 spread clipped to [-0.2, 0.6]), refitted exactly as
                     P1 fits it for the test period: priced all-cash core deals announced 2001-2018 that have an
                     announcement-date model score. Checked: its AUC on P1's 2019-2025 test deals.
  P(topped), bump,   P1's ranking-test sample (priced all-cash core deals announced 2013-2025, 1,205 deals): share topped,
  loss, days         mean return of topped deals over their day-1 spread, mean loss of adverse breaks (31.21%, the sizing
                     value), mean days held to a topping bid and to a break. Checked against results/common_sample_outcomes.json.

    python scripts/export_p1_constants.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua import config as C  # noqa: E402

I = C.P1_ROOT / "data" / "interim"


def med_by_structure() -> dict:
    """P1's benchmark 'median by deal type': median days to closing of completed core deals announced 2001-2018."""
    import pickle
    P = pickle.load(open(I / "duration.pkl", "rb"))["pred"]
    tr = P["core"].fillna(False) & P["closed"].fillna(False) & (P["year"] <= 2018)
    t = P.loc[tr, "tender"].fillna(False).astype(bool)
    d = P.loc[tr, "days"]
    return {"tender_offer": float(d[t].median()), "one_step_merger": float(d[~t].median()), "all": float(d.median())}


def main() -> None:
    deals = pd.read_parquet(I / "deals.parquet", columns=["deal_id", "year"])
    pf = pd.read_parquet(I / "price_features_crsp.parquet").set_index("deal_id").reindex(deals["deal_id"]).reset_index()
    oc = pd.read_parquet(I / "outcomes.parquet", columns=["deal_id", "outcome3", "label_adverse"]).set_index("deal_id").reindex(deals["deal_id"]).reset_index()
    import pickle
    core = pickle.load(open(I / "duration.pkl", "rb"))["pred"].set_index("deal_id").reindex(deals["deal_id"])["core"].fillna(False).to_numpy(bool)
    metrics = json.loads((C.P1_ROOT / "results" / "metrics.json").read_text())
    final = metrics["final_models"]["overall"]
    preds = pd.read_parquet(I / "predictions.parquet").set_index("deal_id").reindex(deals["deal_id"]).reset_index()
    oof = preds[f"oof__primary__full__{final}"].to_numpy(float)
    pred = preds[f"pred__primary__full__{final}"].to_numpy(float)

    year = deals["year"].to_numpy(int)
    pm = pf["p_mkt"].to_numpy(float)
    sp = pf["spread"].clip(-0.2, 0.6).to_numpy(float)
    y = oc["label_adverse"].fillna(0).to_numpy(int)
    ok = pf["backtest_ok"].fillna(False).to_numpy(bool) & core & np.isfinite(pm)
    cash = pf["cash_deal"].fillna(False).to_numpy(bool)
    tr = ok & cash & (year <= 2018) & np.isfinite(oof)
    te = ok & cash & (year >= 2019) & np.isfinite(pred)
    Z = np.column_stack([pm, sp])
    m = LogisticRegression(C=1.0, max_iter=2000).fit(Z[tr], y[tr])
    p_te = m.predict_proba(Z[te])[:, 1]
    auc_mkt, auc_pm = roc_auc_score(y[te], p_te), roc_auc_score(y[te], pm[te])

    # ranking-test sample (P1 expected_return.py `priced`, 2013-2025)
    cls = oc["outcome3"].to_numpy(object)
    ret, hold, spr = pf["ret"].to_numpy(float), pf["hold_days"].to_numpy(float), pf["spread"].to_numpy(float)
    rs = ok & cash & (year >= 2013) & (year <= 2025) & np.isfinite(ret) & np.isfinite(hold)
    adv, top, clo = rs & (cls == "adverse_break"), rs & (cls == "topped"), rs & (cls == "closed")
    n = int(rs.sum())
    out = {
        "about": "Aggregates exported from Project 1 (MIT 15.071, merger-arb) by scripts/export_p1_constants.py. Computed locally "
                 "from licensed data (Capital IQ, CRSP); only these aggregates are stored. Returns are per deal, before costs.",
        "break_model": {
            "name": "P1 day-1 market logistic (src/day1_signals.py, one_origin: 'mkt')",
            "formula": "P(adverse break) = 1 / (1 + exp(-(intercept + c_p_mkt * p_mkt + c_spread * clip(spread, -0.2, 0.6))))",
            "intercept": float(m.intercept_[0]), "c_p_mkt": float(m.coef_[0][0]), "c_spread": float(m.coef_[0][1]),
            "spread_clip": [-0.2, 0.6],
            "inputs": {"p_mkt": "(offer value - price) / (offer value - unaffected price), clipped to [0, 1]",
                       "spread": "offer value / price - 1"},
            "trained_on": f"priced all-cash core deals announced 2001-2018 with an announcement-date score: {int(tr.sum())} deals, "
                          f"{int(y[tr].sum())} adverse breaks",
            "check_test_2019_2025": {"deals": int(te.sum()), "adverse_breaks": int(y[te].sum()), "auc_this_model": round(auc_mkt, 3),
                                     "auc_p_mkt_alone": round(auc_pm, 3), "p1_published_auc_market_logistic": 0.644,
                                     "p1_published_auc_p_mkt": 0.643},
        },
        "ranking_sample": {"description": "P1 ranking-test sample: priced all-cash core deals announced 2013-2025", "deals": n,
                           "closed": int(clo.sum()), "adverse_breaks": int(adv.sum()), "topped": int(top.sum())},
        "p_topped": round(float(top.sum() / n), 6),
        "p_adverse_break_historical": round(float(adv.sum() / n), 6),
        "loss_if_break": round(float(-ret[adv].mean()), 6),
        "return_if_topped_mean": round(float(ret[top].mean()), 6),
        "topping_bump": round(float(np.mean(ret[top] - spr[top])), 6),
        "days_to_break_mean": round(float(hold[adv].mean()), 1),
        "days_to_topping_mean": round(float(hold[top].mean()), 1),
        "days_held_closed_median": round(float(np.median(hold[clo])), 1),
        "day1_spread_closed_median": round(float(np.median(spr[clo])), 6),
        "median_days_by_structure": med_by_structure(),
        "published_checks": {"deals": 1205, "adverse_breaks": 38, "topped": 17, "loss_if_break": 0.3121, "return_if_topped_mean": 0.1461,
                             "day1_spread_closed_median": 0.0120},
    }
    C.MODELS.mkdir(exist_ok=True)
    (C.MODELS / "p1_constants.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "about"}, indent=1))


if __name__ == "__main__":
    main()
