"""Deal Underwriting Agent: the PM's view on the left, behind the scenes on the right.

    streamlit run app/app.py
Live mode needs PARLEY_API_KEY (or ANTHROPIC_API_KEY). Without a key or network, Replay mode shows recorded runs
from replays/ (labelled as recorded), so the page always works.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mua import config as C  # noqa: E402
from mua import llm, timing  # noqa: E402
from mua import pipeline as P  # noqa: E402
from mua.extract import VERSIONS  # noqa: E402

st.set_page_config(page_title="Deal Underwriting Agent", page_icon="📑", layout="wide")
st.markdown("<style>.block-container{padding-top:3.6rem} div[data-testid='stMetricValue']{font-size:1.25rem}</style>",
            unsafe_allow_html=True)

has_key = llm.has_key()
tm = timing.load()
replays = P.list_replays()

top = st.columns([5, 2])
with top[0]:
    st.title("Deal Underwriting Agent")
    st.caption("Merger arbitrage: from the SEC filings of a newly announced deal to a one-page investment-committee memo.")
with top[1]:
    replay_mode = st.toggle("Replay recorded runs", value=not has_key, disabled=not has_key,
                            help="Recorded runs need no key and no network (Demo Day fallback).")
    st.caption(("🔑 Parley key found" if has_key else "No API key: replay mode") +
               f" · timing model: {'real (P1 data, local)' if tm.kind == 'real' else 'synthetic stand-in'}"
               f" · LLM spend so far ${llm.spent():.2f} of ${C.BUDGET_USD:.2f}")

left, right = st.columns([3, 2], gap="large")

# ------------------------------------------------------------------ PM view
with left:
    st.subheader("Portfolio manager")
    if replay_mode:
        if not replays:
            st.warning("No recorded runs in replays/.")
            st.stop()
        labels = {f"{r['company']} ({r['ticker'] or 'CIK ' + str(int(r['cik']))}), announced {r['announce_date']}": r for r in replays}
        keys = list(labels)
        default_file = C.REPLAYS / "default.txt"                     # the Demo Day deal opens first
        default_slug = default_file.read_text().strip() if default_file.exists() else ""
        pick = st.selectbox("Recorded deal", keys, index=next((i for i, k in enumerate(keys) if labels[k]["slug"] == default_slug), 0))
        if st.session_state.get("run_key") != pick:
            st.session_state["run"] = json.loads(labels[pick]["path"].read_text())
            st.session_state["run_key"] = pick
            st.session_state["recorded"] = True
    else:
        with st.form("deal"):
            c1, c2, c3 = st.columns([2, 2, 2])
            ident = c1.text_input("Target ticker or CIK", placeholder="e.g. EA or 712515")
            ann = c2.text_input("Announcement date (optional)", placeholder="YYYY-MM-DD")
            px = c3.number_input("Current target price (optional)", min_value=0.0, value=0.0, step=0.01, format="%.2f")
            c4, c5, c6 = st.columns([2, 2, 2])
            versions = c4.multiselect("Extraction versions to run", list(VERSIONS), default=["v3"])
            as_of = c5.text_input("Value as of (optional)", placeholder="YYYY-MM-DD; default today")
            assume = c6.checkbox("If no quote: illustrative price at P1's median day-1 spread (1.20%)", value=False)
            go = st.form_submit_button("Underwrite", type="primary")
        if go:
            if not ident.strip():
                st.error("Enter a ticker or a CIK.")
            else:
                kw = {"cik": ident.strip()} if ident.strip().isdigit() else {"ticker": ident.strip()}
                with st.status("Running the agent…", expanded=True) as box:
                    try:
                        r = P.run(**kw, announce_date=ann.strip() or None, versions=tuple(versions or ["v3"]),
                                  memo_version=(versions or ["v3"])[-1], price=px or None, as_of=as_of.strip() or None,
                                  assume_spread=0.01197 if assume else None, log=lambda m: box.write(m))
                        st.session_state["run"], st.session_state["recorded"] = r, False
                        box.update(label="Done", state="complete")
                    except Exception as e:  # noqa: BLE001 - shown to the PM
                        box.update(label="Failed", state="error")
                        st.error(f"{type(e).__name__}: {e}")
                        hit = P.load_replay(ident)
                        if hit:
                            st.info("A recorded run exists for this deal; switch on replay mode to see it.")
    run = st.session_state.get("run")
    if run:
        if st.session_state.get("recorded"):
            st.info(f"Recorded run from {run['created'][:10]} (models and prompts of that run). No API call is made.")
        memo = run.get("memo")
        if memo:
            st.markdown(memo["markdown"])
            d1, d2 = st.columns(2)
            d1.download_button("Memo (Markdown)", memo["markdown"], file_name=f"{run['slug']}_memo.md")
            d2.download_button("Memo + facts (JSON)", json.dumps({"facts": memo["facts"], "prose": memo["prose"], "gate": memo["gate"]}, indent=1),
                               file_name=f"{run['slug']}_memo.json")
        else:
            st.write("No memo in this run.")

# ------------------------------------------------------------------ behind the scenes
with right:
    st.subheader("Behind the scenes")
    run = st.session_state.get("run")
    if not run:
        st.caption("Run a deal (or pick a recorded one) to see the agent's work: the extraction version, its tool calls and the "
                   "sections it read, the verifier's verdict on every field, and tokens, seconds and cost.")
        st.stop()
    vs = list(run["versions"])
    v = st.radio("Version", vs, index=len(vs) - 1, horizontal=True, format_func=lambda x: f"{x}")
    e = run["versions"][v]
    st.caption(f"**{v}: {VERSIONS[v]}** · {e['model']} · effort {e.get('effort')}")
    s, u = e["verify"]["summary"], e["usage"]
    m = st.columns(4)
    m[0].metric("Verified", f"{s['pass']}/{s['given']}" if s["given"] else "0/0")
    m[1].metric("Not stated", s["not_stated"])
    m[2].metric("Tokens in / out", f"{u['input_tokens'] / 1000:.0f}k / {u['output_tokens'] / 1000:.1f}k")
    m[3].metric("Cost · seconds", f"${u['cost_usd']:.3f} · {u['llm_seconds']:.0f}s")
    if e.get("error"):
        st.error(e["error"])
    tabs = st.tabs(["Verifier", "Tool calls" if v == "v3" else ("Retrieved" if v == "v2" else "Prompt"), "Sections", "Numbers", "Calls"])
    with tabs[0]:
        mark = {"pass": "✅ pass", "fail": "❌ fail", "not stated": "· not stated"}
        rows = [{"field": n, "status": mark.get(r["status"], r["status"]),
                 "value": json.dumps(r["value"]) if isinstance(r["value"], (list, dict)) else (None if r["value"] is None else str(r["value"])),
                 "section": r["section_label"] or r["section"], "why": "; ".join(r["reasons"]), "quote": r["quote"]}
                for n, r in e["verify"]["fields"].items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, height=420)
    with tabs[1]:
        if v == "v3":
            for step in e.get("trace", []):
                k = step["step"]
                if k == "search":
                    st.markdown(f"🔎 **search** `{step['query']}` → " + ", ".join(f"`{h}`" for h in step["hits"]))
                elif k == "read":
                    st.markdown(f"📖 **read** `{step['id']}` {step.get('label', '')}")
                elif k == "submit":
                    st.markdown(f"📤 **submit #{step['n']}**: {step['pass']} pass, {len(step['fail'])} fail" +
                                (f" ({', '.join(step['fail'])})" if step["fail"] else ""))
                elif k == "verifier_feedback":
                    st.warning(step["text"])
                elif k == "note":
                    st.caption(step["text"])
        elif v == "v2":
            st.caption(f"One hybrid search per field (TF-IDF + bge-small embeddings, reciprocal rank fusion), top {3}. "
                       f"Method: {e.get('method')}.")
            rows = [{"field": f, "rank": i + 1, "passage": h["id"], "label": h["label"], "TF-IDF rank": h["rank_tfidf"], "embedding rank": h["rank_embedding"]}
                    for f, hits in (e.get("retrieved") or {}).items() for i, h in enumerate(hits)]
            st.dataframe(pd.DataFrame(rows), hide_index=True, height=420)
        else:
            st.write(f"Prompt size: {e.get('prompt_chars', 0):,} characters.")
            for n in e.get("notes", []):
                st.warning(n)
            if v == "v0":
                st.caption("v0 sees only the deal name. Whatever it returns comes from the model's memory: the verifier checks "
                           "its quotes against the real agreement.")
            for step in e.get("trace", []):
                if step.get("text"):
                    st.code(step["text"][:3000])
    with tabs[2]:
        secs = run.get("sections", {})
        cited = sorted({r["section_id"] for r in e["verify"]["fields"].values() if r.get("section_id")})
        pick = st.selectbox("Passage", cited or sorted(secs), format_func=lambda i: secs.get(i, {}).get("label", i))
        if pick and pick in secs:
            st.text_area("Text", secs[pick]["text"], height=360)
    with tabs[3]:
        rt, tmr, mk = run["returns"], run["timing"], run["market"]
        st.markdown(f"**Timing** ({tmr.get('model_label')}): {tmr.get('date')} ({tmr.get('days')} days); 80% interval "
                    f"{tmr.get('lo_date')} to {tmr.get('hi_date')}. Stated: {(run.get('stated_closing') or {}).get('text', 'not stated')}.")
        st.markdown(f"**Price**: {mk.get('price')} ({mk.get('price_source')}); offer value {rt.get('offer_value')} ({mk.get('offer_basis')}).")
        nums = {k: rt.get(k) for k in ("spread", "annualized_spread", "p_mkt", "p_break", "p_close", "expected_return", "expected_days",
                                       "expected_annualized_return", "break_even_p_break", "loss_if_break", "downside_price")}
        st.dataframe(pd.DataFrame([{"quantity": k, "value": x} for k, x in nums.items()]), hide_index=True)
        if run.get("closing"):
            pass
        cl = run["deal"].get("closing")
        if cl:
            st.caption(f"EDGAR shows the deal closed on {cl['date']} ({cl['evidence']}).")
    with tabs[4]:
        calls = e.get("calls", []) + (run.get("memo", {}).get("calls", []) if run.get("memo") else [])
        st.dataframe(pd.DataFrame(calls), hide_index=True, height=360)
        mm = run.get("memo") or {}
        st.caption(f"Memo: {mm.get('model')} · gate: {mm.get('gate')} · ${mm.get('cost_usd', 0):.4f} · {mm.get('seconds', 0):.0f}s")
        if mm.get("problems"):
            st.warning("Memo check: " + "; ".join(mm["problems"]))
