"""Tables for results/prototype_runs.md from the recorded runs in replays/ (the hand-written failure analysis
lives in results/prototype_failures.md and is appended).

    python scripts/prototype_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua.extract import VERSIONS  # noqa: E402


def main() -> None:
    runs = [json.loads(p.read_text()) for p in sorted((ROOT / "replays").glob("*.json"))]
    L = ["# Recorded runs: three closed demo deals and one live pending deal, four versions each", "",
         "Each deal was run through every extraction version on the same documents (the announcement 8-K's merger agreement and "
         "press release from SEC EDGAR), then the v3 terms went through the timing tool, the return calculator and the memo writer. "
         "The three closed deals (EA, Cidara, Kenvue) are valued as of the first trading day after the announcement; their targets "
         "are delisted, so the target price is an illustrative one at P1's median day-1 spread (1.20%), labelled as such in the memo. "
         "PTC (pending, run live on 2026-11-25) is valued at its last market close from the live quote path. Recorded runs: `replays/`; memos: "
         "`results/memos/`. Extraction model claude-haiku-5-5 (effort low), memo claude-sonnet-5-5 (effort low).", "",
         "**Found** = fields with a value; **verified** = values whose quote the verifier found verbatim in the cited section with every "
         "number of the value in it; **not stated** = abstentions; **not returned** = no usable answer (e.g. no JSON). 26 fields in all. "
         "Tokens include prompt-cache reads.", ""]
    tot = {}
    for r in runs:
        d = r["deal"]
        cl = d.get("closing") or {}
        L += [f"## {d['company']} ({d.get('ticker')}), announced {d['announce_date']}", "",
              f"Agreement `{d['agreement']['filename']}` ({d['passages']} passages after chunking). "
              + (f"EDGAR shows the deal closed on {cl['date']}" if cl.get("date") else "Still pending on EDGAR on " + r["as_of"])
              + f"; the timing tool forecast {r['timing']['date']} ({r['timing']['days']:.0f} days, 80% interval "
              f"{r['timing'].get('lo_date')} to {r['timing'].get('hi_date')}). Target price {r['market'].get('price') and round(r['market']['price'], 2)} "
              f"({r['market'].get('price_source')}); pipeline {r.get('pipeline_version', '1.1')}. Memo gate: **{r['memo']['gate']}**.", "",
              "| Version | Found | Verified | Failed | Not stated | Not returned | Verifier pass rate | LLM calls | Tokens in | Tokens out | Cost | LLM seconds |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for v, e in r["versions"].items():
            s, u = e["verify"]["summary"], e["usage"]
            L.append(f"| {v} {VERSIONS[v].split(' (')[0].lower()} | {s['given']} | {s['pass']} | {s['fail']} | {s['not_stated']} | "
                     f"{s.get('missing', 0)} | {'n/a' if s['pass_rate'] is None else format(s['pass_rate'], '.0%')} | {u['llm_calls']} | {u['input_tokens']:,} | "
                     f"{u['output_tokens']:,} | ${u['cost_usd']:.4f} | {u['llm_seconds']:.0f} |")
            t = tot.setdefault(v, [0, 0, 0, 0, 0.0, 0.0])
            t[0] += s["given"]; t[1] += s["pass"]; t[2] += s["not_stated"]; t[3] += u["input_tokens"]; t[4] += u["cost_usd"]; t[5] += u["llm_seconds"]
        m = r["memo"]
        L += [f"| memo (claude-sonnet-5-5) | | | | | | | {len(m['calls'])} | {sum(c['input_tokens'] + c.get('cache_read_input_tokens', 0) + c.get('cache_creation_input_tokens', 0) for c in m['calls']):,} | "
              f"{sum(c['output_tokens'] for c in m['calls']):,} | ${m['cost_usd']:.4f} | {m['seconds']:.0f} |", ""]
    L += ["## All recorded deals", "", "| Version | Found | Verified | Pass rate | Not stated | Cost | LLM seconds |", "|---|---:|---:|---:|---:|---:|---:|"]
    for v, t in tot.items():
        L.append(f"| {v} | {t[0]} | {t[1]} | {t[1] / t[0]:.0%} | {t[2]} | ${t[4]:.4f} | {t[5]:.0f} |" if t[0] else f"| {v} | 0 | 0 | n/a | {t[2]} | ${t[4]:.4f} | {t[5]:.0f} |")
    fail = ROOT / "results" / "prototype_failures.md"
    if fail.exists():
        L += ["", fail.read_text()]
    (ROOT / "results" / "prototype_runs.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
