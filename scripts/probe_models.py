"""Which models answer through Parley, and does tool use work? Tiny calls, logged to the budget ledger.

    python scripts/probe_models.py            -> results/parley_probe.json (and a table on stdout)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mua import config as C  # noqa: E402
from mua import llm  # noqa: E402

MODELS = ["claude-haiku-5-5", "claude-haiku-4-5", "claude-sonnet-5-5"]
TOOL = {"name": "get_offer_price", "description": "Return the per-share offer price for a deal id.",
        "input_schema": {"type": "object", "properties": {"deal_id": {"type": "string"}}, "required": ["deal_id"]}}


def probe(model: str) -> dict:
    out = {"model": model}
    try:
        r = llm.call(model, [{"role": "user", "content": "Reply with the single word: ok"}], max_tokens=300,
                     effort="low", tag="probe:text")
        out["text"] = {"ok": True, "reply": r.text.strip()[:40], **r.summary()}
    except Exception as e:  # noqa: BLE001 - reported
        out["text"] = {"ok": False, "error": str(e)[:300]}
        return out
    try:
        msgs = [{"role": "user", "content": "What is the offer price for deal D1? Use the tool, then answer in one line."}]
        r1 = llm.call(model, msgs, tools=[TOOL], max_tokens=800, effort="low", tag="probe:tool")
        tu = r1.tool_uses
        res = {"ok": bool(tu), "stop_reason": r1.stop_reason, "first": r1.summary()}
        if tu:
            msgs2 = msgs + [llm.assistant_turn(r1), {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tu[0]["id"], "content": "56.50"}]}]
            r2 = llm.call(model, msgs2, tools=[TOOL], max_tokens=800, effort="low", tag="probe:tool")
            res.update(round_trip=("56.5" in r2.text), answer=r2.text.strip()[:80], second=r2.summary())
        out["tool_use"] = res
    except Exception as e:  # noqa: BLE001
        out["tool_use"] = {"ok": False, "error": str(e)[:300]}
    return out


def probe_caching(model: str) -> dict:
    """Same ~4K-token prefix twice with top-level automatic caching: does the second read the cache?"""
    filler = ("Section 8.3 Termination Fee. In the event that this Agreement is terminated, the Company shall pay "
              "to Parent the Company Termination Fee by wire transfer of immediately available funds. ") * 120
    res = {}
    try:
        for i in (1, 2):
            r = llm.call(model, [{"role": "user", "content": filler + f"\nQuestion {i}: who pays? One word."}], max_tokens=200,
                         effort="low", tag="probe:cache", extra={"cache_control": {"type": "ephemeral"}}, use_cache=False)
            res[f"call{i}"] = r.summary()
        res["ok"] = res["call2"]["cache_read_input_tokens"] > 0
    except Exception as e:  # noqa: BLE001
        res = {"ok": False, "error": str(e)[:300]}
    return res


def main() -> None:
    results = {"base_url": C.PARLEY_URL, "models": [probe(m) for m in MODELS]}
    working = [p["model"] for p in results["models"] if p.get("text", {}).get("ok")]
    cheap = next((m for m in ("claude-haiku-5-5", "claude-haiku-4-5") if m in working), None)
    if cheap:
        results["prompt_caching"] = {"model": cheap, **probe_caching(cheap)}
    results["spent_usd_total"] = round(llm.spent(), 6)
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "parley_probe.json").write_text(json.dumps(results, indent=2))
    for p in results["models"]:
        t, u = p.get("text", {}), p.get("tool_use", {})
        print(f"{p['model']:20s} text={'ok' if t.get('ok') else 'FAIL'} tool_use={'ok' if u.get('ok') else 'FAIL'} "
              f"round_trip={u.get('round_trip')} {t.get('error', '') or u.get('error', '')}")
    print("prompt caching:", results.get("prompt_caching"))
    print(f"ledger total ${results['spent_usd_total']:.5f}")


if __name__ == "__main__":
    main()
