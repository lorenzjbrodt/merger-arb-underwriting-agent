"""extract_terms: the agent step, as a version ladder that runs on the same deal.

  v0  model alone     the deal name only, no documents (shows what the model makes up)
  v1  long context    the press release and the whole agreement in one prompt, passages marked [S1]..[Sn]
  v2  retrieval       one query per field in contract vocabulary, hybrid retrieval, top-k passages with [S1]..
                      markers; cite or abstain
  v3  agent           tools search_agreement / read_section / submit_terms; the model decides what to read; the
                      verifier checks the submission and failed fields go back to the model once with the reason,
                      the rest are flagged for human review
Every version's output goes through the same verifier against the same documents.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from . import config as C
from . import llm
from .chunking import Chunk, resolve
from .retrieval import Retriever
from .schema import AGENT, FIELDS, NAMES, SYSTEM, SYSTEM_V0, TOOLS
from .verifier import failures_message, verify

VERSIONS = {"v0": "Model alone (deal name only)", "v1": "Long context (whole agreement in the prompt)",
            "v2": "Retrieval (one query per field, cite or abstain)", "v3": "Agent (search, read, submit; verifier retry)"}
TOP_K = 3
MAX_PASSAGES = 40
MAX_TURNS = 40


@dataclass
class Deal:
    cik: str
    company: str
    announce_date: str
    chunks: list[Chunk]
    meta: dict = field(default_factory=dict)
    pr_text: str = ""

    @property
    def by_id(self) -> dict[str, Chunk]:
        return {c.id: c for c in self.chunks}


@dataclass
class Tally:
    calls: list[dict] = field(default_factory=list)

    def add(self, r: llm.Reply, tag: str) -> None:
        self.calls.append({"tag": tag, **r.summary()})

    def totals(self) -> dict:
        tin = sum(c["input_tokens"] + c["cache_read_input_tokens"] + c["cache_creation_input_tokens"] for c in self.calls)
        return {"llm_calls": len(self.calls), "input_tokens": tin, "output_tokens": sum(c["output_tokens"] for c in self.calls),
                "cache_read_tokens": sum(c["cache_read_input_tokens"] for c in self.calls),
                "cost_usd": round(sum(c["cost_usd"] for c in self.calls), 6),
                "llm_seconds": round(sum(c["seconds"] for c in self.calls), 2),
                "cached_calls": sum(1 for c in self.calls if c["cached"])}


def _passage(n: int, c: Chunk) -> str:
    return f"[S{n}] {c.label}\n{c.text}"


def _fields_from(reply: llm.Reply) -> tuple[dict | None, str | None]:
    try:
        obj = llm.parse_json(reply.text)
    except ValueError as e:
        return None, f"no JSON in the reply ({e})"
    f = obj.get("fields", obj) if isinstance(obj, dict) else None
    return (f if isinstance(f, dict) else None), None


def _deal_line(deal: Deal) -> str:
    return f"{deal.company} (SEC CIK {int(deal.cik)}), merger agreement announced on {deal.announce_date}"


def run_v0(deal: Deal, model: str, effort: str, t: Tally) -> dict:
    user = f"Deal: {_deal_line(deal)}. What are its key terms?"
    r = llm.call(model, [{"role": "user", "content": user}], system=SYSTEM_V0, max_tokens=6000, effort=effort, tag="v0")
    t.add(r, "v0")
    fields, err = _fields_from(r)
    return {"fields": fields, "error": err, "prompt_chars": len(SYSTEM_V0) + len(user), "trace": [{"step": "answer", "text": r.text[:4000]}]}


def run_v1(deal: Deal, model: str, effort: str, t: Tally) -> dict:
    order = [c for c in deal.chunks if c.doc == "press_release"] + [c for c in deal.chunks if c.doc == "agreement"]
    limit = int(C.CONTEXT_LIMIT.get(model, 200_000) * 0.85 * 3.6) - len(SYSTEM)
    blocks, used, dropped = [], 0, 0
    for n, c in enumerate(order, 1):
        b = _passage(n, c)
        if used + len(b) > limit:
            dropped += 1
            continue
        blocks.append(b); used += len(b) + 7
    markers = {f"S{n}": c.id for n, c in enumerate(order, 1)}
    user = ("The press release and the merger agreement, passage by passage:\n\n" + "\n\n---\n\n".join(blocks) +
            f"\n\n---\n\nDeal: {_deal_line(deal)}. Fill every field.")
    r = llm.call(model, [{"role": "user", "content": user}], system=SYSTEM, max_tokens=8000, effort=effort, tag="v1")
    t.add(r, "v1")
    fields, err = _fields_from(r)
    note = [f"{dropped} passages did not fit the context window and were left out"] if dropped else []
    return {"fields": fields, "error": err, "markers": markers, "prompt_chars": len(SYSTEM) + len(user), "notes": note,
            "trace": [{"step": "prompt", "passages": len(blocks), "chars": len(user)}]}


def run_v2(deal: Deal, model: str, effort: str, t: Tally, retriever: Retriever | None = None) -> dict:
    R = retriever or Retriever(deal.chunks)
    picked: list[str] = []
    per_field = {}
    for f in FIELDS:
        hits = R.search(f.query, k=TOP_K, doc="press_release" if f.source == "press_release" else None)
        per_field[f.name] = [{"id": h["id"], "label": h["label"], "rank_tfidf": h["rank_tfidf"], "rank_embedding": h["rank_embedding"]}
                             for h in hits]
        for h in hits:
            if h["id"] not in picked:
                picked.append(h["id"])
    picked = picked[:MAX_PASSAGES]
    by = deal.by_id
    markers = {f"S{n}": cid for n, cid in enumerate(picked, 1)}
    user = ("Passages retrieved for these fields (one search per field):\n\n" +
            "\n\n---\n\n".join(_passage(n, by[cid]) for n, cid in enumerate(picked, 1)) +
            f"\n\n---\n\nDeal: {_deal_line(deal)}. Fill every field from these passages only; where they do not state a term, "
            "return null for it.")
    r = llm.call(model, [{"role": "user", "content": user}], system=SYSTEM, max_tokens=8000, effort=effort, tag="v2")
    t.add(r, "v2")
    fields, err = _fields_from(r)
    return {"fields": fields, "error": err, "markers": markers, "retrieved": per_field, "method": R.method,
            "prompt_chars": len(SYSTEM) + len(user), "trace": [{"step": "retrieve", "field": k, "hits": v} for k, v in per_field.items()]}


def _merge(first: dict | None, second: dict | None, v1: dict | None, v2: dict | None) -> tuple[dict, dict]:
    """Per field, the second submission if it passes, else the first if it passed, else the second."""
    out, src = {}, {}
    for n in NAMES:
        a = (first or {}).get(n)
        b = (second or {}).get(n)
        sa = v1["fields"][n]["status"] if v1 else None
        sb = v2["fields"][n]["status"] if v2 else None
        if second is None:
            out[n], src[n] = a, "submission 1"
        elif sb == "pass" or sa != "pass":
            out[n], src[n] = b, "submission 2"
        else:
            out[n], src[n] = a, "submission 1 (kept: passed)"
    return out, src


def run_v3(deal: Deal, model: str, effort: str, t: Tally, retriever: Retriever | None = None) -> dict:
    R = retriever or Retriever(deal.chunks)
    by = deal.by_id
    messages = [{"role": "user", "content": f"Deal: {_deal_line(deal)}. Extract every field. Start by searching the agreement."}]
    trace, subs, verdicts, done, nudged = [], [], [], False, False
    for turn in range(MAX_TURNS):
        r = llm.call(model, messages, system=AGENT, tools=TOOLS, max_tokens=12000, effort=effort, tag=f"v3:{turn}",
                     extra={"cache_control": {"type": "ephemeral"}})
        t.add(r, f"v3:{turn}")
        messages.append(llm.assistant_turn(r))
        if r.text.strip():
            trace.append({"step": "note", "turn": turn, "text": r.text.strip()[:600]})
        if not r.tool_uses:
            if r.stop_reason == "max_tokens" or nudged:
                break
            nudged = True
            messages.append({"role": "user", "content": "Call submit_terms now with every field."})
            continue
        results = []
        for tu in r.tool_uses:
            name, inp = tu["name"], tu.get("input") or {}
            if name == "search_agreement":
                k = max(1, min(int(inp.get("k", 5) or 5), 8))
                hits = R.search(str(inp.get("query", "")), k=k)
                content = json.dumps([{"id": h["id"], "label": h["label"], "opening": h["snippet"][:200]} for h in hits])
                trace.append({"step": "search", "turn": turn, "query": inp.get("query"), "hits": [h["id"] for h in hits],
                              "labels": [h["label"] for h in hits]})
            elif name == "read_section":
                cid = str(inp.get("id", "")).strip()
                c = by.get(cid) or next(iter(resolve(cid, deal.chunks)), None)
                if c is None:
                    content = f"No passage with id {cid!r}. Use ids returned by search_agreement."
                    trace.append({"step": "read", "turn": turn, "id": cid, "label": "(not found)"})
                else:
                    nxt = by.get(f"{c.id.split('-p')[0]}-p{c.part + 1}") if c.part < c.parts else None
                    content = f"[{c.id}] {c.label}\n{c.text}" + (f"\n\n(Continues in passage {nxt.id}.)" if nxt else "")
                    trace.append({"step": "read", "turn": turn, "id": c.id, "label": c.label})
            elif name == "submit_terms":
                fields = inp.get("fields") if isinstance(inp.get("fields"), dict) else {k: v for k, v in inp.items() if k in NAMES}
                v = verify(fields, deal.chunks)
                subs.append(fields); verdicts.append(v)
                failed = [n for n, x in v["fields"].items() if x["status"] == "fail"]
                trace.append({"step": "submit", "turn": turn, "n": len(subs), "pass": v["summary"]["pass"],
                              "fail": failed, "not_stated": v["summary"]["not_stated"]})
                if not failed or len(subs) >= 2:
                    content, done = "Accepted. Thank you.", True
                else:
                    content = failures_message(v)
                    trace.append({"step": "verifier_feedback", "turn": turn, "text": content})
            else:
                content = f"Unknown tool {name}."
            results.append({"type": "tool_result", "tool_use_id": tu["id"], "content": content})
        messages.append({"role": "user", "content": results})
        if done:
            break
    if not subs:
        return {"fields": None, "error": "the agent did not submit", "trace": trace, "turns": len(t.calls)}
    fields, src = _merge(subs[0], subs[1] if len(subs) > 1 else None, verdicts[0], verdicts[1] if len(verdicts) > 1 else None)
    return {"fields": fields, "error": None, "trace": trace, "submissions": len(subs), "field_source": src,
            "first_submission_summary": verdicts[0]["summary"], "turns": sum(1 for c in t.calls if c["tag"].startswith("v3"))}


RUNNERS = {"v0": run_v0, "v1": run_v1, "v2": run_v2, "v3": run_v3}


def extract(version: str, deal: Deal, model: str | None = None, effort: str | None = None,
            retriever: Retriever | None = None) -> dict:
    """Run one version on one deal; verify; return the run record (fields, verifier result, cost, trace)."""
    model = model or C.EXTRACT_MODEL
    effort = effort or C.EXTRACT_EFFORT
    t = Tally()
    t0 = time.monotonic()
    kw = {"retriever": retriever} if version in ("v2", "v3") else {}
    try:
        out = RUNNERS[version](deal, model, effort, t, **kw)
    except llm.BudgetExceeded:
        raise
    except Exception as e:  # noqa: BLE001 - recorded, the pipeline continues
        out = {"fields": None, "error": f"{type(e).__name__}: {e}", "trace": []}
    wall = time.monotonic() - t0
    markers = out.get("markers")
    ver = verify(out.get("fields"), deal.chunks, markers)
    return {"version": version, "label": VERSIONS[version], "model": model, "effort": effort, **out,
            "verify": ver, "usage": {**t.totals(), "wall_seconds": round(wall, 2)}, "calls": t.calls}
