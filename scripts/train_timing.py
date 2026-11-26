"""Train and evaluate the timing tool on Project 1's deals, locally; train the synthetic stand-in.

Real model (licensed inputs, never committed):
  rows      P1's completed core deals; train = announced 2001-2018 (3,148), test = 2019-2025 (1,026), as in P1
  features  only what the agent can obtain at announcement from public sources (mua.timing.FEATURES): the terms
            P1's LLM read from EDGAR, the stated expected closing, structure, consideration, deal size, industry, FRED
  model     LightGBM on log days; leaves x trees chosen by time-ordered CV inside 2015-2018; 80% interval from
            quantile models fitted on 2001-2015 and conformal-calibrated on 2016-2018 (P1's recipe)
  outputs   models/local/timing_real*.txt (git-ignored); results/timing_eval.md and .json (aggregates only)
Stand-in: the same feature list on P1's synthetic sample (made-up rows) -> models/timing_standin*.txt (committed).

    python scripts/train_timing.py
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua import config as C  # noqa: E402
from mua.market import fred_features_bulk  # noqa: E402
from mua.timing import FEATURES, sectors  # noqa: E402

I = C.P1_ROOT / "data" / "interim"
PARAMS = dict(objective="regression", learning_rate=0.03, min_child_samples=25, subsample=0.8, subsample_freq=1,
              colsample_bytree=0.5, reg_lambda=5.0, verbose=-1, n_jobs=4, random_state=0)
GRID = [(l, t) for l in (6, 12, 24) for t in (200, 400, 800)]


def consideration(d: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    cp, spct = d["cash_pct"].to_numpy(float), d["stock_pct"].to_numpy(float)
    cons = d["consideration"].fillna("").astype(str)
    stock = (spct == 100) | ((cons == "Common Equity").to_numpy() & np.isnan(spct))
    mixed = ((cp > 0) & (cp < 100) & (spct > 0)) | cons.str.contains("Combinations|Cash; Common Equity|Elections").to_numpy()
    known = np.isfinite(cp) | np.isfinite(spct) | (cons != "").to_numpy()
    return np.where(known, stock & ~mixed, np.nan).astype(float), np.where(known, mixed, np.nan).astype(float)


def build_real() -> pd.DataFrame:
    P = pickle.load(open(I / "duration.pkl", "rb"))["pred"]
    d = pd.read_parquet(I / "deals.parquet", columns=["deal_id", "announced_date", "cash_pct", "stock_pct", "consideration"])
    L = pd.read_parquet(I / "llm_terms.parquet")
    G = pd.read_parquet(I / "closing_guidance.parquet", columns=["deal_id", "guide_days", "guide_lo_days", "guide_hi_days"])
    DP = pd.read_parquet(I / "duration_product.parquet", columns=["deal_id", "split__mu", "split__lo", "split__hi"])
    X = P[["deal_id", "year", "core", "closed", "days", "tender", "deal_value", "sic", "split__full__median_structure", "split__full__final"]]
    X = X.merge(d, on="deal_id", how="left").merge(L, on="deal_id", how="left").merge(G.drop(columns=["guide_days"]), on="deal_id", how="left")
    X = X.merge(DP, on="deal_id", how="left")
    X["guide_days"] = P["guide_days"].to_numpy()
    F = pd.DataFrame(index=X.index)
    F["tender"] = X["tender"].astype(float)
    F["cons_stock"], F["cons_mixed"] = consideration(X)
    F["log_value"] = np.log(X["deal_value"].where(X["deal_value"] > 0))
    S = pd.DataFrame([sectors(s) for s in X["sic"]], index=X.index)
    F = pd.concat([F, S], axis=1)
    m = {"reg_hsr": "llm_reg_hsr", "reg_foreign": "llm_reg_foreign_antitrust", "reg_cfius": "llm_reg_cfius", "reg_fcc": "llm_reg_fcc",
         "reg_bank": "llm_reg_banking", "reg_insurance": "llm_reg_insurance", "reg_utility": "llm_reg_ferc_or_state_utility",
         "financing_condition": "llm_financing_condition", "target_vote": "llm_target_shareholder_vote_required",
         "acquirer_vote": "llm_acquirer_shareholder_vote_required", "outside_months": "llm_outside_date_months"}
    for k, src in m.items():
        F[k] = X[src].astype(float)
    has_text = X["llm_reg_hsr"].notna()
    for k, src in (("go_shop", "llm_go_shop"), ("cvr", "llm_cvr"), ("collar", "llm_collar")):
        F[k] = np.where(has_text, X[src].fillna(0).astype(float), np.nan)        # "not stated" = none, as the agent reads it
    F["fee_target_pct"] = X["llm_target_termination_fee_usd_m"] / X["deal_value"]
    F["fee_reverse_pct"] = X["llm_reverse_termination_fee_usd_m"] / X["deal_value"]
    for k in ("guide_days", "guide_lo_days", "guide_hi_days"):
        F[k] = X[k].astype(float)
    F = pd.concat([F, fred_features_bulk(pd.to_datetime(X["announced_date"]))], axis=1)
    F = F[FEATURES]
    meta = X[["deal_id", "year", "core", "closed", "days", "split__full__median_structure", "split__full__final", "split__mu", "split__lo",
              "split__hi", "guide_days"]].rename(columns={"guide_days": "stated_days"})
    return pd.concat([meta.reset_index(drop=True), F.reset_index(drop=True).add_prefix("f_")], axis=1)


def fit(A, y, leaves, trees, objective="regression", alpha=None, seed=0):
    from lightgbm import LGBMRegressor
    p = {**PARAMS, "objective": objective, "num_leaves": leaves, "n_estimators": trees, "random_state": seed}
    if alpha is not None:
        p["alpha"] = alpha
    return LGBMRegressor(**p).fit(A, y)


def mae(days, pred_log):
    return float(np.mean(np.abs(np.exp(pred_log) - days)))


def boot_diff(days, a, b, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    ea, eb = np.abs(np.exp(a) - days), np.abs(np.exp(b) - days)
    d = [float(np.mean(ea[ix] - eb[ix])) for ix in (rng.integers(0, len(days), len(days)) for _ in range(n))]
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def train_real() -> dict:
    D = build_real()
    cols = [f"f_{k}" for k in FEATURES]
    done = D["core"].fillna(False) & D["closed"].fillna(False) & np.isfinite(D["days"])
    tr, te = done & (D["year"] <= 2018), done & (D["year"] >= 2019)
    A, y = D.loc[tr, cols].to_numpy(float), np.log(np.clip(D.loc[tr, "days"].to_numpy(float), 1, None))
    yr = D.loc[tr, "year"].to_numpy(int)
    cv = {}
    for g in GRID:
        errs = []
        for v in (2015, 2016, 2017, 2018):
            a, b = yr <= v - 1, yr == v
            errs.append(float(np.mean(np.abs(fit(A[a], y[a], *g).predict(A[b]) - y[b]))))
        cv[g] = float(np.mean(errs))
    best = min(cv, key=cv.get)
    model = fit(A, y, *best)
    proper, calib = yr <= 2015, yr >= 2016
    q10, q90 = fit(A[proper], y[proper], *best, "quantile", 0.1), fit(A[proper], y[proper], *best, "quantile", 0.9)
    sc = np.maximum(q10.predict(A[calib]) - y[calib], y[calib] - q90.predict(A[calib]))
    n = len(sc)
    Q = float(np.quantile(sc, min(1.0, np.ceil((n + 1) * 0.8) / n), method="higher"))
    C.MODELS_LOCAL.mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(C.MODELS_LOCAL / "timing_real.txt"))
    q10.booster_.save_model(str(C.MODELS_LOCAL / "timing_real_q10.txt"))
    q90.booster_.save_model(str(C.MODELS_LOCAL / "timing_real_q90.txt"))
    meta = {"kind": "real", "label": "trained on P1 deals 2001-2018 (local, licensed inputs)", "features": FEATURES,
            "num_leaves": best[0], "n_estimators": best[1], "conformal_q": Q, "train_deals": int(tr.sum())}
    (C.MODELS_LOCAL / "timing_real.json").write_text(json.dumps(meta, indent=1))

    T = D[te]
    At = T[cols].to_numpy(float)
    days = T["days"].to_numpy(float)
    ours = model.predict(At)
    lo, hi = q10.predict(At) - Q, q90.predict(At) + Q
    ly = np.log(days)
    res = {"test_deals": int(te.sum()), "train_deals": int(tr.sum()), "chosen": {"num_leaves": best[0], "n_estimators": best[1]},
           "cv_mae_log": {f"{k[0]}x{k[1]}": round(v, 4) for k, v in cv.items()}, "conformal_q": round(Q, 4),
           "mae_days": {"this_model": mae(days, ours), "p1_final_model": mae(days, T["split__full__final"].to_numpy(float)),
                        "p1_product_model": mae(days, T["split__mu"].to_numpy(float)),
                        "median_by_deal_type": mae(days, T["split__full__median_structure"].to_numpy(float))},
           "median_abs_error_days": float(np.median(np.abs(np.exp(ours) - days))),
           "within_30_days": float(np.mean(np.abs(np.exp(ours) - days) <= 30)),
           "r2_log": float(1 - np.sum((ly - ours) ** 2) / np.sum((ly - ly.mean()) ** 2)),
           "interval80": {"coverage": float(np.mean((ly >= lo) & (ly <= hi))), "below": float(np.mean(ly < lo)), "above": float(np.mean(ly > hi)),
                          "median_width_days": float(np.median(np.exp(hi) - np.exp(lo)))},
           "diff_vs_p1_product_ci95": boot_diff(days, ours, T["split__mu"].to_numpy(float)),
           "diff_vs_median_by_type_ci95": boot_diff(days, ours, T["split__full__median_structure"].to_numpy(float))}
    g = np.isfinite(T["stated_days"].to_numpy(float)) & (T["stated_days"].to_numpy(float) > 0)
    sd = np.log(T["stated_days"].to_numpy(float)[g])
    res["with_stated_closing"] = {"deals": int(g.sum()), "mae_this_model": mae(days[g], ours[g]), "mae_stated_date": mae(days[g], sd),
                                  "mae_p1_product_model": mae(days[g], T["split__mu"].to_numpy(float)[g]),
                                  "diff_vs_stated_ci95": boot_diff(days[g], ours[g], sd)}
    imp = sorted(zip(FEATURES, model.booster_.feature_importance("gain")), key=lambda kv: -kv[1])
    res["top_features_by_gain"] = [k for k, _ in imp[:10]]
    return res


def train_standin() -> dict:
    S = pd.read_parquet(I / "deals_synthetic.parquet")
    S = S[(S["label"] == 0) & S["closed_date"].notna()].copy()
    days = (pd.to_datetime(S["closed_date"]) - pd.to_datetime(S["announced_date"])).dt.days.clip(lower=1).to_numpy(float)
    F = pd.DataFrame(index=S.index)
    F["cons_stock"], F["cons_mixed"] = consideration(S)
    F["log_value"] = np.log(S["deal_value"].where(S["deal_value"] > 0))
    F = pd.concat([F, pd.DataFrame([sectors(s) for s in S["sic"]], index=S.index), fred_features_bulk(pd.to_datetime(S["announced_date"]))], axis=1)
    for k in FEATURES:
        if k not in F:
            F[k] = np.nan
    A, y = F[FEATURES].to_numpy(float), np.log(days)
    m = fit(A, y, 6, 200)
    q10, q90 = fit(A, y, 6, 200, "quantile", 0.1), fit(A, y, 6, 200, "quantile", 0.9)
    m.booster_.save_model(str(C.MODELS / "timing_standin.txt"))
    q10.booster_.save_model(str(C.MODELS / "timing_standin_q10.txt"))
    q90.booster_.save_model(str(C.MODELS / "timing_standin_q90.txt"))
    meta = {"kind": "standin", "label": "STAND-IN trained on P1's synthetic sample (made-up deals): forecasts are not meaningful",
            "features": FEATURES, "num_leaves": 6, "n_estimators": 200, "conformal_q": 0.0, "train_deals": int(len(S))}
    (C.MODELS / "timing_standin.json").write_text(json.dumps(meta, indent=1) + "\n")
    return {"standin_rows": int(len(S))}


def report(r: dict, s: dict) -> None:
    m, w = r["mae_days"], r["with_stated_closing"]
    L = ["# Timing tool: evaluation on Project 1's test period", "",
         "Time to closing for completed core deals, trained on deals announced 2001-2018 and tested on 2019-2025 exactly as in Project 1 "
         f"({r['train_deals']:,} / {r['test_deals']:,} completed deals). Inputs: only what the agent can obtain at announcement from public "
         "sources (the terms P1's LLM read from EDGAR, the stated expected closing, structure, consideration, deal size, industry, FRED market "
         "context; no Capital IQ financials). Prediction in days = exp(predicted log days). Computed locally from licensed data; only these "
         "aggregates are stored. Script: `scripts/train_timing.py`.", "",
         "| Forecast (same 1,026 deals) | MAE, days |", "|---|---:|",
         f"| This timing tool (public inputs) | **{m['this_model']:.2f}** |",
         f"| P1 final product model (also uses Capital IQ / Compustat features) | {m['p1_product_model']:.2f} (published 47.10) |",
         f"| P1 final model without the stated date | {m['p1_final_model']:.2f} |",
         f"| Median by deal type (tender offer / merger) | {m['median_by_deal_type']:.2f} (published 63.52) |", "",
         f"Difference to P1's product model: {m['this_model'] - m['p1_product_model']:+.2f} days, 95% bootstrap interval over deals "
         f"[{r['diff_vs_p1_product_ci95'][0]:+.2f}, {r['diff_vs_p1_product_ci95'][1]:+.2f}]. Against the median by deal type: "
         f"{m['this_model'] - m['median_by_deal_type']:+.2f} [{r['diff_vs_median_by_type_ci95'][0]:+.2f}, {r['diff_vs_median_by_type_ci95'][1]:+.2f}].", "",
         f"**Deals with a stated expected closing** ({w['deals']:,}): this tool {w['mae_this_model']:.2f} days, the parties' stated date "
         f"{w['mae_stated_date']:.2f}, P1's product model {w['mae_p1_product_model']:.2f}; this tool minus the stated date "
         f"{w['mae_this_model'] - w['mae_stated_date']:+.2f} [{w['diff_vs_stated_ci95'][0]:+.2f}, {w['diff_vs_stated_ci95'][1]:+.2f}].", "",
         f"Median absolute error {r['median_abs_error_days']:.1f} days; {r['within_30_days']:.0%} of deals within 30 days; R2 on log days {r['r2_log']:.3f}. "
         f"80% interval (conformal): covers {r['interval80']['coverage']:.0%} of test deals ({r['interval80']['below']:.0%} closed faster, "
         f"{r['interval80']['above']:.0%} slower), median width {r['interval80']['median_width_days']:.0f} days.", "",
         f"Model: LightGBM, {r['chosen']['num_leaves']} leaves x {r['chosen']['n_estimators']} trees, chosen by time-ordered CV on 2015-2018. "
         f"Most important inputs (gain): {', '.join(r['top_features_by_gain'])}.", "",
         f"The public repo ships a stand-in with the same inputs trained on P1's synthetic sample ({s['standin_rows']} made-up deals); "
         "its forecasts are not meaningful, and the app says which model is loaded.", ""]
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "timing_eval.md").write_text("\n".join(L))
    (C.RESULTS / "timing_eval.json").write_text(json.dumps({**r, **s}, indent=1) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    s = train_standin()
    r = train_real()
    report(r, s)
