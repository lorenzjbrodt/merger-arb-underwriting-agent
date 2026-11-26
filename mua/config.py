"""Paths, model defaults, list prices and the budget cap. Everything else reads from here."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:                                      # .env holds PARLEY_API_KEY and, optionally, SEC_USER_AGENT
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env", override=False)
except ImportError:
    pass

DATA = ROOT / "data"                      # git-ignored: EDGAR cache, LLM cache, logs, local runs
EDGAR_CACHE = DATA / "edgar_cache"
LLM_CACHE = DATA / "llm_cache"
LOGS = DATA / "logs"
RUNS = DATA / "runs"
MODELS = ROOT / "models"                  # committed: coefficients, constants, the synthetic stand-in
MODELS_LOCAL = MODELS / "local"           # git-ignored: the timing model trained on licensed P1 data
REPLAYS = ROOT / "replays"                # committed: recorded runs replayed without a key or network
RESULTS = ROOT / "results"
EVAL = ROOT / "eval"

# Project 1 (read only): used for local training and evaluation, never copied into this repo
P1_ROOT = Path(os.environ.get("MUA_P1_ROOT", str(ROOT.parent / "merger-arb")))

PARLEY_URL = "https://parley.api.mit.edu"   # MIT's gateway; sk-parley-... keys go here

# Models (configurable through the environment). Chosen from the probe in DECISIONS.md.
EXTRACT_MODEL = os.environ.get("MUA_EXTRACT_MODEL", "claude-haiku-5-5")
MEMO_MODEL = os.environ.get("MUA_MEMO_MODEL", "claude-sonnet-5-5")
EXTRACT_EFFORT = os.environ.get("MUA_EXTRACT_EFFORT", "low")
MEMO_EFFORT = os.environ.get("MUA_MEMO_EFFORT", "low")

# List prices, USD per million tokens (input, output). Haiku 5.5 bills prompts over 100K tokens
# at the long-context rate. Cache writes cost 1.25x input, cache reads 0.1x input.
PRICES = {
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
}
LONG_CONTEXT = {"claude-haiku-5-5": (100_000, (0.50, 2.50))}
CONTEXT_LIMIT = {"claude-haiku-4-5": 200_000, "claude-haiku-5-5": 1_000_000, "claude-sonnet-5-5": 1_000_000}

# Cap on estimated LLM spend across every run on this machine (the ledger in data/logs). Not a fixed project budget:
# it protects the reserve the PM wants left on the Parley account (2026-11-25: ~$26.70 balance, keep >= $8 unspent).
BUDGET_USD = float(os.environ.get("MUA_BUDGET_USD", "20.0"))

# SEC EDGAR asks automated clients to identify themselves ("Name contact-address"). Set
# SEC_USER_AGENT in the environment or in .env; without it a generic client name is sent.
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "").strip() or "merger-arb-underwriting-agent/0.1 (academic research)"
SEC_MAX_PER_SEC = 4.5                     # SEC limit is 10/s; the project rule is at most 5/s

for _d in (DATA, EDGAR_CACHE, LLM_CACHE, LOGS, RUNS):
    _d.mkdir(parents=True, exist_ok=True)
