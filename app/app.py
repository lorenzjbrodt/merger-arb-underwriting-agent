"""Deal Underwriting Agent: the PM's view on the left, behind the scenes on the right.

    streamlit run app/app.py
Live mode needs PARLEY_API_KEY (or ANTHROPIC_API_KEY). Without a key or network, Replay mode shows recorded runs
from replays/ (labelled as recorded), so the page always works.
"""
from __future__ import annotations

import html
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
from mua import monitor as M  # noqa: E402
from mua import memo as memo_mod  # noqa: E402
from mua.extract import VERSIONS  # noqa: E402

st.set_page_config(page_title="Deal Underwriting Agent", page_icon="📑", layout="wide")
INK, BLUE, GREY, LINE = "#0c1f3c", "#1f5fc8", "#7a8699", "#e3e8f0"
st.markdown(f"""<style>
/* Streamlit chrome off: header, toolbar, deploy button, main menu, footer, running/status widgets */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stAppDeployButton"], .stDeployButton, #MainMenu, footer, [data-testid="stElementToolbar"] {{display:none !important}}
.block-container {{padding-top:1.6rem; padding-bottom:2rem}}
h1#deal-underwriting-agent, .st-key-head h1 {{font-size:30px; margin-bottom:0}}
.top-note {{color:{GREY}; font-size:13px; text-align:right; padding-top:14px; white-space:nowrap}}
div[data-testid="stMetricValue"] {{font-size:1.25rem}}
div[data-testid="stMetricLabel"] p {{color:{GREY}}}
/* PM memo */
.st-key-memo h1 {{font-size:26px; line-height:1.25; margin:18px 0 6px}}
.st-key-memo h2 {{font-size:20px; margin:22px 0 8px; padding:0}}
.st-key-memo table, .clean {{border-collapse:collapse; width:100%; font-size:14.5px}}
.st-key-memo th, .st-key-memo td, .clean th, .clean td {{border:1px solid {LINE}; padding:7px 12px; text-align:left; vertical-align:top}}
.st-key-memo th, .clean th {{background:#f4f6fa; font-weight:600}}
.st-key-memo td:first-child {{white-space:nowrap}}
.st-key-memo table:has(th:nth-child(4)) {{table-layout:fixed}}
.st-key-memo table:has(th:nth-child(4)) td:first-child {{white-space:normal}}
.st-key-memo table:has(th:nth-child(4)) th:nth-child(1) {{width:25%}}
.st-key-memo table:has(th:nth-child(4)) th:nth-child(2) {{width:29%}}
.st-key-memo table:has(th:nth-child(4)) th:nth-child(3) {{width:34%}}
.st-key-memo table:has(th:nth-child(4)) th:nth-child(4) {{width:12%; text-align:center; white-space:nowrap}}
.st-key-memo table:has(th:nth-child(4)) td:nth-child(4) {{text-align:center}}
[data-testid="stHeading"] h3 {{font-size:20px; padding-bottom:4px}}
.st-key-memo thead:has(th:first-child:empty):has(th:last-child:empty) {{display:none}}
.ok {{color:{BLUE}; font-weight:700}}
.ns, .blank {{color:{GREY}}}
.bad {{color:#b42318; font-weight:600}}
/* behind the scenes */
.clean {{font-size:13px; table-layout:fixed}}
.clean th, .clean td {{padding:6px 8px}}
.clean td:nth-child(2) {{white-space:nowrap}}
.steps {{list-style:none; padding:0; margin:0; font-size:13.5px}}
.steps li {{display:flex; gap:10px; padding:6px 2px; border-bottom:1px solid {LINE}; margin:0; line-height:1.4}}
.steps li b {{flex:0 0 58px; color:{INK}}}
.nw {{white-space:nowrap}}
.steps li .fb {{color:{GREY}}}
</style>""", unsafe_allow_html=True)

has_key = llm.has_key()
tm = timing.load()
replays = P.list_replays()

top = st.columns([3, 2])
with top[0]:
    st.title("Deal Underwriting Agent")
with top[1]:
    if has_key:   # live mode is possible: keep the switch; without a key the page is always a replay
        replay_mode = st.toggle("Replay recorded runs", value=False,
                                help="Recorded runs need no key and no network (Demo Day fallback).")
    else:
        replay_mode = True
    top_note = st.empty()   # filled once the deal is picked: the recorded run's date
st.caption("Merger arbitrage: from the SEC filings of a newly announced deal to a one-page investment-committee memo.")


def recorded_note(run: dict | None) -> None:
    if run and st.session_state.get("recorded"):
        d = date.fromisoformat(run["created"][:10])
        top_note.markdown(f"<div class='top-note'>Recorded run of {d:%B} {d.day}, {d.year}; no API call is made</div>",
                          unsafe_allow_html=True)
    elif has_key and not replay_mode:
        top_note.markdown("<div class='top-note'>Live mode: runs call the model</div>", unsafe_allow_html=True)


# Readable names for the behind-the-scenes panel (display only)
FIELD_NAME = {**memo_mod.NICE, "target_termination_fee_usd": "Fee if the target walks away",
              "reverse_termination_fee_usd": "Fee if the buyer walks away", "go_shop_reduced_fee_usd": "Reduced fee in the go-shop",
              "go_shop_days": "Go-shop period", "hsr_required": "HSR clearance needed", "cfius_required": "CFIUS review needed"}
QUANTITY = {"spread": "Spread", "annualized_spread": "Annualized spread", "p_mkt": "Market-implied break probability",
            "p_break": "Break probability (P1)", "p_close": "Closing probability", "expected_return": "Expected return",
            "expected_days": "Expected holding days", "expected_annualized_return": "Expected annualized return",
            "break_even_p_break": "Break-even break probability", "loss_if_break": "Loss if the deal breaks",
            "downside_price": "Downside price"}


def nice(name: str) -> str:
    return FIELD_NAME.get(name) or name.replace("_", " ").capitalize()


def show_value(name: str, v) -> str:
    """The value as the memo prints it; booleans as Yes/No, missing as blank."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Yes" if v else "No"
    try:
        s = memo_mod.fmt_value(name, v)
    except (TypeError, ValueError):
        s = json.dumps(v) if isinstance(v, (list, dict)) else str(v)
    return s


def esc(s) -> str:
    return html.escape("" if s is None else str(s)).replace("$", "&#36;")   # no stray LaTeX from dollar signs

def underwriting_view() -> None:
    left, right = st.columns([3, 2], gap="large")

    # ------------------------------------------------------------------ PM view
    with left:
        st.subheader("Portfolio manager")
        if replay_mode:
            if not replays:
                st.warning("No recorded runs in replays/.")
                return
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
                body = memo["markdown"].replace("| ✓ |", "| <span class='ok'>✓</span> |")   # display only: blue check
                with st.container(key="memo"):
                    st.markdown(body, unsafe_allow_html=True)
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
            return
        vs = list(run["versions"])
        v = st.radio("Version", vs, index=len(vs) - 1, horizontal=True, format_func=lambda x: f"{x}")
        e = run["versions"][v]
        st.caption(f"**{v}: {VERSIONS[v]}** · <span class='nw'>{e['model']}</span> · <span class='nw'>effort {e.get('effort')}</span>",
                   unsafe_allow_html=True)
        s, u = e["verify"]["summary"], e["usage"]
        m = st.columns(3)
        m[0].metric("Verified", f"{s['pass']}/{s['given']}" if s["given"] else "0/0")
        m[1].metric("Not stated", s["not_stated"])
        m[2].metric("Cost · seconds", f"${u['cost_usd']:.3f} · {u['llm_seconds']:.0f}s")
        if e.get("error"):
            st.error(e["error"])
        tabs = st.tabs(["Verifier", "Tool calls" if v == "v3" else ("Retrieved" if v == "v2" else "Prompt"), "Sections", "Numbers", "Calls"])
        with tabs[0]:
            status = {"pass": "<span class='ok'>✓ verified</span>", "fail": "<span class='bad'>✗ failed</span>",
                      "not stated": "<span class='ns'>not stated</span>"}
            rows = []
            for n, r in e["verify"]["fields"].items():
                rows.append(f"<tr><td>{esc(nice(n))}</td>"
                            f"<td>{status.get(r['status'], esc(r['status']))}</td>"
                            f"<td>{esc(show_value(n, r['value']))}</td>"
                            f"<td>{esc(r['section_label'] or r['section'] or '')}</td></tr>")
            with st.container(height=440, border=False):
                st.markdown("<table class='clean'><colgroup><col style='width:27%'><col style='width:18%'><col style='width:24%'>"
                            "<col style='width:31%'></colgroup><thead><tr><th>Field</th><th>Status</th><th>Value</th><th>Section</th></tr></thead>"
                            f"<tbody>{''.join(rows)}</tbody></table>", unsafe_allow_html=True)
        with tabs[1]:
            if v == "v3":
                items = []
                for step in e.get("trace", []):
                    k = step["step"]
                    if k == "search":
                        items.append(f"<li><b>Search</b> {esc(step['query'])}</li>")
                    elif k == "read":
                        items.append(f"<li><b>Read</b> {esc(step.get('label') or step['id'])}</li>")
                    elif k == "submit":
                        items.append(f"<li><b>Submit</b> {step['pass']} verified, {len(step['fail'])} failed"
                                     + (f" ({esc(', '.join(nice(f) for f in step['fail']))})" if step["fail"] else "") + "</li>")
                    elif k == "verifier_feedback":
                        items.append(f"<li><b>Verifier</b> <span class='fb'>{esc(step['text'])}</span></li>")
                    elif k == "note":
                        items.append(f"<li><span class='fb'>{esc(step['text'])}</span></li>")
                with st.container(height=440, border=False):
                    st.markdown(f"<ul class='steps'>{''.join(items)}</ul>", unsafe_allow_html=True)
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
            st.dataframe(pd.DataFrame([{"Quantity": QUANTITY.get(k, k), "Value": x} for k, x in nums.items()]), hide_index=True)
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


# ------------------------------------------------------------------ monitor
URG = {"action": "Action", "info": "Info", "none": "None"}


def _val(name: str, v) -> str:
    return M._fmt(name, v)


def monitor_view() -> None:
    reps = M.list_monitor_replays()
    if not reps:
        st.caption("No recorded monitor timelines in replays/monitor/ (record one with python -m mua.monitor --deal X --record).")
        return
    default_file = C.REPLAYS / "default.txt"
    default = default_file.read_text().strip().split("_")[0] if default_file.exists() else ""
    names = [r["deal"] for r in reps]
    pick = st.selectbox("Watched deal", names, index=names.index(default) if default in names else 0, key="monitor_deal",
                        format_func=lambda d: f"{d}: {next(r['target'] for r in reps if r['deal'] == d)}")
    r = M.load_monitor_replay(pick)
    e, tl, tot = r["entry"], r["timeline"], r["totals"]
    st.info(f"Recorded timeline from {r['created'][:10]} (pipeline {r['pipeline_version']}): every EDGAR filing of the target"
            f"{' and the buyer' if e.get('buyer_ciks') else ''} from {e.get('since') or e['announce_date']} to {e.get('last_check', '')[:10]}. "
            "No API call is made.")
    m = st.columns(5)
    m[0].metric("Filings seen", tot["filings"])
    m[1].metric("Read by the model", tot["to_model"])
    m[2].metric("Relevant", tot["relevant"])
    m[3].metric("Action · info", f"{tot['action']} · {tot['info']}")
    m[4].metric("Monitor LLM cost", f"${tot['cost_usd']:.3f}")
    pos = next((ev["position"] for ev in reversed(tl) if ev.get("position")), None) or {}
    terms = e.get("terms", {})
    tv = lambda n: _val(n, (terms.get(n) or {}).get("value"))  # noqa: E731
    spread = "n/a" if pos.get("spread") is None else f"{pos['spread'] * 100:.2f}%"
    st.markdown(f"**Now:** {e.get('status')} · stage {e.get('stage')} · offer {tv('offer_price_per_share')} · outside date "
                f"{tv('outside_date')} · forecast close {pos.get('forecast_close', 'n/a')} · spread {spread} (as of {pos.get('as_of', 'n/a')})")
    show_all = st.toggle("Also show filings skipped by rule (Form 4, 10-Q, 13G, ...)", value=False, key="monitor_all")
    rows = []
    for ev in tl:
        tri = ev["triage"]
        if not show_all and not tri["by"].startswith("model") and not tri["relevant"]:
            continue
        rows.append({"Filed": ev["filing_date"], "Form": ev["form"], "Filed by": ", ".join(ev.get("filed_by") or [])[:40] or ev["role"],
                     "Triage": ("Relevant: " + ", ".join(e_.replace("_", " ") for e_ in tri["events"])) if tri["relevant"] else "Not relevant",
                     "Read by": "Rule" if tri["by"].startswith("rule") else "Model", "Urgency": URG[ev["urgency"]],
                     "Changed": ", ".join(c["name"] for c in ev["changes"]) or (ev.get("stage_change") or {}).get("to", ""),
                     "Cost (USD)": round(ev["usage"]["cost_usd"], 4)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, height=min(460, 38 + 35 * len(rows)))
    st.markdown("**Relevant filings**")
    for ev in tl:
        tri = ev["triage"]
        if not tri["relevant"] and not ev.get("stage_change"):
            continue
        with st.expander(f"{ev['filing_date']} · {ev['form']} · {URG[ev['urgency']]} · {tri['summary'][:110]}"):
            st.markdown(f"[{ev['form']} on EDGAR]({ev['url']}) · triage by {tri['by']}"
                        + (f" · urgency: {', '.join(ev['urgency_reasons'])}" if ev["urgency_reasons"] else ""))
            if tri.get("evidence"):
                st.caption(f"Evidence{' (verbatim)' if tri.get('evidence_valid') else ''}: “{tri['evidence']}”")
            sc = ev.get("stage_change")
            if sc and ev.get("card"):
                st.warning("Preliminary card: **agreement pending** (press release only)")
                st.dataframe(pd.DataFrame([{"Field": M.NICE.get(n, n), "Status": x["status"], "Value": _val(n, x["value"]), "Quote": x["quote"]}
                                           for n, x in ev["card"].items()]), hide_index=True)
            elif sc:
                st.success(f"{sc['to']}" + (f" · verified {sc['verify']['pass']}, not stated {sc['verify']['not_stated']}" if sc.get("verify") else "")
                           + (" · replaces the preliminary card" if sc.get("replaced_card") else "")
                           + (f" · kept from the card: {', '.join(sc['kept_from_card'])}" if sc.get("kept_from_card") else ""))
                if sc.get("memo"):
                    st.markdown(sc["memo"])
            if ev["changes"]:
                st.dataframe(pd.DataFrame([{"Field": c["name"], "Before": _val(c["field"], c["before"]), "After": _val(c["field"], c["after"]),
                                            "Quote": c["quote"], "Section": c["section"]} for c in ev["changes"]]), hide_index=True)
            elif not sc:
                st.caption("No verified field changed.")
            nt = ev.get("note")
            if nt and nt.get("prose"):
                p = nt["prose"]
                st.markdown(f"**{p.get('headline', '')}** {p.get('what_changed', '')} {p.get('so_what', '')}  \n"
                            f"<small>note: {nt['model']} · check: {nt['gate']}</small>", unsafe_allow_html=True)
            elif ev.get("note_text"):
                st.caption(ev["note_text"])
            st.caption(f"{ev['usage']['llm_calls']} LLM calls · ${ev['usage']['cost_usd']:.4f} · {ev['usage']['llm_seconds']:.0f}s")
    st.caption(f"Cost by step: " + "; ".join(f"{k} {v['calls']} calls ${v['cost_usd']:.4f}" for k, v in tot["by_step"].items())
               + f". Base run (cached extraction): ${tot.get('base_cost_usd', 0):.4f} for the original calls.")


tab_u, tab_m = st.tabs(["Underwriting", "Monitor"])
with tab_u:
    underwriting_view()
    recorded_note(st.session_state.get("run"))
with tab_m:
    monitor_view()
