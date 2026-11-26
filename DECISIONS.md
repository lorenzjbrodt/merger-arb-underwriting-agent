# Decisions

Every choice made while building the agent without asking, with the reason. Newest last.

## Setup

1. **Plain Python package `mua`** (merger underwriting agent), no LangChain or LangGraph. The orchestration is a
   few functions; the LLM only reads and writes, and all arithmetic is in code.
2. **Key handling.** `PARLEY_API_KEY` sits in `.env` (git-ignored, mode 600) and in one line of `~/.zshrc`. The code
   takes the first *well-formed* key from: `PARLEY_API_KEY` in the environment, `PARLEY_API_KEY` in `.env`,
   `ANTHROPIC_API_KEY`. Why: a terminal opened before the fix still holds the old placeholder `sk-parley-…`, which
   must be skipped, not sent. A Parley key always goes to `https://parley.api.mit.edu`, whatever
   `ANTHROPIC_BASE_URL` says (`MUA_BASE_URL` overrides): Claude Code sets `ANTHROPIC_BASE_URL` in its own shells,
   and the first probe went to the wrong host with the placeholder key (401, no real key sent).
3. **SDK.** `anthropic` 2.14 (latest). It sends API version `2026-10-21` and the key as a Bearer token; the client
   also sends `X-Api-Key` for Parley keys, since gateways may read that header. No sampling parameters
   (`temperature`) are used anywhere, so nothing depends on the old API version.
4. **Parley probe** (`scripts/probe_models.py`, results in `results/parley_probe.json`, total cost $0.014):

   | Model | Text | Tool use (call, tool result, answer) | Prompt caching | Latency of a 4-token reply |
   |---|---|---|---|---|
   | claude-haiku-5-5 | works | works | works (7,454 tokens read on the 2nd call) | 1.9 s |
   | claude-haiku-4-5 | works | works | works (4,809 tokens read) | 1.6 s |
   | claude-sonnet-5-5 | works | works | not tested | 1.6 s |

   Defaults: **extraction = claude-haiku-5-5** (the cheapest working Haiku, $0.10/$0.50 per million tokens);
   **memo = claude-sonnet-5-5**. Both configurable (`MUA_EXTRACT_MODEL`, `MUA_MEMO_MODEL`). Because tool use works
   through Parley, v3 is a real tool-using agent, not a code-driven imitation.
5. **Budget guard.** Every call is priced from its token usage at the list prices given for the project (Haiku 4.5
   $1/$5, Haiku 5.5 $0.10/$0.50, Sonnet 5.5 $2/$10 per million tokens in/out), plus Anthropic's published long-prompt
   rate for Haiku 5.5 above 100K prompt tokens ($0.50/$2.50) and cache writes at 1.25x / reads at 0.1x the input
   price. Calls are logged to `data/logs/llm_calls.jsonl`, which is the ledger; a call is refused before it is sent
   if ledger + estimate would exceed $4 (`MUA_BUDGET_USD`). Every response is cached on disk under
   `data/llm_cache/<model>/` keyed by the SHA-256 of the full request, so reruns are free.
6. **SEC User-Agent.** The SEC asks automated clients for a name and contact address. A privacy guard in this
   build environment refuses to write the account's e-mail address into code or config files, so the code reads
   `SEC_USER_AGENT` from the environment or `.env` and otherwise sends a generic client name. With the generic name,
   `data.sec.gov` (submissions, XBRL) and `efts.sec.gov` (full-text search) answer, but `www.sec.gov` (the filing
   documents themselves) returns 403. Consequence and fallback: decision 7. The one-line fix is in STATUS.md.
7. **Local mirror of public filings.** Project 1 downloaded the announcement filings (8-K, 425, SC TO-C, SC 14D9,
   DEFA14A, with EX-2.* and EX-99.*) for its deals; its cache holds merger agreements for 303 deals announced in
   2024-2025. These are public SEC documents, not licensed data. `mua.edgar` reads that cache read-only as a mirror
   (`MUA_P1_ROOT`, default `../merger-arb`) before it tries `www.sec.gov`, and copies what it uses into this repo's
   git-ignored `data/edgar_cache/`. Live download from `www.sec.gov` works as soon as `SEC_USER_AGENT` is set.
8. **Commit guard.** `scripts/hooks/pre-commit` (enabled with `git config core.hooksPath scripts/hooks`) blocks
   `.env*` (except `.env.example`), `data/`, `models/local/`, `*.parquet`, `*.pkl`, `*.pickle`, `*.joblib`, `*.npz`,
   `*.xls*`, CSV files over 100 rows not listed in `.csv-allowlist`, and any staged text that looks like an API key.
