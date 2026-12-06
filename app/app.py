"""Deal Underwriting Agent: the PM's memo first, the agent's work one click below it.

    streamlit run app/app.py
Live mode needs PARLEY_API_KEY (or ANTHROPIC_API_KEY). Without a key or network, Replay mode shows recorded runs
from replays/ (labelled as recorded), so the page always works.

Everything here is display: numbers, values and quotes come from the run (the memo's own facts, already formatted
by code); this file only lays them out.
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mua import config as C  # noqa: E402
from mua import llm  # noqa: E402
from mua import pipeline as P  # noqa: E402
from mua import monitor as M  # noqa: E402
from mua import memo as memo_mod  # noqa: E402
from mua.extract import VERSIONS  # noqa: E402

st.set_page_config(page_title="Deal Underwriting Agent", layout="wide")
INK, BLUE, GREY, LINE, PANEL = "#0c1f3c", "#1f5fc8", "#66758c", "#dfe5ee", "#eef2f7"
st.markdown(f"""<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stAppDeployButton"], .stDeployButton, #MainMenu, footer, [data-testid="stElementToolbar"], [data-testid="stHeaderActionElements"] {{display:none !important}}
.block-container {{padding-top:2rem; padding-bottom:3rem; max-width:1240px}}
.app-title {{font-size:28px; font-weight:700; color:{INK}; letter-spacing:-0.01em; line-height:1.2}}
.app-sub {{font-size:14px; color:{GREY}; margin:4px 0 14px}}
.note {{font-size:13px; color:{GREY}; line-height:1.45}}
.nb {{white-space:nowrap}}
.note.row {{padding-bottom:12px}}
.tbl.kv td {{font-variant-numeric:tabular-nums}}
.st-key-filings [data-testid="stExpander"] summary p {{font-size:14px; font-weight:500}}
.hero-line {{font-size:26px; font-weight:700; color:{INK}; line-height:1.25; margin:10px 0 6px; letter-spacing:-0.01em}}
.hero-sub {{font-size:14px; color:{GREY}}}
.tiles {{display:grid; grid-template-columns:repeat(var(--n, 4), minmax(0, 1fr)); gap:12px; margin:18px 0 6px}}
.tile {{background:{PANEL}; border-radius:6px; padding:14px 16px 13px}}
.tile .l {{font-size:12.5px; color:{GREY}; margin-bottom:6px}}
.tile .v {{font-size:28px; font-weight:700; color:{INK}; line-height:1.1; font-variant-numeric:tabular-nums}}
.tile .s {{font-size:12.5px; color:{GREY}; margin-top:6px; line-height:1.35}}
.tiles.small .tile .v {{font-size:22px}}
.eyebrow {{font-size:12px; font-weight:600; letter-spacing:0.07em; text-transform:uppercase; color:{GREY}; margin:34px 0 4px}}
.memo-title {{font-size:20px; font-weight:700; color:{INK}; line-height:1.3; margin:0 0 4px}}
.card {{background:{PANEL}; border-radius:6px; padding:16px 20px; max-width:760px; font-size:15px; line-height:1.6;
        color:{INK}; margin:14px 0 6px}}
.card .lbl {{font-weight:700}}
.sec {{margin-top:26px}}
.sec h4 {{font-size:15px; font-weight:700; color:{INK}; margin:0 0 10px; padding:0; line-height:1.3}}
.grid2 {{display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:0 32px}}
.tbl {{width:100%; border-collapse:collapse; font-size:14px; line-height:1.45; color:{INK}}}
.tbl th, .tbl td {{border:1px solid {LINE}; padding:9px 12px; text-align:left; vertical-align:top}}
.tbl th {{background:{PANEL}; font-weight:600; font-size:13px}}
.tbl td.num, .tbl th.num {{text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap}}
.tbl td.nw {{white-space:nowrap}}
.tbl td.c, .tbl th.c {{text-align:center}}
.tbl.kv td:first-child {{width:46%; color:#3a4a63}}
.tbl.fixed {{table-layout:fixed}}
.q {{display:block; color:{GREY}; font-size:12.5px; margin-top:5px; line-height:1.4}}
.ok {{color:{BLUE}; font-weight:700}}
.ns {{color:{GREY}}}
.bad {{color:#b42318; font-weight:600}}
.why {{display:block; color:{GREY}; font-size:12px; margin-top:3px; white-space:normal}}
.list {{margin:0; padding-left:20px; font-size:14.5px; line-height:1.55; color:{INK}}}
.list li {{margin:0 0 8px}}
.list.cols {{columns:2; column-gap:28px}}
.list.cols li {{margin-bottom:4px; break-inside:avoid}}
.steps {{list-style:none; padding:0; margin:0; font-size:14px}}
.steps li {{display:flex; gap:12px; padding:7px 2px; border-bottom:1px solid {LINE}; margin:0; line-height:1.45}}
.steps li b {{flex:0 0 64px; color:{INK}}}
.steps li .fb {{color:{GREY}}}
.passage {{max-height:380px; overflow:auto; border:1px solid {LINE}; border-radius:6px; padding:14px 16px; font-size:13.5px;
           line-height:1.55; color:{INK}; background:#fbfcfe}}
.callout {{background:{PANEL}; border-radius:6px; padding:10px 14px; font-size:14px; color:{INK}; margin:6px 0 10px}}
[data-testid="stExpander"] details {{border:1px solid {LINE}; border-radius:6px; box-shadow:none}}
[data-testid="stExpander"] summary p {{font-size:16px; font-weight:600; color:{INK}}}
[data-testid="stTabs"] button p {{font-size:14px}}
div[data-testid="stDownloadButton"] button {{font-size:13px}}
</style>""", unsafe_allow_html=True)

has_key = llm.has_key()
replays = P.list_replays()

# ------------------------------------------------------------------ display helpers (no number is computed here)
FIELD_NAME = {**memo_mod.NICE, "target_termination_fee_usd": "Fee if the target walks away",
              "reverse_termination_fee_usd": "Fee if the buyer walks away", "go_shop_reduced_fee_usd": "Reduced fee in the go-shop",
              "go_shop_days": "Go-shop period", "hsr_required": "HSR clearance needed", "cfius_required": "CFIUS review needed"}
TERM_FIELD = {label: name for name, label in memo_mod.NICE.items()}       # memo row label -> extraction field
QUANTITY = {"spread": "Spread", "annualized_spread": "Annualized spread", "p_mkt": "Market-implied break probability",
            "p_break": "Break probability (P1)", "p_close": "Closing probability", "expected_return": "Expected return",
            "expected_days": "Expected holding days", "expected_annualized_return": "Expected annualized return",
            "break_even_p_break": "Break-even break probability", "loss_if_break": "Loss if the deal breaks",
            "downside_price": "Downside price"}
NUM_RE = re.compile(r"^\$?-?\d[\d,.]*%?( (million|billion|days))?( · \$?-?\d[\d,.]*%?( (million|billion|days))?)*$")


NB_RE = re.compile(r"(?<![\w#])(?:&#36;)?\d[\d,.]*(?:[-–/]\d[\d,.]*)*%?(?: (?:million|billion))?")


def esc(s) -> str:
    """HTML-escaped, whitespace collapsed, no dollar pair left for Streamlit to read as LaTeX, and dates and numbers
    kept on one line (no "2027-" / "04-04" breaks). For text content only; attributes use html.escape."""
    t = html.escape(" ".join(("" if s is None else str(s)).split())).replace("$", "&#36;")
    return NB_RE.sub(lambda m: f"<span class='nb'>{m.group(0)}</span>", t)


def full_value(field: str | None, shown: str, terms: dict | None) -> str:
    """The run's full term value when the memo string is a cut-off prefix of it; otherwise the memo string."""
    v = ((terms or {}).get(field) or {}).get("value") if field else None
    if v is None:
        return shown
    try:
        fv = memo_mod.fmt_value(field, v)
    except (TypeError, ValueError):
        return shown
    stem = shown.rstrip(" .…")
    return fv if len(fv) > len(shown) and stem and fv.startswith(stem) else shown


def inline(s: str) -> str:
    """Escape, then the memo's only inline markup: **bold**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(s))


def plain(s: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", s or "").strip()


def nice(name: str) -> str:
    return FIELD_NAME.get(name) or name.replace("_", " ").capitalize()


def show_value(name: str, v) -> str:
    """The value as the memo prints it; booleans as Yes/No, missing as blank."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "Yes" if v else "No"
    try:
        return memo_mod.fmt_value(name, v)
    except (TypeError, ValueError):
        return json.dumps(v) if isinstance(v, (list, dict)) else str(v)


def html_block(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def tiles(items: list[tuple[str, str, str]], small: bool = False) -> str:
    cells = "".join(f"<div class='tile'><div class='l'>{esc(lbl)}</div><div class='v'>{esc(v)}</div>"
                    + (f"<div class='s'>{esc(sub)}</div>" if sub else "") + "</div>" for lbl, v, sub in items)
    return f"<div class='tiles{' small' if small else ''}' style='--n:{len(items)}'>{cells}</div>"


def table(header: list[str], rows: list[list[str]], cls: str = "", raw: bool = False, num_cols: set[int] | None = None) -> str:
    """A grid table. Cells are markdown-ish text (escaped here) unless raw; numeric cells align right."""
    def td(i: int, c: str) -> str:
        if c.strip() == "✓":
            return "<td class='c'><span class='ok'>✓</span></td>"
        right = (num_cols is not None and i in num_cols) or (num_cols is None and not raw and NUM_RE.match(plain(c)))
        return f"<td class='num'>{c if raw else inline(c)}</td>" if right else f"<td>{c if raw else inline(c)}</td>"
    head = "" if not any(h.strip() for h in header) else \
        "<thead><tr>" + "".join(f"<th{' class=num' if num_cols and i in num_cols else ''}>{esc(h)}</th>" for i, h in enumerate(header)) + "</tr></thead>"
    body = "".join("<tr>" + "".join(td(i, c) for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table class='tbl {cls}'>{head}<tbody>{body}</tbody></table>"


def nice_date(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return f"{d:%B} {d.day}, {d.year}"


# ------------------------------------------------------------------ memo layout
def parse_memo(md: str) -> dict:
    """Split the stored memo markdown into title, meta line, summary and sections (no text is changed)."""
    out, pre, cur = {"title": "", "meta": "", "summary": "", "sections": []}, [], None
    for ln in md.splitlines():
        if ln.startswith("# ") and not out["title"]:
            out["title"] = ln[2:].strip()
        elif ln.startswith("## "):
            cur = (ln[3:].strip(), [])
            out["sections"].append(cur)
        elif cur is None:
            pre.append(ln)
        else:
            cur[1].append(ln)
    for para in "\n".join(pre).split("\n\n"):
        para = para.strip()
        if para.startswith("**Summary.**"):
            out["summary"] = para[len("**Summary.**"):].strip()
        elif para:
            out["meta"] = (out["meta"] + " " + para).strip()
    return out


def render_body(lines: list[str], terms: dict | None = None) -> str:
    """Markdown tables, numbered or bulleted lists and paragraphs, as HTML."""
    parts, i = [], 0
    lines = [ln for ln in lines if ln.strip()]
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            header, body = rows[0], rows[1:]
            if terms and [h.lower() for h in header[:2]] == ["term", "value"]:
                body = [[r[0], full_value(TERM_FIELD.get(r[0]), r[1], terms), *r[2:]] for r in body]
            kv = len(header) == 2 and not any(h for h in header)
            if len(header) == 2 and header[0].lower() == "date":
                parts.append("<table class='tbl'><thead><tr><th>Date</th><th>" + esc(header[1]) + "</th></tr></thead><tbody>"
                             + "".join(f"<tr><td class='nw'>{inline(a)}</td><td>{inline(b)}</td></tr>" for a, b in body)
                             + "</tbody></table>")
            else:
                parts.append(table(header, body, "kv", num_cols=set()) if kv else table(header, body))
            continue
        m = re.match(r"^(\d+\.|-)\s+(.*)$", ln)
        if m:
            tag, items = ("ol" if m.group(1)[0].isdigit() else "ul"), []
            while i < len(lines):
                mm = re.match(r"^(\d+\.|-)\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(2))
                i += 1
            short = tag == "ul" and len(items) > 4 and max(len(x) for x in items) < 60
            parts.append(f"<{tag} class='list{' cols' if short else ''}'>" + "".join("<li>" + re.sub(r"^(<b>.+?</b>)\s*", r"\1<br>", inline(x)) + "</li>" for x in items) + f"</{tag}>")
            continue
        parts.append(f"<p style='font-size:14.5px; line-height:1.55'>{inline(ln)}</p>")
        i += 1
    return "".join(parts)


def key_terms_table(run: dict, facts: dict) -> str:
    fields = (run.get("extraction") or {}).get("verify", {}).get("fields", {})
    terms = run.get("terms") or {}
    rows = []
    for t in facts.get("terms", []):
        q = (fields.get(TERM_FIELD.get(t["term"], ""), {}) or {}).get("quote")
        ok = t.get("check") == "verified"
        value = full_value(TERM_FIELD.get(t["term"]), t["value"], terms)
        rows.append(f"<tr><td>{esc(t['term'])}</td><td>{esc(value)}"
                    + (f"<span class='q'>“{esc(q)}”</span>" if q else "") + "</td>"
                    f"<td>{esc(t.get('section_label') or t.get('section'))}</td>"
                    f"<td class='c'>{'<span class=ok>✓</span>' if ok else '<span class=ns>' + esc(t.get('check')) + '</span>'}</td></tr>")
    return ("<table class='tbl fixed'><colgroup><col style='width:22%'><col style='width:44%'><col style='width:28%'><col style='width:6%'>"
            "</colgroup><thead><tr><th>Term</th><th>Value</th><th>Section</th><th class='c'>✓</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>")


PAIRS = [("Deal snapshot", "Timing"), ("Key terms",), ("Break risk", "Expected return"), ("Top 3 risks", "What would break"),
         ("Monitoring triggers", "Not found")]


def render_memo(run: dict, memo: dict, eyebrow: str = "Investment-committee memo", terms: dict | None = None) -> None:
    pm, facts = parse_memo(memo["markdown"]), memo.get("facts") or {}
    secs = {h: body for h, body in pm["sections"]}
    find = lambda pre: next((h for h in secs if h.startswith(pre)), None)  # noqa: E731

    def sec(h: str) -> str:
        body = key_terms_table(run, facts) if h.startswith("Key terms") and facts.get("terms") and run else render_body(secs[h], terms or run.get("terms"))
        return f"<div class='sec'><h4>{esc(h)}</h4>{body}</div>"

    out, used = [(f"<div class='eyebrow'>{esc(eyebrow)}</div>" if eyebrow else "") + f"<div class='memo-title'>{esc(pm['title'])}</div>"
                 f"<div class='note'>{inline(pm['meta'])}</div>"], set()
    if pm["summary"]:
        out.append(f"<div class='card'><span class='lbl'>Summary.</span> {inline(pm['summary'])}</div>")
    for pair in PAIRS:
        hs = [h for h in (find(p) for p in pair) if h and h not in used]
        used.update(hs)
        if len(hs) == 2:
            out.append(f"<div class='grid2'>{sec(hs[0])}{sec(hs[1])}</div>")
        elif hs:
            out.append(sec(hs[0]))
    out += [sec(h) for h in secs if h not in used]
    html_block("".join(out))


def hero(run: dict, memo: dict) -> None:
    f = memo.get("facts") or {}
    d, mk, br, tg = f.get("deal", {}), f.get("market", {}), f.get("break_risk", {}), f.get("timing", {})
    if not d:
        return
    tv = {t["term"]: t["value"] for t in f.get("terms", [])}
    cons = tv.get("Consideration", "")
    how = {"cash": " in cash", "stock": " in stock", "mixed": " in cash and stock"}.get(cons, "")
    headline = tv.get("Offer price per share") or mk.get("offer_value")          # the memo's headline offer
    price = f"for {headline} per share{how}"
    line = f"{d['acquirer']} acquires {d['target']} {price}" if d.get("acquirer") else f"{d['target']}: offer {price}"
    paid = ""
    if cons in ("mixed", "stock") and tv.get("Exchange ratio"):
        paid = (f"paid as {tv['Cash per share']} in cash plus {tv['Exchange ratio']}" if cons == "mixed" and tv.get("Cash per share")
                else f"paid as {tv['Exchange ratio']}")
        if mk.get("offer_value") and mk["offer_value"] != headline:
            paid += f", worth {mk['offer_value']} at the acquirer price used here"
    rt = run.get("returns") or {}
    p2 = lambda k, shown: memo_mod.pct(rt[k], 2) if rt.get(k) is not None else shown  # noqa: E731
    sub = " · ".join(x for x in [d.get("ticker"), paid, f"announced {d['announced']}" if d.get("announced") else "",
                                 f"deal value {d['deal_value']}" if d.get("deal_value") else "",
                                 f"target price {mk['price']} ({mk.get('price_source')})" if mk.get("price") else ""] if x)
    html_block(f"<div class='hero-line'>{esc(line)}</div><div class='hero-sub'>{esc(sub)}</div>" + tiles([
        ("Spread", p2("spread", mk.get("spread", "")), f"annualized {p2('annualized_spread', mk.get('annualized_spread', ''))}"),
        ("Break probability (P1)", p2("p_break", br.get("p_break", "")), "calibrated on Project 1 deals"),
        ("Break-even break probability", p2("break_even_p_break", br.get("break_even", "")), "spread / (spread + loss if it breaks)"),
        ("Forecast closing date", tg.get("forecast_close", ""), f"80% interval {tg['interval_80']}" if tg.get("interval_80") else ""),
    ]))


# ------------------------------------------------------------------ header
hd = st.columns([4, 1])
with hd[0]:
    html_block("<div class='app-title'>Deal Underwriting Agent</div><div class='app-sub'>Merger arbitrage: from the SEC filings of "
               "a newly announced deal to a one-page investment-committee memo.</div>")
with hd[1]:
    if has_key:   # live mode is possible: keep the switch; without a key the page is always a replay
        replay_mode = st.toggle("Replay recorded runs", value=False,
                                help="Recorded runs need no key and no network (Demo Day fallback).")
    else:
        replay_mode = True


def underwriting_view() -> None:
    if replay_mode:
        if not replays:
            st.warning("No recorded runs in replays/.")
            return
        labels = {f"{r['company']} ({r['ticker'] or 'CIK ' + str(int(r['cik']))}), announced {r['announce_date']}": r for r in replays}
        keys = list(labels)
        default_file = C.REPLAYS / "default.txt"                     # the Demo Day deal opens first
        default_slug = default_file.read_text().strip() if default_file.exists() else ""
        c1, c2 = st.columns([2, 3], vertical_alignment="center")
        pick = c1.selectbox("Recorded deal", keys, index=next((i for i, k in enumerate(keys) if labels[k]["slug"] == default_slug), 0),
                            label_visibility="collapsed")
        if st.session_state.get("run_key") != pick:
            st.session_state["run"] = json.loads(labels[pick]["path"].read_text())
            st.session_state["run_key"] = pick
            st.session_state["recorded"] = True
        run = st.session_state.get("run")
        c2.markdown(f"<div class='note row'>Recorded run of {nice_date(run['created'])} (models and prompts of that run); "
                    "no API call is made</div>", unsafe_allow_html=True)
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
        if run and st.session_state.get("recorded"):
            html_block(f"<div class='note'>Recorded run of {nice_date(run['created'])}; no API call is made</div>")
    if not run:
        st.caption("Run a deal (or pick a recorded one) to see the memo and the agent's work behind it.")
        return

    memo = run.get("memo")
    if memo:
        hero(run, memo)
        render_memo(run, memo)
        d1, d2, _ = st.columns([1.4, 1.6, 3])
        d1.download_button("Download memo (Markdown)", memo["markdown"], file_name=f"{run['slug']}_memo.md", use_container_width=True)
        d2.download_button("Download memo and facts (JSON)", json.dumps({"facts": memo["facts"], "prose": memo["prose"], "gate": memo["gate"]}, indent=1),
                           file_name=f"{run['slug']}_memo.json", use_container_width=True)
    else:
        st.write("No memo in this run.")
    st.write("")
    with st.expander("How the agent got there", expanded=False):
        behind_the_scenes(run)


# ------------------------------------------------------------------ behind the scenes
def behind_the_scenes(run: dict) -> None:
    vs = list(run["versions"])
    v = st.radio("Extraction version", vs, index=len(vs) - 1, horizontal=True)
    e = run["versions"][v]
    html_block(f"<div class='note' style='margin-top:-6px'><b>{esc(v)}: {esc(VERSIONS[v])}</b> · {esc(e['model'])} · "
               f"effort {esc(e.get('effort'))}</div>")
    s, u = e["verify"]["summary"], e["usage"]
    html_block(tiles([("Verified", f"{s['pass']}/{s['given']}" if s["given"] else "0/0", "fields whose quote matches the cited section"),
                      ("Not stated", str(s["not_stated"]), "fields the agreement does not contain"),
                      ("Cost · seconds", f"${u['cost_usd']:.3f} · {u['llm_seconds']:.0f}s", "model calls for this version")], small=True))
    if e.get("error"):
        html_block(f"<div class='callout'><b>Extraction result:</b> {esc(e['error'])}</div>")
    tabs = st.tabs(["Verifier", "Tool calls" if v == "v3" else ("Retrieved" if v == "v2" else "Prompt"), "Sections", "Numbers", "Calls"])
    with tabs[0]:
        status = {"pass": "<span class='ok'>✓ verified</span>", "fail": "<span class='bad'>✗ failed</span>",
                  "not stated": "<span class='ns'>not stated</span>"}
        rows = []
        for n, r in e["verify"]["fields"].items():
            why = "; ".join(r.get("reasons") or []) if r["status"] == "fail" else ""
            rows.append(f"<tr><td>{esc(nice(n))}</td><td class='nw'>{status.get(r['status'], esc(r['status']))}"
                        + (f"<span class='why'>{esc(why)}</span>" if why else "") + "</td>"
                        f"<td>{esc(show_value(n, r['value']))}</td><td>{esc(r['section_label'] or r['section'] or '')}</td></tr>")
        html_block("<table class='tbl fixed'><colgroup><col style='width:26%'><col style='width:16%'><col style='width:30%'>"
                   "<col style='width:28%'></colgroup><thead><tr><th>Field</th><th>Status</th><th>Value</th><th>Section</th></tr>"
                   f"</thead><tbody>{''.join(rows)}</tbody></table>")
    with tabs[1]:
        if v == "v3":
            items = []
            for step in e.get("trace", []):
                k = step["step"]
                if k == "search":
                    items.append(f"<li><b>Search</b><span>{esc(step['query'])}</span></li>")
                elif k == "read":
                    items.append(f"<li><b>Read</b><span>{esc(step.get('label') or step['id'])}</span></li>")
                elif k == "submit":
                    items.append(f"<li><b>Submit</b><span>{step['pass']} verified, {len(step['fail'])} failed"
                                 + (f" ({esc(', '.join(nice(f) for f in step['fail']))})" if step["fail"] else "") + "</span></li>")
                elif k == "verifier_feedback":
                    items.append(f"<li><b>Verifier</b><span class='fb'>{esc(step['text'])}</span></li>")
                elif k == "note":
                    items.append(f"<li><b>Note</b><span class='fb'>{esc(step['text'])}</span></li>")
            n_s = sum(1 for x in e.get("trace", []) if x["step"] == "search")
            n_r = sum(1 for x in e.get("trace", []) if x["step"] == "read")
            html_block(f"<div class='note' style='margin:4px 0 8px'>{n_s} searches and {n_r} section reads, in order</div>")
            with st.container(height=460, border=False):
                html_block(f"<ul class='steps'>{''.join(items)}</ul>")
        elif v == "v2":
            html_block("<div class='note' style='margin:4px 0 8px'>One hybrid search per field (TF-IDF and bge-small embeddings, "
                       f"reciprocal rank fusion), top 3. Method: {esc(e.get('method'))}.</div>")
            rows = [[nice(f), str(i + 1), h["label"], str(h["rank_tfidf"]), str(h["rank_embedding"])]
                    for f, hits in (e.get("retrieved") or {}).items() for i, h in enumerate(hits)]
            with st.container(height=460, border=False):
                html_block(table(["Field", "Rank", "Passage", "TF-IDF rank", "Embedding rank"], rows, num_cols={1, 3, 4}))
        else:
            html_block(f"<div class='note' style='margin:4px 0 8px'>Prompt size: {e.get('prompt_chars', 0):,} characters."
                       + (" v0 sees only the deal name. Whatever it returns comes from the model's memory: the verifier checks "
                          "its quotes against the real agreement." if v == "v0" else "") + "</div>")
            for n in e.get("notes", []):
                html_block(f"<div class='callout'>{esc(n)}</div>")
            for step in e.get("trace", []):
                if step.get("text"):
                    st.code(step["text"][:3000], language=None, wrap_lines=True)
    with tabs[2]:
        secs = run.get("sections", {})
        cited = sorted({r["section_id"] for r in e["verify"]["fields"].values() if r.get("section_id")})
        pick = st.selectbox("Passage the verifier checked", cited or sorted(secs), format_func=lambda i: secs.get(i, {}).get("label", i))
        if pick and pick in secs:
            text = "<br>".join(esc(ln) for ln in secs[pick]["text"].splitlines())
            html_block(f"<div class='passage'>{text}</div>")
    with tabs[3]:
        rt, tmr, mk = run["returns"], run["timing"], run["market"]
        pct = lambda x: memo_mod.pct(x, 2)  # noqa: E731
        fmt = {"expected_days": lambda x: f"{x:.1f} days", "downside_price": lambda x: memo_mod.usd(x, True)}
        rows = [[QUANTITY[k], "" if rt.get(k) is None else fmt.get(k, pct)(rt[k])] for k in QUANTITY]
        stated = (run.get("stated_closing") or {}).get("text") or "not stated"
        html_block("<div class='grid2'>"
                   f"<div class='sec' style='margin-top:6px'><h4>Returns</h4>{table(['', ''], rows, 'kv', num_cols={1})}</div>"
                   "<div class='sec' style='margin-top:6px'><h4>Timing and price</h4>" + table(["", ""], [
                       ["Forecast closing date", f"{tmr.get('date')} ({tmr.get('days'):.0f} days)" if tmr.get("days") is not None else str(tmr.get("date"))],
                       ["80% interval", f"{tmr.get('lo_date')} to {tmr.get('hi_date')}"],
                       ["Stated expected closing", stated],
                       ["Timing model", tmr.get("model_label") or ""],
                       ["Target price", f"{memo_mod.usd(mk['price'], True)} ({mk.get('price_source')})" if mk.get("price") else "not available"],
                       ["Offer value", f"{memo_mod.usd(rt['offer_value'], True)} ({mk.get('offer_basis')})" if rt.get("offer_value") else "not available"],
                   ], "kv") + "</div></div>")
        cl = run["deal"].get("closing")
        if cl:
            html_block(f"<div class='note'>EDGAR shows the deal closed on {esc(cl['date'])} ({esc(cl['evidence'])}).</div>")
    with tabs[4]:
        calls = e.get("calls", []) + (run.get("memo", {}).get("calls", []) if run.get("memo") else [])
        rows = [[c.get("tag", ""), c.get("model", ""), f"{c.get('input_tokens', 0):,}", f"{c.get('cache_read_input_tokens', 0) or 0:,}",
                 f"{c.get('cache_creation_input_tokens', 0) or 0:,}", f"{c.get('output_tokens', 0):,}", f"${c.get('cost_usd', 0):.4f}",
                 f"{c.get('seconds', 0):.1f}", "Yes" if c.get("cached") else "No", (c.get("stop_reason") or "").replace("_", " ")]
                for c in calls]
        with st.container(height=420, border=False):
            html_block(table(["Call", "Model", "Input tokens", "Cache read", "Cache write", "Output tokens", "Cost", "Seconds",
                              "From cache", "Stopped on"], rows, num_cols={2, 3, 4, 5, 6, 7}))
        mm = run.get("memo") or {}
        if mm:
            html_block(f"<div class='note' style='margin-top:8px'>Memo: {esc(mm.get('model'))} · check: {esc(mm.get('gate'))} · "
                       f"&#36;{mm.get('cost_usd', 0):.4f} · {mm.get('seconds', 0):.0f}s</div>")
        if mm.get("problems"):
            html_block("<div class='callout'>Memo check: " + esc("; ".join(mm["problems"])) + "</div>")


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
    c1, c2 = st.columns([2, 3], vertical_alignment="center")
    pick = c1.selectbox("Watched deal", names, index=names.index(default) if default in names else 0, key="monitor_deal",
                        format_func=lambda d: f"{d}: {next(r['target'] for r in reps if r['deal'] == d)}", label_visibility="collapsed")
    r = M.load_monitor_replay(pick)
    e, tl, tot = r["entry"], r["timeline"], r["totals"]
    c2.markdown(f"<div class='note row'>Recorded timeline of {nice_date(r['created'])} (pipeline {esc(r['pipeline_version'])}): every EDGAR "
                f"filing of the target{' and the buyer' if e.get('buyer_ciks') else ''} from {esc(e.get('since') or e['announce_date'])} "
                f"to {esc(e.get('last_check', '')[:10])}; no API call is made</div>", unsafe_allow_html=True)
    pos = next((ev["position"] for ev in reversed(tl) if ev.get("position")), None) or {}
    terms = e.get("terms", {})
    tv = lambda n: _val(n, (terms.get(n) or {}).get("value"))  # noqa: E731
    spread = "n/a" if pos.get("spread") is None else f"{pos['spread'] * 100:.2f}%"
    html_block(f"<div class='hero-line'>Watching {esc(e.get('target') or r.get('entry', {}).get('target') or pick)}</div>"
               f"<div class='hero-sub'>Status {esc(e.get('status'))} · stage {esc(e.get('stage'))} · offer {esc(tv('offer_price_per_share'))} · "
               f"outside date {esc(tv('outside_date'))} · forecast close {esc(pos.get('forecast_close', 'n/a'))} · spread {esc(spread)} "
               f"(as of {esc(pos.get('as_of', 'n/a'))})</div>"
               + tiles([("Filings seen", str(tot["filings"]), "EDGAR filings since the announcement"),
                        ("Read by the model", str(tot["to_model"]), "the rest were triaged by rule"),
                        ("Relevant", str(tot["relevant"]), "filings with deal news"),
                        ("Action · info", f"{tot['action']} · {tot['info']}", f"model cost ${tot['cost_usd']:.3f}")]))
    st.write("")
    show_all = st.toggle("Also show filings skipped by rule (Form 4, 10-Q, 13G, ...)", value=False, key="monitor_all")
    rows = []
    for ev in tl:
        tri = ev["triage"]
        if not show_all and not tri["by"].startswith("model") and not tri["relevant"]:
            continue
        rows.append([ev["filing_date"], ev["form"], ", ".join(ev.get("filed_by") or []) or ev["role"],
                     ("Relevant: " + ", ".join(x.replace("_", " ") for x in tri["events"])) if tri["relevant"] else "Not relevant",
                     "Rule" if tri["by"].startswith("rule") else "Model", URG[ev["urgency"]],
                     ", ".join(c["name"] for c in ev["changes"]) or (ev.get("stage_change") or {}).get("to", ""),
                     f"${ev['usage']['cost_usd']:.4f}"])
    html_block(table(["Filed", "Form", "Filed by", "Triage", "Read by", "Urgency", "Changed", "Cost"], rows, num_cols={7}))
    html_block("<div class='sec'><h4>Relevant filings</h4></div>")
    box = st.container(key="filings")
    for ev in tl:
        tri = ev["triage"]
        if not tri["relevant"] and not ev.get("stage_change"):
            continue
        summ = tri["summary"] if len(tri["summary"]) <= 120 else tri["summary"][:117].rsplit(" ", 1)[0] + "…"
        with box.expander(f"{ev['filing_date']} · {ev['form']} · {URG[ev['urgency']]} · {summ}"):
            html_block(f"<div class='note'><a href='{html.escape(ev['url'])}' target='_blank'>{esc(ev['form'])} on EDGAR</a> · triage by "
                       f"{esc(tri['by'])}" + (f" · urgency: {esc(', '.join(ev['urgency_reasons']))}" if ev["urgency_reasons"] else "") + "</div>")
            if tri.get("evidence"):
                html_block(f"<div class='q' style='font-size:13.5px; margin:8px 0'>Evidence{' (verbatim)' if tri.get('evidence_valid') else ''}: "
                           f"“{esc(tri['evidence'])}”</div>")
            sc = ev.get("stage_change")
            if sc and ev.get("card"):
                html_block("<div class='callout'>Preliminary card: <b>agreement pending</b> (press release only)</div>"
                           + table(["Field", "Status", "Value", "Quote"], [[M.NICE.get(n, n), x["status"], _val(n, x["value"]), x["quote"] or ""]
                                                                           for n, x in ev["card"].items()], num_cols=set()))
            elif sc:
                html_block("<div class='callout'>" + esc(f"{sc['to']}" + (f" · verified {sc['verify']['pass']}, not stated {sc['verify']['not_stated']}" if sc.get("verify") else "")
                           + (" · replaces the preliminary card" if sc.get("replaced_card") else "")
                           + (f" · kept from the card: {', '.join(sc['kept_from_card'])}" if sc.get("kept_from_card") else "")) + "</div>")
                if sc.get("memo"):
                    render_memo({}, {"markdown": sc["memo"]}, eyebrow="Memo at this filing", terms=e.get("terms"))
            if ev["changes"]:
                html_block(table(["Field", "Before", "After", "Quote", "Section"],
                                 [[c["name"], _val(c["field"], c["before"]), _val(c["field"], c["after"]), c["quote"] or "", c["section"] or ""]
                                  for c in ev["changes"]], num_cols=set()))
            elif not sc:
                html_block("<div class='note'>No verified field changed.</div>")
            nt = ev.get("note")
            if nt and nt.get("prose"):
                p = nt["prose"]
                html_block(f"<div class='card' style='max-width:none'><b>{esc(p.get('headline', ''))}</b> {esc(p.get('what_changed', ''))} "
                           f"{esc(p.get('so_what', ''))}<div class='note' style='margin-top:6px'>Note: {esc(nt['model'])} · check: {esc(nt['gate'])}</div></div>")
            elif ev.get("note_text"):
                html_block(f"<div class='note'>{esc(ev['note_text'])}</div>")
            html_block(f"<div class='note' style='margin-top:6px'>{ev['usage']['llm_calls']} model calls · &#36;{ev['usage']['cost_usd']:.4f} · "
                       f"{ev['usage']['llm_seconds']:.0f}s</div>")
    html_block("<div class='note' style='margin-top:14px'>Cost by step: " + esc("; ".join(f"{k} {v['calls']} calls ${v['cost_usd']:.4f}" for k, v in tot["by_step"].items())
               + f". Base run (cached extraction): ${tot.get('base_cost_usd', 0):.4f} for the original calls.") + "</div>")


tab_u, tab_m = st.tabs(["Underwriting", "Monitor"])
with tab_u:
    underwriting_view()
with tab_m:
    monitor_view()
