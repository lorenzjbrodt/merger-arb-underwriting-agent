"""One door to the model: MIT Parley through the Anthropic SDK.

Every call is
  - cached on disk, keyed by a hash of (model, request), so a rerun costs nothing;
  - priced from its token usage and the list prices in config.PRICES;
  - logged (tokens, cost, seconds) to data/logs/llm_calls.jsonl, which is also the budget ledger;
  - refused before it is sent if the ledger plus a cost estimate would pass config.BUDGET_USD.

The key comes from PARLEY_API_KEY (environment or .env) or ANTHROPIC_API_KEY. A Parley key
(sk-parley-...) is sent to Parley's address. The key is never printed or logged.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from . import config as C

LEDGER = C.LOGS / "llm_calls.jsonl"
_lock = threading.Lock()


class NoKey(RuntimeError):
    pass


class BudgetExceeded(RuntimeError):
    pass


class LLMError(RuntimeError):
    pass


_KEY_RE = re.compile(r"^sk-[A-Za-z0-9_\-]{20,}$")


def load_key() -> str | None:
    """First well-formed key of: PARLEY_API_KEY (environment), PARLEY_API_KEY (.env), ANTHROPIC_API_KEY.
    A placeholder such as "sk-parley-..." left in an old shell is skipped rather than sent."""
    dot = {}
    try:
        from dotenv import dotenv_values
        dot = dotenv_values(C.ROOT / ".env") if (C.ROOT / ".env").exists() else {}
    except ImportError:
        pass
    for cand in (os.environ.get("PARLEY_API_KEY"), dot.get("PARLEY_API_KEY"), os.environ.get("ANTHROPIC_API_KEY"),
                 dot.get("ANTHROPIC_API_KEY")):
        if cand and _KEY_RE.match(cand.strip()):
            return cand.strip()
    return None


def has_key() -> bool:
    return load_key() is not None


_client = None


def client():
    """Anthropic client pointed at Parley for a Parley key."""
    global _client
    if _client is not None:
        return _client
    key = load_key()
    if not key:
        raise NoKey("no PARLEY_API_KEY or ANTHROPIC_API_KEY (environment or .env)")
    import anthropic
    try:                                   # python.org builds on macOS ship without system CAs
        import certifi
        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    except ImportError:
        pass
    # A Parley key only works through Parley, whatever ANTHROPIC_BASE_URL says (MUA_BASE_URL overrides).
    base = os.environ.get("MUA_BASE_URL") or (C.PARLEY_URL if key.startswith("sk-parley-")
                                               else os.environ.get("ANTHROPIC_BASE_URL") or None)
    headers = {"X-Api-Key": key} if key.startswith("sk-parley-") else None   # gateways may read X-Api-Key
    _client = anthropic.Anthropic(api_key=key, base_url=base, default_headers=headers, max_retries=2,
                                  timeout=anthropic.Timeout(600.0, connect=10.0))
    return _client


# ------------------------------------------------------------------ cost
def cost_usd(model: str, usage: dict) -> float:
    pin, pout = C.PRICES.get(model, (2.0, 10.0))
    fresh = usage.get("input_tokens", 0) or 0
    cw = usage.get("cache_creation_input_tokens", 0) or 0
    cr = usage.get("cache_read_input_tokens", 0) or 0
    if model in C.LONG_CONTEXT and fresh + cw + cr > C.LONG_CONTEXT[model][0]:
        pin, pout = C.LONG_CONTEXT[model][1]
    out = usage.get("output_tokens", 0) or 0
    return (fresh * pin + cw * pin * 1.25 + cr * pin * 0.10 + out * pout) / 1e6


def spent() -> float:
    """Total estimated spend of all live calls in the ledger."""
    if not LEDGER.exists():
        return 0.0
    tot = 0.0
    for line in LEDGER.read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("live"):
            tot += float(r.get("cost_usd", 0.0))
    return tot


def _estimate(model: str, payload: dict) -> float:
    n_in = len(json.dumps(payload.get("messages", ""))) / 3.5 + len(json.dumps(payload.get("system", ""))) / 3.5 \
        + len(json.dumps(payload.get("tools", ""))) / 3.5
    n_out = min(int(payload.get("max_tokens", 4000)), 3000)
    return cost_usd(model, {"input_tokens": int(n_in), "output_tokens": n_out})


def _log(rec: dict) -> None:
    with _lock:
        with open(LEDGER, "a") as fh:
            fh.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------ call
@dataclass
class Reply:
    model: str
    content: list[dict]                  # content blocks as plain dicts (text, tool_use, thinking)
    stop_reason: str | None
    usage: dict
    cost_usd: float                      # cost of the original live call (also reported on a cache hit)
    seconds: float                       # latency of the original live call
    cached: bool
    key: str
    extra: dict = field(default_factory=dict)

    @property
    def text(self) -> str:
        return "".join(b.get("text", "") for b in self.content if b.get("type") == "text")

    @property
    def tool_uses(self) -> list[dict]:
        return [b for b in self.content if b.get("type") == "tool_use"]

    def summary(self) -> dict:
        return {"model": self.model, "input_tokens": self.usage.get("input_tokens", 0),
                "output_tokens": self.usage.get("output_tokens", 0),
                "cache_read_input_tokens": self.usage.get("cache_read_input_tokens", 0) or 0,
                "cache_creation_input_tokens": self.usage.get("cache_creation_input_tokens", 0) or 0,
                "cost_usd": round(self.cost_usd, 6), "seconds": round(self.seconds, 2), "cached": self.cached,
                "stop_reason": self.stop_reason}


def _block_dict(b: Any) -> dict:
    d = b.model_dump(exclude_none=True) if hasattr(b, "model_dump") else dict(b)
    return d


def call(model: str, messages: list[dict], system: str | None = None, tools: list[dict] | None = None,
         max_tokens: int = 8000, effort: str | None = None, tag: str = "", use_cache: bool = True,
         extra: dict | None = None) -> Reply:
    """One Messages API call with cache, cost log and budget guard."""
    payload: dict[str, Any] = {"model": model, "max_tokens": max_tokens, "messages": messages}
    if system:
        payload["system"] = system
    if tools:
        payload["tools"] = tools
    if effort and model != "claude-haiku-4-5":
        payload["output_config"] = {"effort": effort}
    if extra:
        payload.update(extra)
    key = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    path = C.LLM_CACHE / model / f"{key[:2]}" / f"{key}.json"
    if use_cache and path.exists():
        r = json.loads(path.read_text())
        _log({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "tag": tag, "model": model, "key": key[:16], "live": False,
              "cost_usd": 0.0, "cost_if_live": r["cost_usd"], "usage": r["usage"], "seconds": 0.0})
        return Reply(model, r["content"], r.get("stop_reason"), r["usage"], r["cost_usd"], r["seconds"], True, key)

    est = _estimate(model, payload)
    already = spent()
    if already + est > C.BUDGET_USD:
        raise BudgetExceeded(f"budget cap ${C.BUDGET_USD:.2f}: spent ${already:.4f}, this call ~${est:.4f}")
    import anthropic
    t0 = time.monotonic()
    try:
        if max_tokens > 16000:
            with client().messages.stream(**payload) as stream:
                resp = stream.get_final_message()
        else:
            resp = client().messages.create(**payload)
    except anthropic.APIStatusError as e:
        _log({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "tag": tag, "model": model, "live": True, "cost_usd": 0.0,
              "error": f"{e.status_code}: {str(e.message)[:300]}"})
        raise LLMError(f"{model}: HTTP {e.status_code}: {str(e.message)[:300]}") from e
    except anthropic.APIConnectionError as e:
        raise LLMError(f"{model}: connection error: {e}") from e
    secs = time.monotonic() - t0
    u = resp.usage
    usage = {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
             "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0,
             "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0}
    cost = cost_usd(model, usage)
    content = [_block_dict(b) for b in resp.content]
    rec = {"model": model, "content": content, "stop_reason": resp.stop_reason, "usage": usage, "cost_usd": cost,
           "seconds": secs, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    _log({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "tag": tag, "model": model, "key": key[:16], "live": True,
          "cost_usd": cost, "usage": usage, "seconds": round(secs, 2), "stop_reason": resp.stop_reason})
    return Reply(model, content, resp.stop_reason, usage, cost, secs, False, key)


def assistant_turn(reply: Reply) -> dict:
    """The assistant message to append to the conversation (blocks passed back unchanged)."""
    return {"role": "assistant", "content": reply.content}


def parse_json(text: str) -> Any:
    """The first JSON object in a reply (tolerates ```json fences and prose around it)."""
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    start = t.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(t)):
            ch = t[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(t[start:i + 1])
                    except json.JSONDecodeError:
                        break
        start = t.find("{", start + 1)
    raise ValueError("no JSON object in the reply")
