"""Source-check page for the PTC deal: every value the agent returned next to its quote in the full merger agreement.

    python scripts/source_check.py [out.html]      # default: docs/source_check_PTC.html

Reads the recorded run (replays/PTC_2026-10-05.json) and the cached 8-K exhibits under data/edgar_cache/ (git-ignored;
mua.edgar writes the cache on a live run). Writes one self-contained HTML file: terms with value, section and quote
check; the full agreement and press release with the checked quotes marked; the agent's 79 steps; the pricing memo
numbers. No model call and no network.
"""
import gzip, json, re, html, os, sys, datetime, urllib.parse

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "docs", "source_check_PTC.html")
E = html.escape


def clean(raw):
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<\s*(br|/p|/div|/tr|/h\d|/li)\b[^>]*>", "\n", raw)
    raw = re.sub(r"<[^>]+>", " ", raw)
    t = html.unescape(raw).replace("\xa0", " ")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


d = json.load(gzip.open(REPO + "/data/edgar_cache/filings/0000857005/0001193125-26-413124.json.gz"))
docs = {x["type"]: x for x in d["docs"]}
txt = clean(docs["EX-2.1"]["text"])
pr = clean(docs["EX-99.1"]["text"]) if "EX-99.1" in docs else ""
BASE = "https://www.sec.gov/Archives/edgar/data/857005/000119312526413124/"
URL_AG = BASE + docs["EX-2.1"]["filename"]
URL_PR = BASE + docs["EX-99.1"]["filename"] if "EX-99.1" in docs else URL_AG

r = json.load(open(REPO + "/replays/PTC_2026-10-05.json"))
v3 = r["versions"]["v3"]
fields = r["extraction"]["verify"]["fields"]
trace = v3.get("trace", [])
searches = [e for e in trace if e.get("step") == "search"]
reads = [e for e in trace if e.get("step") == "read"]
submits = [e for e in trace if e.get("step") == "submit"]
rejected = {}
for e in trace:
    if e.get("step") == "verifier_feedback":
        for line in e.get("text", "").splitlines():
            mm = re.match(r"-\s*(\w+):\s*(.+)", line)
            if mm:
                rejected[mm.group(1)] = mm.group(2).strip()

LABEL = {
    "offer_price": "Offer price", "consideration_type": "Cash, stock or mixed", "deal_structure": "Deal type",
    "structure": "Deal type", "termination_fee_usd": "Fee if the target walks away",
    "target_termination_fee_usd": "Fee if the target walks away",
    "reverse_termination_fee_usd": "Fee if the buyer walks away", "outside_date": "Deadline to close",
    "outside_date_extension": "Extension of the deadline", "shareholder_vote_required": "Shareholder vote needed",
    "target_shareholder_vote": "Shareholder vote needed", "hsr_required": "US antitrust approval",
    "cfius_required": "CFIUS approval", "other_approvals": "Other approvals",
    "financing_condition": "Financing condition", "go_shop_days": "Right to seek other bids",
    "go_shop_reduced_fee_usd": "Lower fee while seeking other bids", "go_shop_end_date": "End of the bidding window",
}


def name_of(k):
    if k in LABEL:
        return LABEL[k]
    return k.replace("_usd_m", "").replace("_usd", "").replace("_", " ").capitalize()


def pattern(q):
    parts = []
    for w in re.findall(r"\w+|[^\w\s]", q):
        if w in "“”\"":
            parts.append("[“”\"]?")
        elif w in "‘’'":
            parts.append("[‘’']?")
        else:
            parts.append(re.escape(w))
    return r"\s*".join(parts)


def nice_date(v):
    try:
        return datetime.date.fromisoformat(str(v)).strftime("%B %-d, %Y")
    except Exception:
        return None


def fmt(v, k=""):
    if isinstance(v, bool):
        return "Yes" if v else "No"
    if isinstance(v, (int, float)) and ("price" in k or "per_share" in k):
        return "$%.2f" % v
    if isinstance(v, (int, float)) and v >= 1e6:
        return "$%.2f million" % (v / 1e6)
    if isinstance(v, list):
        return E("; ".join(str(x) for x in v))
    if isinstance(v, str):
        nd = nice_date(v)
        if nd:
            return nd
        if v == "one_step_merger":
            return "One-step merger"
        if v in ("cash", "stock", "mixed"):
            return v.capitalize()
    return E(str(v))


rows, open_f = [], []
for k, f in fields.items():
    if not isinstance(f, dict):
        continue
    q = f.get("quote")
    if q and f.get("value") is not None and f.get("status") != "not stated":
        lab = f.get("section_label") or ""
        order = [("pr", pr), ("ag", txt)] if lab.lower().startswith("press") else [("ag", txt), ("pr", pr)]
        m, src = None, None
        for s_name, s_txt in order:
            if s_txt:
                mm = re.search(pattern(q), s_txt)
                if mm:
                    m, src = mm, s_name
                    break
        rows.append({"k": k, "f": f, "m": m, "src": src, "name": name_of(k)})
    else:
        open_f.append(k)

KEYN = ("deal type", "offer price per share", "offer price", "fee if the target walks away", "deadline to close", "shareholder vote needed")
ANAN = ("cash, stock or mixed", "us antitrust approval", "cfius approval", "other approvals", "financing condition",
        "right to seek other bids", "fee if the buyer walks away")
GNAME = ["Filled in by the agent after the trial", "Kept with an analyst", "Further details"]
for x in rows:
    n = x["name"].lower()
    x["g"] = 0 if n in KEYN else (1 if n in ANAN else 2)
rows.sort(key=lambda x: x["g"])
for i, x in enumerate(rows):
    x["i"] = str(i)


def passage(src_txt, s, e, ctx=650):
    a = max(0, s - ctx)
    b = min(len(src_txt), e + ctx)
    pa = src_txt.rfind("\n\n", a, s)
    a = pa + 2 if pa != -1 else a
    pb = src_txt.find("\n\n", e, b)
    b = pb if pb != -1 else b
    j = lambda t: re.sub(r"\s*\n\s*", " ", t)
    return (("" if a == 0 else "… ") + E(j(src_txt[a:s])), E(j(src_txt[s:e])),
            E(j(src_txt[e:b])) + ("" if b == len(src_txt) else " …"))


def path(f):
    lab = (f.get("section_label") or "").strip()
    if not lab:
        return None, None
    rd = next((e for e in reads if (e.get("label") or "").startswith(lab)), None)
    if not rd:
        return None, None
    se = None
    for e in searches:
        if e.get("turn", 0) <= rd.get("turn", 0) and any((l or "").startswith(lab) for l in e.get("labels", [])):
            se = e
    return se, rd


def frag(q):
    w = q.split()
    enc = lambda s: urllib.parse.quote(s, safe="").replace("-", "%2D")
    if len(w) <= 8:
        return "#:~:text=" + enc(" ".join(w))
    return "#:~:text=" + enc(" ".join(w[:5])) + "," + enc(" ".join(w[-4:]))



def build_doc(src_txt, src_rows, prefix):
    src_rows = sorted(src_rows, key=lambda x: x["m"].start())
    spans, target, last_end, last_i = [], {}, -1, None
    for x in src_rows:
        s0, e0 = x["m"].start(), x["m"].end()
        if s0 >= last_end:
            spans.append((s0, e0, x["i"]))
            last_end, last_i = e0, x["i"]
            target[x["i"]] = x["i"]
        else:
            target[x["i"]] = last_i
    buf, pos = [], 0
    for s0, e0, i0 in spans:
        buf += [src_txt[pos:s0], "\ue000" + i0 + "\ue001", src_txt[s0:e0], "\ue002"]
        pos = e0
    buf.append(src_txt[pos:])

    def mopen(i0, first=True):
        return '<mark data-i="%s"%s>' % (i0, (' id="%s-%s"' % (prefix, i0)) if first else "")

    paras, open_i = [], None
    for p0 in re.split(r"\n\n+", "".join(buf)):
        t0 = re.sub(r"\s*\n\s*", " ", p0).strip()
        t0 = re.sub(r" +([,.;:)”])", r"\1", t0)
        t0 = re.sub(r"([(“]) +", r"\1", t0)
        plain = re.sub("\ue000\\d+\ue001|\ue002", "", t0).strip()
        if not plain:
            continue
        starts = re.findall("\ue000(\\d+)\ue001", t0)
        has_end = "\ue002" in t0
        h0 = (mopen(open_i, False) if open_i is not None else "") + E(t0)
        h0 = re.sub("\ue000(\\d+)\ue001", lambda mo: mopen(mo.group(1)), h0).replace("\ue002", "</mark>")
        if t0.rfind("\ue000") > t0.rfind("\ue002"):
            open_i = starts[-1]
            h0 += "</mark>"
        elif open_i is not None and not has_end:
            h0 += "</mark>"
        else:
            open_i = None
        cls = "sm" if plain.isdigit() else ("hd" if len(plain) < 60 and plain.upper() == plain and any(c.isalpha() for c in plain) else ("sm" if len(plain) < 40 else ""))
        paras.append('<p class="%s">%s</p>' % (cls, h0))
    return "".join(paras), spans, target


ag_html, ag_spans, ag_target = build_doc(txt, [x for x in rows if x["src"] == "ag"], "ag")
if pr:
    pr_html, pr_spans, pr_target = build_doc(pr, [x for x in rows if x["src"] == "pr"], "pr")
else:
    pr_html, pr_spans, pr_target = "", [], {}
final_ok = bool(submits) and not submits[-1].get("fail")


def short_sec(lab):
    mm = re.match(r"(Section [\d.]*\d|Preamble|Press release)", lab or "")
    return mm.group(1) if mm else (lab or "")


trs, dets, cur = [], [], None
for x in rows:
    f, m, k = x["f"], x["m"], x["k"]
    if x["g"] != cur:
        trs.append('<tr class="grp"><td colspan="4">%s</td></tr>' % GNAME[x["g"]])
        cur = x["g"]
    val = fmt(f.get("value"), k)
    lab = f.get("section_label") or ""
    doc = x["src"] or ""
    mid = ("%s-%s" % (doc, (ag_target if doc == "ag" else pr_target).get(x["i"], x["i"]))) if doc else ""
    trs.append('<tr class="term" data-i="%s" data-doc="%s" data-m="%s"><td>%s</td><td class="v">%s</td><td class="s">%s</td><td class="c">%s</td></tr>'
               % (x["i"], doc, mid, E(x["name"]), val, E(short_sec(lab)), "✓" if m else ""))
    se, rd = path(f)
    if doc == "ag":
        source = "Merger agreement, " + lab if lab else "Merger agreement"
        check = "Passed; the quote stands word for word in the merger agreement."
    elif doc == "pr":
        source = "Press release (Exhibit 99.1)"
        check = "Passed; the quote stands word for word in the press release."
    else:
        source = lab
        check = "Passed in the recorded run."
    if k in rejected:
        check += " The first submission was rejected (“%s”)%s" % (
            E(rejected[k]), "; the agent corrected it and the second submission passed." if final_ok else ".")
    drows = "<tr><th>Source</th><td>%s</td></tr>" % E(source)
    if se:
        drows += "<tr><th>Agent’s search</th><td>“%s”</td></tr>" % E(se["query"])
    drows += "<tr><th>Quote check</th><td>%s</td></tr>" % check
    dets.append('<div class="det" data-i="%s" hidden><div class="dn">%s</div><div class="dv%s">%s</div><table class="dt">%s</table></div>'
                % (x["i"], E(x["name"]), " long" if len(val) > 60 else "", val, drows))

if open_f:
    trs.append('<tr class="grp"><td colspan="4">Not stated in the documents</td></tr>')
    for j, k in enumerate(open_f):
        i0 = "o%d" % j
        trs.append('<tr class="term open" data-i="%s" data-doc="" data-m=""><td>%s</td><td class="v">not stated</td><td class="s"></td><td class="c"></td></tr>' % (i0, E(name_of(k))))
        dets.append('<div class="det" data-i="%s" hidden><div class="dn">%s</div><div class="dv">Not stated</div><table class="dt"><tr><th>Result</th>'
                    '<td>The agent returned “not stated” and no value for this term, so nothing is shown as checked. Open terms go to an analyst.</td></tr></table></div>'
                    % (i0, E(name_of(k))))

ticks = ""
for s0, e0, i0 in ag_spans:
    names = "; ".join(x["name"] for x in rows if x["src"] == "ag" and ag_target.get(x["i"]) == i0)
    ticks += '<span class="tick" data-m="ag-%s" style="top:%.2f%%" title="%s"></span>' % (i0, 100.0 * s0 / len(txt), E(names))

n = len(rows)
n_ag = sum(1 for x in rows if x["src"] == "ag")
n_pr = sum(1 for x in rows if x["src"] == "pr")
note = "%d of %d values carry a quote found word for word (%d in the merger agreement, %d in the press release)" % (n_ag + n_pr, n, n_ag, n_pr)
if open_f:
    note += "; %d further terms are not stated." % len(open_f)
note += ' Use the arrow keys to step through the terms; marks on the left edge of the document show where the quotes sit. <a href="#" id="csv">Download the record (CSV)</a>'


def get(*names):
    for x in rows:
        if x["name"].lower() in names:
            return fmt(x["f"].get("value"), x["k"])
    return ""


sub = "Merger agreement of October 4, 2026 (Exhibit 2.1 to PTC’s 8-K, SEC EDGAR)"
if get("offer price per share", "offer price"):
    sub += " · %s per share in %s" % (get("offer price per share", "offer price"), get("cash, stock or mixed").lower() or "cash")
if get("fee if the target walks away"):
    sub += " · fee if the target walks away %s" % get("fee if the target walks away")
if get("deadline to close"):
    sub += " · deadline %s" % get("deadline to close")

_offer = get("offer price per share", "offer price")
_facts = [("Target", "PTC Inc."), ("Acquirer", get("acquirer") or "Schneider Electric SE"),
          ("Offer", (_offer + " per share, " + (get("cash, stock or mixed").lower() or "cash")) if _offer else ""),
          ("Fee if the target walks away", get("fee if the target walks away")), ("Deadline to close", get("deadline to close")),
          ("Agreement signed", get("agreement date"))]
_facts = [t for t in _facts if t[1]]
facts_html = "<tr>" + "".join("<th>%s</th>" % a for a, b in _facts) + "</tr><tr>" + "".join("<td>%s</td>" % b for a, b in _facts) + "</tr>"
last = submits[-1] if submits else {}
stats = [("Searches", len(searches)), ("Sections read", len(reads)), ("Model calls", len(v3.get("calls", []))),
         ("Submissions", len(submits)), ("Rejected by the check", sum(len(s1.get("fail", [])) for s1 in submits)),
         ("Quotes passed at the end", "%s of %s" % (last.get("pass", ""), last.get("pass", 0) + len(last.get("fail", []))))]
stat_html = "<tr>" + "".join("<th>%s</th>" % a for a, b in stats) + "</tr><tr>" + "".join("<td>%s</td>" % b for a, b in stats) + "</tr>"
tl, last_turn = [], None
for e in trace:
    st, turn = e.get("step"), e.get("turn")
    tc = "" if turn == last_turn else (str(turn + 1) if isinstance(turn, int) else "")
    last_turn = turn
    cls = ""
    if st == "search":
        kind = "Search"
        det = "“%s” <span class=\"hits\">top hits: %s</span>" % (E(e.get("query", "")), E("; ".join((e.get("labels") or [])[:3])))
    elif st == "read":
        kind, det = "Read", E(e.get("label", ""))
    elif st == "submit":
        kind, cls = "Submit", "sub"
        det = "Submission %s: %s quotes passed the check, %d rejected, %s terms not stated" % (
            e.get("n", ""), e.get("pass", ""), len(e.get("fail", [])), e.get("not_stated", ""))
    elif st == "verifier_feedback":
        kind, cls = "Check", "rej"
        det = "Rejected: " + "; ".join("%s (“%s”)" % (E(name_of(k2)), E(v2)) for k2, v2 in rejected.items())
    else:
        continue
    tl.append('<tr class="%s"><td class="tc">%s</td><td class="ka">%s</td><td>%s</td></tr>' % (cls, tc, kind, det))

ret, tim, mk, sc = r.get("returns", {}), r.get("timing", {}), r.get("market", {}), r.get("stated_closing", {})
pct = lambda v: "%.2f%%" % (100.0 * v)
memo = []
if ret.get("spread") is not None:
    memo.append(("Gain if the deal closes", "+" + pct(ret["spread"]), "Offer of $%.2f against a share price of $%.2f" % (ret.get("offer_value", 0), ret.get("price", 0))))
if ret.get("p_break") is not None:
    memo.append(("Chance of a break", pct(ret["p_break"]), "Project 1 model"))
if ret.get("break_even_p_break") is not None:
    memo.append(("Break-even chance of a break", pct(ret["break_even_p_break"]), "The trade pays as long as the chance of a break stays below this level"))
if ret.get("loss_if_break") is not None:
    memo.append(("Loss if the deal breaks", "−" + pct(ret["loss_if_break"]), "Project 1 model"))
if tim.get("date"):
    memo.append(("Forecast closing date", nice_date(tim["date"]) or tim["date"], "Project 1 timing model; the companies say “%s”" % E(sc.get("text", ""))))
if mk.get("deal_value_usd"):
    memo.append(("Deal value", "$%.2f billion" % (mk["deal_value_usd"] / 1e9), "Offer price times shares outstanding"))
memo_html = "".join("<tr><td>%s</td><td class=\"mv\">%s</td><td>%s</td></tr>" % t for t in memo)
ps = mk.get("price_source", "")
mmd = re.search(r"(\d{4}-\d{2}-\d{2})", ps)
if mmd and "yfinance" in ps:
    ps = "closing price of PTC on %s (Yahoo Finance)" % nice_date(mmd.group(1))
mk = dict(mk, price_source=ps)
memo_note = "Note(s): Share price: %s. The agent reads the terms; two forecasting models from Project 1 produce these numbers and a program writes them into the memo." % E(mk.get("price_source", ""))

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>PTC source check</title>
<style>
*{box-sizing:border-box} [hidden]{display:none!important} html,body{height:100%}
body{margin:0;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,"Inter","Segoe UI",Helvetica,Arial,sans-serif;font-size:13px;color:#111827;background:#FAFAFB;display:flex;flex-direction:column;-webkit-font-smoothing:antialiased}
.appbar{display:flex;justify-content:space-between;align-items:center;padding:0 28px;height:40px;flex:none;background:#fff;border-bottom:1px solid #E6E8EB}
.appbar .app{font-weight:600} .appbar .crumb{color:#6B7280}
header{padding:18px 28px 0;background:#fff;border-bottom:1px solid #E6E8EB}
.hrow{display:flex;align-items:flex-end;justify-content:space-between;gap:30px;flex-wrap:wrap}
.ttl{font-size:20px;font-weight:600;letter-spacing:-.01em;margin:0 0 4px}
.facts{width:auto} .facts th{font-weight:400;font-size:11.5px;color:#6B7280;text-align:left;padding:0 0 2px 32px}
.facts td{font-size:13px;font-weight:500;padding:0 0 4px 32px;white-space:nowrap}
nav{display:flex;gap:26px;margin-top:12px}
.tab{padding:8px 0 9px;font-weight:500;color:#6B7280;cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px} .tab:hover{color:#111827}
.tab.act{color:#111827;border-bottom-color:#111827}
.pane{flex:1;min-height:0;padding:16px 28px 8px}
.split{display:grid;grid-template-columns:520px 1fr;gap:20px;height:100%;min-height:0}
.left,.right{display:flex;flex-direction:column;min-height:0}
.note{color:#6B7280;margin:0 0 10px;line-height:1.45}
.tw{flex:1;min-height:0;overflow:auto;background:#fff;border:1px solid #E6E8EB;border-radius:8px}
table{border-collapse:collapse;width:100%}
.terms th{position:sticky;top:0;background:#fff;text-align:left;font-size:11.5px;font-weight:500;color:#6B7280;box-shadow:inset 0 -1px 0 #E6E8EB;padding:9px 14px}
.terms td{padding:8px 14px;border-bottom:1px solid #F0F1F3;vertical-align:top}
.terms tr.grp td{background:#FAFAFB;font-weight:500;color:#6B7280;font-size:11.5px;padding:7px 14px}
.terms td:first-child{white-space:nowrap}
tr.term{cursor:pointer} tr.term:hover td{background:#FAFAFB} tr.term.act td{background:#F1F5FD} tr.term.act td:first-child{box-shadow:inset 2px 0 0 #2563EB}
td.v{font-weight:600;max-width:165px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
td.s{color:#6B7280;white-space:nowrap} td.c{color:#16803C;font-weight:600;width:26px;text-align:center}
tr.open td,tr.open td.v{color:#9CA3AF;font-weight:400}
.det{background:#fff;border:1px solid #E6E8EB;border-radius:8px;padding:14px 18px;margin-bottom:12px;min-height:122px}
.dn{font-size:12px;color:#6B7280} .dv{font-size:22px;font-weight:600;letter-spacing:-.01em;margin:2px 0 8px} .dv.long{font-size:14px;font-weight:500;line-height:1.45;letter-spacing:0}
.dt th{text-align:left;font-weight:400;color:#6B7280;width:118px;padding:2px 0;vertical-align:top} .dt td{padding:2px 0;line-height:1.45}
.dochead{display:flex;justify-content:space-between;font-size:12px;color:#6B7280;margin-bottom:6px} .dochead a{color:#2563EB;text-decoration:none}
.docwrap{position:relative;flex:1;min-height:0;background:#fff;border:1px solid #E6E8EB;border-radius:8px;overflow:hidden}
.doc{position:absolute;top:0;right:0;bottom:0;left:16px;overflow:auto;padding:28px 44px 44px 32px;font-family:Georgia,"Times New Roman",serif;font-size:15px;line-height:1.7;color:#1F2937}
.doc p{margin:0 0 12px;max-width:780px} .doc p.sm{margin:0 0 1px;font-size:12.5px;color:#9CA3AF} .doc p.hd{font-weight:700;margin:16px 0 6px}
.rail{position:absolute;left:0;top:0;bottom:0;width:16px;background:#FAFAFB;border-right:1px solid #F0F1F3}
.tick{position:absolute;left:4px;width:8px;height:3px;border-radius:1px;background:#C5CAD3;cursor:pointer} .tick:hover{background:#6B7280}
.tick.on{background:#2563EB;height:5px;left:2px;width:12px;margin-top:-1px}
mark{background:#FEF3C7;color:inherit;cursor:pointer;border-radius:2px} mark.on{background:#FDE68A}
.scroll{height:100%;overflow:auto;max-width:1100px}
.stats{width:auto;margin-bottom:18px} .stats th{font-weight:400;color:#6B7280;font-size:11.5px;text-align:left;padding:0 36px 2px 0}
.stats td{font-size:22px;font-weight:600;letter-spacing:-.01em;padding:0 36px 6px 0}
.run,.memo{background:#fff;border:1px solid #E6E8EB;border-radius:8px;border-collapse:separate;border-spacing:0;overflow:hidden}
.run th,.memo th{text-align:left;font-size:11.5px;font-weight:500;color:#6B7280;border-bottom:1px solid #E6E8EB;padding:9px 14px}
.run td,.memo td{padding:8px 14px;border-bottom:1px solid #F0F1F3;vertical-align:top}
td.tc{width:54px;color:#9CA3AF} td.ka{width:76px;font-weight:500} .hits{color:#9CA3AF;font-size:12px;margin-left:6px}
tr.sub td{background:#FAFAFB;font-weight:600} tr.rej td{background:#FFFBEB}
.memo{max-width:900px} td.mv{font-weight:600;white-space:nowrap}
.foot{padding:0 28px 10px;font-size:11px;color:#9CA3AF}
.dochead{align-items:center}.dtools{display:flex;align-items:center;gap:10px}#q{height:26px;width:210px;border:1px solid #E6E8EB;border-radius:6px;padding:0 8px;font:inherit;font-size:12px;color:#111827;background:#fff;outline:none}#q:focus{border-color:#2563EB}#qn{min-width:54px;font-variant-numeric:tabular-nums}.hit{background:#DBEAFE;border-radius:2px}.hit.cur{background:#93C5FD}.note a{color:#2563EB;text-decoration:none}</style></head><body>
<div class="appbar"><span class="app">Deal underwriting agent</span><span class="crumb">Source check: PTC Inc.</span></div>
<header><div class="hrow"><div class="ttl">Schneider Electric buys PTC</div><table class="facts">__FACTS__</table></div>
<nav><span class="tab act" data-p="values">Terms and sources</span><span class="tab" data-p="run">Agent run</span><span class="tab" data-p="memo">Pricing memo</span></nav></header>
<div class="pane" id="p-values"><div class="split">
<div class="left"><p class="note">__NOTE__</p><div class="tw"><table class="terms"><thead><tr><th>Term</th><th>Value</th><th>Section</th><th></th></tr></thead><tbody>__TRS__</tbody></table></div></div>
<div class="right">__DETS__<div class="dochead"><span id="docname"></span><span class="dtools"><input id="q" type="search" placeholder="Search this document" autocomplete="off"><span id="qn"></span><a id="doclink" target="_blank" rel="noopener" href="#">Original on SEC.gov</a></span></div>
<div class="docwrap"><div class="rail" id="rail">__TICKS__</div><div class="doc" id="doc-ag">__AG__</div><div class="doc" id="doc-pr" hidden>__PR__</div></div></div>
</div></div>
<div class="pane" id="p-run" hidden><div class="scroll"><table class="stats">__STATS__</table>
<table class="run"><thead><tr><th>Call</th><th>Action</th><th>What the agent did</th></tr></thead><tbody>__TL__</tbody></table></div></div>
<div class="pane" id="p-memo" hidden><div class="scroll"><table class="memo"><thead><tr><th>Measure</th><th>Value</th><th>Basis</th></tr></thead><tbody>__MEMO__</tbody></table><p class="note" style="margin-top:10px">__MEMONOTE__</p></div></div>
<div class="foot">Source(s): SEC EDGAR (Exhibits 2.1 and 99.1 to PTC’s 8-K of October 5, 2026); recorded agent run on the PTC deal; own analysis.</div>
<script>
const URLS={ag:"__URLAG__",pr:"__URLPR__"},NAMES={ag:"Merger agreement (Exhibit 2.1), full text",pr:"Press release (Exhibit 99.1), full text"};
const rows=[...document.querySelectorAll('tr.term')];let curDoc='';
let showDoc=function(d){if(curDoc===d)return;curDoc=d;['ag','pr'].forEach(x=>document.getElementById('doc-'+x).hidden=x!==d);
document.getElementById('rail').style.visibility=d==='ag'?'visible':'hidden';
document.getElementById('docname').textContent=NAMES[d];document.getElementById('doclink').href=URLS[d];};
function sel(i){const r=rows.find(x=>x.dataset.i===i);if(!r)return;
rows.forEach(x=>x.classList.toggle('act',x===r));
document.querySelectorAll('.det').forEach(d=>d.hidden=d.dataset.i!==i);
document.querySelectorAll('mark.on,.tick.on').forEach(x=>x.classList.remove('on'));
const d=r.dataset.doc;if(d){showDoc(d);const m=document.getElementById(r.dataset.m);
if(m){document.querySelectorAll('#doc-'+d+' mark[data-i="'+m.dataset.i+'"]').forEach(x=>x.classList.add('on'));m.scrollIntoView({block:'center'});}
const t=document.querySelector('.tick[data-m="'+r.dataset.m+'"]');if(t)t.classList.add('on');}
r.scrollIntoView({block:'nearest'});}
rows.forEach(r=>r.addEventListener('click',()=>sel(r.dataset.i)));
document.querySelectorAll('.tick').forEach(t=>t.addEventListener('click',()=>{const r=rows.find(x=>x.dataset.m===t.dataset.m);if(r)sel(r.dataset.i);}));
document.querySelectorAll('.doc mark').forEach(mk=>mk.addEventListener('click',()=>{const id=mk.closest('.doc').id.slice(4)+'-'+mk.dataset.i;const r=rows.find(x=>x.dataset.m===id);if(r)sel(r.dataset.i);}));
document.addEventListener('keydown',e=>{if(document.getElementById('p-values').hidden||e.target.tagName==='INPUT')return;const i=rows.findIndex(x=>x.classList.contains('act'));
if(e.key==='ArrowDown'&&i<rows.length-1){sel(rows[i+1].dataset.i);e.preventDefault();}
if(e.key==='ArrowUp'&&i>0){sel(rows[i-1].dataset.i);e.preventDefault();}});
document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('act',x===t));
['values','run','memo'].forEach(p=>document.getElementById('p-'+p).hidden=p!==t.dataset.p);}));
showDoc('ag');if(rows.length)sel(rows[0].dataset.i);
const q=document.getElementById('q'),qn=document.getElementById('qn');let hits=[],hi=-1;
function clearHits(){document.querySelectorAll('.hit').forEach(h=>{const p=h.parentNode;p.replaceChild(document.createTextNode(h.textContent),h);p.normalize();});hits=[];hi=-1;}
function go(n){if(!hits.length)return;if(hi>=0)hits[hi].classList.remove('cur');hi=(n+hits.length)%hits.length;hits[hi].classList.add('cur');hits[hi].scrollIntoView({block:'center'});qn.textContent=(hi+1)+' of '+hits.length;}
function search(){clearHits();const t=q.value.trim().toLowerCase();if(t.length<2){qn.textContent='';return;}
const root=document.getElementById('doc-'+curDoc),w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[];while(w.nextNode())nodes.push(w.currentNode);
for(const nd of nodes){const low=nd.nodeValue.toLowerCase();let p=low.indexOf(t);if(p<0)continue;const f=document.createDocumentFragment();let last=0;
while(p>=0&&hits.length<1000){f.appendChild(document.createTextNode(nd.nodeValue.slice(last,p)));const h=document.createElement('span');h.className='hit';h.textContent=nd.nodeValue.slice(p,p+t.length);f.appendChild(h);hits.push(h);last=p+t.length;p=low.indexOf(t,last);}
f.appendChild(document.createTextNode(nd.nodeValue.slice(last)));nd.parentNode.replaceChild(f,nd);}
if(hits.length)go(0);else qn.textContent='0 hits';}
q.addEventListener('input',search);q.addEventListener('keydown',e=>{if(e.key==='Enter'){go(hi+(e.shiftKey?-1:1));e.preventDefault();}});
const _showDoc=showDoc;showDoc=function(d){const ch=curDoc!==d;_showDoc(d);if(ch&&q.value){search();}};
document.getElementById('csv').addEventListener('click',e=>{e.preventDefault();const esc=x=>'"'+String(x).replace(/\\s+/g,' ').trim().replace(/"/g,'""')+'"';
const out=[['Term','Value','Status','Section','Source','Quote'].map(esc).join(',')];
rows.forEach(r=>{const det=document.querySelector('.det[data-i="'+r.dataset.i+'"]');const d=r.dataset.doc;let quote='';
if(d){const m=document.getElementById(r.dataset.m);if(m)quote=[...document.querySelectorAll('#doc-'+d+' mark[data-i="'+m.dataset.i+'"]')].map(x=>x.textContent).join(' ');}
const src=d?det.querySelector('.dt td').textContent:'';
out.push([r.cells[0].textContent,d?det.querySelector('.dv').textContent:'',d?'Quote checked':'Not stated',r.cells[2].textContent,src,quote].map(esc).join(','));});
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+out.join('\\r\\n')],{type:'text/csv'}));a.download='PTC_deal_record.csv';document.body.appendChild(a);a.click();a.remove();});
</script></body></html>"""

page = (PAGE.replace("__FACTS__", facts_html).replace("__NOTE__", note).replace("__TRS__", "".join(trs)).replace("__DETS__", "".join(dets))
        .replace("__TICKS__", ticks).replace("__AG__", ag_html).replace("__PR__", pr_html).replace("__STATS__", stat_html)
        .replace("__TL__", "".join(tl)).replace("__MEMO__", memo_html).replace("__MEMONOTE__", memo_note)
        .replace("__URLAG__", URL_AG).replace("__URLPR__", URL_PR))
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(page)
print("values", n, "ag", n_ag, "pr", n_pr, "open", len(open_f), "ag marks", len(ag_spans), "pr marks", len(pr_spans), "steps", len(tl))
