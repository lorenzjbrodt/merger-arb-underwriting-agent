"""Command line: underwrite one deal.

    python -m mua.run --ticker XYZ --version v3
    python -m mua.run --cik 712515 --date 2025-09-29 --versions v0,v1,v2,v3 --as-of 2025-09-30 --assume-spread 0.012 --record
    python -m mua.run --replay EA            # recorded run, no key or network needed

Without a key (PARLEY_API_KEY / ANTHROPIC_API_KEY) the CLI falls back to a recorded run for the same deal.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import llm
from . import pipeline as P


def _summary(r: dict) -> str:
    L = [f"\n{r['deal']['company']} (CIK {int(r['deal']['cik'])}), announced {r['deal']['announce_date']}, as of {r['as_of']}"]
    L.append("version   pass  fail  not stated   calls   tokens in   tokens out      cost   seconds")
    for v, e in r["versions"].items():
        s, u = e["verify"]["summary"], e["usage"]
        L.append(f"{v:8s} {s['pass']:5d} {s['fail']:5d} {s['not_stated']:11d} {u['llm_calls']:7d} {u['input_tokens']:11,d} "
                 f"{u['output_tokens']:12,d}  ${u['cost_usd']:.4f} {u['llm_seconds']:9.1f}")
    rt = r["returns"]
    if rt.get("spread") is not None:
        L.append(f"spread {rt['spread']:.2%}  P(break) {rt['p_break']:.1%}  expected annualized return "
                 f"{rt.get('expected_annualized_return', float('nan')):.1%}  break-even P(break) {rt.get('break_even_p_break', float('nan')):.1%}")
    if "memo" in r:
        L.append(f"memo: {r['memo']['gate']}  (data/runs/{r['slug']}/memo.md)")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Merger arbitrage underwriting agent")
    ap.add_argument("--ticker")
    ap.add_argument("--cik")
    ap.add_argument("--date", help="announcement date YYYY-MM-DD (optional)")
    ap.add_argument("--version", default="v3", choices=["v0", "v1", "v2", "v3"], help="extraction version used for the memo")
    ap.add_argument("--versions", help="comma-separated versions to run (default: --version only)")
    ap.add_argument("--price", type=float, help="current target share price (else a free quote source)")
    ap.add_argument("--as-of", help="value the deal as of this date (historical close)")
    ap.add_argument("--assume-spread", type=float, help="if no quote exists, an illustrative price at this spread (e.g. 0.012)")
    ap.add_argument("--no-memo", action="store_true")
    ap.add_argument("--record", action="store_true", help="save the run under replays/ for the app's replay mode")
    ap.add_argument("--replay", help="print a recorded run (ticker, CIK or slug)")
    ap.add_argument("--json", action="store_true", help="print the run record as JSON")
    a = ap.parse_args(argv)
    if a.replay or not llm.has_key():
        q = a.replay or a.ticker or a.cik
        r = P.load_replay(q) if q else None
        if r is None:
            print("No API key and no recorded run for this deal. Recorded runs: " +
                  ", ".join(f"{x['slug']}" for x in P.list_replays()), file=sys.stderr)
            return 2
        print("(recorded run: no key or replay requested)")
    else:
        if not (a.ticker or a.cik):
            ap.error("--ticker or --cik is required")
        versions = tuple(a.versions.split(",")) if a.versions else (a.version,)
        if a.version not in versions:
            versions = versions + (a.version,)
        r = P.run(cik=a.cik, ticker=a.ticker, announce_date=a.date, versions=versions, memo_version=a.version, price=a.price,
                  as_of=a.as_of, assume_spread=a.assume_spread, write_memo=not a.no_memo, record=a.record)
    print(json.dumps(r, indent=1, default=str) if a.json else _summary(r))
    if "memo" in r and not a.json:
        print("\n" + r["memo"]["markdown"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
