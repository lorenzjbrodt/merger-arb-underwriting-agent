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
   and the first probe went to the wrong host with the placeholder key (401, no real key sent). The key was never
   printed in full; one masked check of `~/.zshrc` showed its prefix and last two characters.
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

## Milestone 1: the pipeline

9. **Finding the announcement.** `find_filings` takes the target's 8-Ks with Item 1.01 (closest to the given date, or the
   most recent), keeps the first whose EX-2.x is titled as a merger agreement (not an amendment), takes the press
   release from an EX-99.x of the same filing (else of an 8-K/425/DEFA14A/SC TO-C filed within two days), and lists
   SC TO-T / SC 14D9 filings for tender offers as links. Ticker to CIK: `company_tickers.json` when reachable, else EDGAR's
   company search (efts), which works without a contact address.
10. **Chunking.** HTML to text with one line per block element and every Unicode space normalized (Kenvue's headings
    use U+202F). The operative text starts at the occurrence of the first section number with the most text after it
    (the table of contents repeats every heading a few lines apart), before the first signature block (exhibits restart
    their numbering). Headings in both styles (`Section 8.3 Title` and `8.3 Title`, titles wrapped onto the next line,
    top-level `SECTION 1. THE OFFER`) are candidates; index-table cross-references are dropped by a minimum gap of 60
    characters, and the kept headings are the longest increasing run of section numbers (a stray high cross-reference
    cannot block the rest). Long sections are split into parts of at most 3,500 characters at paragraph breaks;
    definition sections at the defined terms. Checked on all 302 cached 2024-2025 agreements: 293 split into sections
    (median 93 sections, 98.5% of the text covered); 7 more after a reflow pass for image-based filings whose text layer
    has no line breaks; 2 fall back to fixed passages ("Passage n"), so no agreement is ever dropped.
11. **Retrieval.** As in the Lecture 18 demo: TF-IDF (1-2 grams) and bge-small embeddings (fastembed) fused by
    reciprocal rank (k = 60), TF-IDF alone if the embedding model cannot load. The model files (~67 MB, public) are
    downloaded once from Hugging Face into `data/fastembed`; no deal data is sent anywhere for this.
12. **Fields.** 26 fields (the 19 I asked for, split where code needs the parts: cash per share, exchange ratio,
    unaffected price, reverse-fee trigger, outside-date extension, go-shop fee, agreement date, acquirer). Money is
    extracted in dollars *as written* (`1000000000`), never converted by the model; code converts. Dates as YYYY-MM-DD;
    a relative outside date ("12 months after the date of this Agreement") is kept as text and converted in code.
13. **Version ladder.** v0 gets the naive prompt of a weekend prototype (no cite-or-abstain rules), so it shows what the
    model makes up. v1-v3 share one rule block. v1: press release first, then every passage in document order, marked
    [S1]..[Sn]. v2: one hybrid search per field in contract vocabulary, top 3, union capped at 40 passages, [S1]..
    markers by retrieval order; press-release-only fields (unaffected price, expected closing) search the press release.
    v3: native tool use (search_agreement, read_section, submit_terms); the verifier answers submit_terms; failed fields
    go back once with the reasons; after the second submission each field keeps the second value if it passes, else the
    first if that passed, else it is flagged for human review. Up to 40 turns; top-level prompt caching.
14. **Verifier.** Verbatim means: after normalizing whitespace, curly quotes and dashes, case-sensitive. The cited
    section is the whole section (all parts), since parts are only how the chunker split it. Every number and date in
    the value must appear in the quote (numbers written in words and "$1.0 billion" style amounts are read). A value
    of the wrong type fails. Grounding is checked, interpretation is not (see the failure examples).
15. **P(break).** P1's day-1 module chose its LightGBM day-1 model for the test period, but that model needs ten CRSP /
    Compustat / Hoberg-Phillips signals and P1's announcement-date score, none of which the agent can get at run time
    from public sources, and a tree model cannot be exported as a few coefficients. The agent therefore uses the other
    model of the same module, the day-1 **market logistic** on p_mkt and the clipped spread (P1 used it in 6 of 13
    years), refitted exactly as P1 fits it (1,257 training deals, 37 adverse breaks; test AUC 0.644 = P1's published
    0.644). Its three coefficients are in `models/p1_constants.json`. Without an unaffected price there is no p_mkt, so
    P(break) falls back to P1's historical adverse-break rate (3.15%), and the memo says so.
16. **Other P1 values** (ranking-test sample, 1,205 priced all-cash deals 2013-2025): P(topped) 1.41%, topping bump
    +14.95% over the day-1 spread, loss if it breaks 31.21% (P1's sizing value), mean days to a break 390 and to a
    topping bid 64. The expected annualized return follows P1's formula; days to close use the timing tool's median
    forecast minus the days already elapsed (P1's ranking used the log-normal mean; the median is what the PM sees).
17. **Timing tool.** LightGBM on log days with only public-at-announcement inputs: structure, consideration, deal
    size, industry (SIC), approvals, votes, financing condition, fees relative to deal size, outside-date months,
    go-shop, CVR, collar, the stated expected closing (lo / mid / hi days) and P1's seven FRED features. Trained on P1's
    2001-2018 deals with P1's own LLM-read terms as the stand-in for the agent's extraction (same documents, different
    reader: a train/serve difference to keep in mind). Grid of leaves x trees chosen by time-ordered CV on 2015-2018;
    80% interval from quantile models with split-conformal calibration on 2016-2018 (P1's recipe). Deal size at run
    time = offer value x shares outstanding from SEC XBRL (`dei:EntityCommonStockSharesOutstanding`). The stated closing
    is parsed in code (calendar and fiscal quarters and halves using the filer's fiscal year end, early/mid/late/end of
    year, "by", "within N months"). Target financials from XBRL were not added: P1 found market context adds nothing and
    the stated date carries most of the signal.
18. **Prices.** Target price: entered by the PM, else yfinance (latest close, or the close on the as-of date), else an
    *illustrative* price at P1's median day-1 spread (1.20%), only when asked (`--assume-spread`) and labelled as such
    in the memo, else none (the memo shows a sensitivity table). A quote implying a spread above 50% is rejected (it is
    the wrong security). A ticker printed in a buyer's press release counts as the target's only when the target's name
    stands right before it (the buyer's ticker comes first in a buyer's release: this was a real bug, see the failure
    analysis). Stooq returned 404 for the delisted tickers, so it is not used.
19. **Memo.** Code builds FACTS (every number already formatted) and renders the tables; Sonnet 5.5 writes only the
    summary, three risks with section ids, what would break the thesis and dated monitoring triggers (dates only from
    code-computed candidates: go-shop end, stated window, forecast date and interval, outside date). The check, as in
    the Lecture 16 compliance gate: every number in the prose must equal a FACTS number within the precision shown
    (section, form and rule references and counts up to 10 are not figures), cited sections must exist, dates must be
    candidates. Pass: ship; fail: one rewrite with the violations; fail again: human review.

## Milestones 2 and 3

20. **Three deals for Milestone 2**, all in the local mirror: Electronic Arts (all-cash one-step merger, $210, CFIUS,
    take-private financing), Cidara Therapeutics (tender offer by Merck, $221.50 cash), Kenvue (Kimberly-Clark, $3.50
    cash + 0.14625 shares, both shareholder votes, antitrust approvals). No pending 2026 deal could be used: 2026
    agreements need live `www.sec.gov` access (decision 6). All three have closed, so they are valued as of the first
    trading day after the announcement with an illustrative target price (decision 18); the acquirer price for Kenvue
    (KMB, still listed) is real.
21. **Evaluation deals** come from the same mirror, so they are 2024-2025 announcements; the three development deals
    and blank-check companies are excluded. Strata use a keyword heuristic that is only for sampling (stored as
    `stratum_hint`, explicitly not a label). The agent was run on all 20 deals before any label exists; the runs sit in
    `eval/runs/`, which the labeler should not open before labeling. Packets show plain keyword hits, never agent output.
22. **Closing dates** from EDGAR: the completion 8-K (Item 2.01 together with 3.01, 3.03, 5.01 or 5.03; its event date),
    else Form 25, else Form 15. Item 2.01 alone is not enough: targets also report their own acquisitions and spin-offs.
23. **Verifier calibration after the first runs** (no LLM calls needed: `reverify` re-checks stored answers). Two rules
    were too strict and produced false alarms: (a) a quote cited to one part of a long section but found in another
    part of the same section now passes; (b) section cross-references in a free-text value ("termination under Section
    8.1(d)") no longer have to appear in the quote, since they are not deal figures. Amounts, dates and day counts still
    must. The recorded replays and the evaluation runs were re-verified with the final rules.
24. **"Not returned" is not "wrong".** When a reply has no parsable JSON (v0 on Kenvue answered in prose and declined to
    fill the schema), its fields count as *not returned*: they are excluded from "found" and from citation validity, and
    reported separately. A returned value that fails a check stays a failure.
25. **Evaluation spend.** v1 is the expensive rung: whole agreements run 110-190K tokens and Haiku 5.5 bills prompts over
    100K tokens at the long-context rate, about $0.10 per deal; v3 costs about $0.02 per deal thanks to prompt caching;
    v2 under $0.01. All four versions were run on all 20 evaluation deals under the session cap.
26. **Budget update (mine, mid-session).** The Parley account held about $26.70 and the $4 session cap was
    dropped; at least $8 must stay unspent for next week's final runs. The ledger guard is now $20 in total
    (`MUA_BUDGET_USD`; about $2.60 had been spent when the rule changed, so $20 leaves more than $8 of the balance).
    The response cache stays; only what changed is rerun.
27. **A meaning rule in the verifier.** Grounding alone let EA's 45-day "Window Shop Period" (the target may only answer
    unsolicited bids) pass as a go-shop. For the go-shop fields the verifier now fails a quote whose surrounding text or
    defined term is about a window-shop period, or that comes from the definition of a term that is not a go-shop term.
    Rules like this are cheap, deterministic and narrow; each one should come from an observed failure.
28. **What was rerun after the verifier changes** (decisions 23 and 27). On the demo deals the whole pipeline was rerun
    and re-recorded (replays are stamped `pipeline_version` 1.1). Every request identical to an earlier one is a cache
    hit, so this cost only the v3 turns after a changed verdict and the memo whose facts changed (EA's).

## Evaluation discipline (my rule, mid-session)

29. **The 20 evaluation deals are a held-out test set.** Prompts, tools and verifier rules are developed only on the
    three demo deals (EA, Cidara, Kenvue) plus at most five extra dev deals outside the evaluation set; so far one was
    added, Couchbase (dev deal 4, a real go-shop, used to check that the window-shop rule keeps genuine go-shops). The
    pipeline is frozen before each evaluation run and each frozen version runs the 20 deals once, into its own folder:
    - **pipeline 1.0** (`eval/runs/1.0/`): the code at 20:19 on 2026-11-25, before the verifier calibration;
    - **pipeline 1.1** (`eval/runs/1.1/`, git tag `pipeline-1.1`): + decisions 23 and 27, all derived from demo deals.
    `eval/run_eval.py` writes only to the folder of the version it runs (`mua.PIPELINE_VERSION`) and no longer re-checks
    stored runs in place; `eval/score.py --pipeline X` scores one version.
30. **Audit of what happened before the rule** (so nothing is hidden). No pipeline change came from evaluation outputs:
    the verifier rules came from EA and Kenvue, the ticker fix from Cidara, and the chunker was built on the whole pool of
    2024-2025 agreements *before* the evaluation set was drawn from that pool (no agent output involved). The first
    draw of evaluation deals was discarded because the stratification heuristic tagged Frontier (an all-cash deal, a
    known fact) as stock; the heuristic was fixed and the deals redrawn with the same seed. While pipeline 1.0 ran,
    its progress log showed per-run counts (pass / fail / not stated, cost), and label-free aggregates were computed
    on partial runs; no evaluation values or quotes were opened. The "not returned" rule (decision 24) came from Kenvue's
    v0 reply; two evaluation deals showed the same count pattern in the log. The scorer test used three dummy label
    rows (E01, E06, E11) that partly contained real values I knew from memory (offer prices); they were deleted and
    changed nothing. One test of the old in-place re-check rewrote E01's 1.0 files with 1.1 rules (no status changed;
    only the summary gained a `missing` count). Because no change was informed by test outputs, there is no
    "v3.1 (after seeing test failures)" run; if one is ever needed, it gets that name and its own folder.

## Live demo deal (after `SEC_USER_AGENT` was set)

31. **Pipeline 1.2: a bug in the live quote path.** Run during the trading day, yfinance returns today's unfinished bar
    with a NaN close, and `market.last_price` (pipeline 1.1) passed that NaN on as the target price, which blocks a
    live run. Found and fixed on the dev-deal tickers KMB and MRK (the acquirers in Kenvue and Cidara), with an offline
    unit test: bars without a close are skipped, so the price is the last complete close (dated in the memo). Nothing
    else changed; extraction, verifier, timing and memo are as in 1.1. Frozen as git tag `pipeline-1.2`; per the
    evaluation rule it ran the 20 held-out deals once (`eval/runs/1.2/`). The evaluation never uses market prices, so
    every request was a cache hit and the label-free results equal 1.1's.
32. **The live demo deal: PTC Inc.** Found with EDGAR full-text search (2026 8-Ks with an EX-2.x merger agreement and
    cash consideration: 188 filings) and screened without any LLM call: the filer must be "the Company" of the
    agreement, EDGAR must show no completion, and the live quote must leave a visible spread. PTC (Schneider Electric,
    $205 in cash, announced 2026-10-05; HSR, CFIUS and foreign-investment conditions; definitive proxy filed 2026-11-13)
    fits best: all cash, a foreign buyer, a 4.59% spread at the last complete close ($196.00 on 2026-11-24). Runners-up:
    Synaptics (+5.3%, HSR only) and Maplebear (+13.3%). Run live with pipeline 1.2 (1.1 was blocked by the quote bug,
    decision 31), the agreement and press release downloaded from `www.sec.gov`; recorded as
    `replays/PTC_2026-10-05.json` and opened first by the app (`replays/default.txt`, an app setting, not pipeline code).
    Observed and left as is in the frozen pipeline: (a) the memo's summary compares the raw market-implied p_mkt (14.8%,
    which assumes a fall to the $144.03 unaffected close) with the break-even at P1's 31.21% loss (12.8%) and leaves out
    the calibrated P(break) of 2.6% that its own table shows; one thesis breaker compares a spread with a probability;
    (b) v3 returned the foreign approvals as not stated although closing depends on Foreign Investment Law approvals
    (the jurisdictions sit in the non-public disclosure letter); the memo lists the field under "needing review";
    (c) v0 declined to fill the schema for a deal after its training data, as it should.
33. **Pipeline 1.3: the memo weighs the right probability** (memo only, developed on PTC and the three demo deals; not
    on evaluation results). Code now writes the break-risk verdict into FACTS: P1's break probability (calibrated by the
    day-1 market logistic, or the historical rate when there is no unaffected price) against the break-even, with the
    gap in percentage points; the raw market-implied probability is kept only as a secondary figure with its
    assumption spelled out (the fall back to the unaffected price). The prompt asks the summary to state that verdict,
    and the memo check gained three deterministic rules: the summary must name both P1's probability and the
    break-even; the raw market-implied probability may appear only with its explanation and never alone against the
    break-even; no sentence may compare a spread with a probability. As before, a failing draft gets one rewrite with
    the violations, then goes to human review. On the four dev deals, PTC and EA shipped after one rewrite, Cidara and
    Kenvue at once. Extraction, prompts for extraction and the verifier are unchanged; the 1.3 evaluation pass exists
    only to show that.
34. **Evaluation runner options for the checks I requested** (not pipeline code): `--label` writes to its own folder,
    `--model` runs a pre-registered model ablation, and `--fresh` bypasses the response cache by giving the run its own
    cache folder, so the original responses stay untouched and the repeat stays reproducible.

## Uncertainty, stability, model and licence checks (I requested them after the labels)

35. **Pipeline 1.3 on the held-out deals.** 1.3 ran the 20 deals once, like every frozen version, only to show that it
    leaves extraction alone: all 80 run files equal 1.1's in fields, verifier summary, timing and stated closing, and
    so do 1.2's. Its scores (`results/eval_scores_1.3.md`) are therefore 1.1's.
36. **Confidence intervals and paired tests** (`eval/stats.py`). The deal is the sampling unit: each of 10,000
    bootstrap draws (seed 15071) resamples the 20 deals with replacement and pools their cells, so cells of one deal
    are not treated as independent. Differences between versions use the same draws (paired). McNemar's exact test
    runs on the discordant label cells of two versions; it does treat cells as independent, so the reading leans on the
    paired bootstrap where the two differ. Citation validity gets intervals but no test across versions, because each
    version cites a different set of values.
37. **Stability runs** (`eval/runs/1.1-rep2`, `1.1-rep3`; `eval/stability.py`). Same code, model, effort and prompts;
    only the response cache is bypassed (`--fresh` gives each repeat its own cache folder, so the original responses
    stay untouched). The repeats record code version 1.2 because they started before 1.3 was tagged: `git diff
    pipeline-1.1` touches only the live-quote path, the memo, the version string and the runner options, and the runner
    uses no live quotes. Nothing was tuned; the headline stays the original 1.1 run. One consequence outside the
    pipeline: consideration type and the reverse termination fee moved to the "always a person" list in
    `docs/deployment.md`, because each changed between two verified values across runs.
38. **Model ablation, pre-registered** (`eval/runs/1.1-sonnet`). Fixed before the run: v3 with claude-sonnet-5-5
    instead of claude-haiku-5-5, everything else equal, one run, the same scorer with cost and seconds, and the headline
    stays Haiku whatever the result. Cost estimated first from one deal (E01: $0.28 against Haiku's $0.026), about $5
    for 20 deals, inside the budget guard with the $8 reserve intact; the run cost $3.97.
39. **Licence and secret scan** (`scripts/license_scan.py`, reads Project 1's deal table only to match it). It covers
    every blob reachable from any ref, every path any commit touched, every commit message and the files about to be
    committed: blocked paths and file types, key formats and the local `.env` values (read in process, never printed),
    Capital IQ identifiers (checked against Project 1's 9,278 deal and company IDs) and Excel mnemonics, header lines
    or JSON records with three or more Capital IQ (Project 1), CRSP or Compustat column names, any blob naming 20 or
    more of Project 1's 3,375 targets, CSVs over 100 rows and blobs over 2 MB. Positive controls (a fake key, IDs from
    the table, a CRSP header, a list of 40 targets) are all caught. The only hit was the placeholder
    `sk-parley-your-key-here` in `.env.example`, now excepted. The most Project 1 targets in one file is 11, in
    `eval/labels_template.csv`: 11 of the 20 evaluation targets also appear in Project 1's Capital IQ table, as public
    US deals do; their names come from EDGAR and no Capital IQ field is used.

## Monitoring mode (pipeline 1.4)

40. **Scope of 1.4.** A monitor that follows a deal from the announcement to the closing (`mua/monitor.py`,
    `docs/monitoring.md`). The base run is untouched: extraction prompts, schema, verifier, `edgar.find_announcement`
    and the rest of `mua/` are byte-identical to `pipeline-1.3` (only `mua/__init__.py` gained the version string);
    `python eval/compare_runs.py 1.1 1.4` shows all 80 base run files identical, every call a cache hit (371 of 371).
    Developed only on the dev deals EA, Cidara, Kenvue, Couchbase and PTC; the held-out deals were touched only after
    the freeze, except for a count of their filings by form type (metadata, no documents, no LLM) for the cost estimate.
41. **Triage = rules, then Haiku.** Form rules skip what never carries deal news (Forms 3/4/5, 144, S-8, POS AM, EFFECT,
    13G, 10-Q, 10-K, ...; my brief names earnings and 10-Qs as irrelevant); delisting forms (25, 15) mean closing; a
    buyer filing that does not name the target is skipped. Everything else goes to Haiku with the form, filer, exhibit
    list and the openings of the documents (about 16,000 characters). The model returns relevant or not, event types
    from a closed list, a one-sentence summary and a verbatim evidence excerpt (checked). **The 8-K item numbers are
    never an input**: they are not passed as metadata, and item numbers and the standard item headings ("Submission of
    Matters to a Vote of Security Holders", ...) are masked in the text, so the backtest's ground truth is not leaked.
    The exhibit types are passed (a PM sees them): for the amendment class this gives part of the answer away (an
    EX-2 exhibit), which the backtest report says.
42. **Update = the v3 pattern on one filing.** Each event type unlocks a fixed list of fields (vote: meeting date,
    result; amendment: price, consideration, outside date, fees; approval: approvals received, expected closing; ...).
    Haiku gets search and read tools over the new filing's passages, never the whole document, returns each field
    with a verbatim quote, and one verifier retry. Base-schema fields go through `verifier.check_field` itself; the new
    status fields get the same checks (type, quote verbatim in the cited passage, every number and date of the value in
    the quote). Out of turns, one forced `submit_updates` call (found on Cidara's SC 14D9, which searched 14 turns).
43. **Diff rules** (from Kenvue and EA): only verified values change the state; a list field grows by new items; an
    expected closing that parses to the same window is unchanged ("second half of 2026" vs "in the second half of
    2026"); a free-text field (litigation, financing, delay, competing bid) changes only when the new text carries a
    number or date the old one does not; "the filing does not describe ..." is no value (also said in the prompt).
44. **Note and urgency.** A note (Sonnet, prose only) only when a verified field changed or the urgency is action;
    otherwise "no material change" and no call. Its numbers are checked by the memo's number check and the
    spread-versus-probability rule, with one rewrite. Urgency is code: action for termination, price change (event or
    verified field), second request or other delay, competing bid, outside date extended or passed without a closing
    (flagged once); info for the other deal events; none otherwise.
45. **Stage 0 came after the test results.** The preliminary card (press release before the agreement, "agreement
    pending") addresses the error class of E20, where the base run found no press release within its two-day window
    and so missed the expected closing; it was designed knowing that held-out failure. It was developed on Cidara
    (Merck's tender press release came 76 minutes before the agreement 8-K) and changes nothing in the base run: when
    the agreement arrives the base run replaces the card, and a card value fills a field only where the base run says
    "not stated", with the card named as its source. The headline numbers stay those of 1.1.
46. **Backtest, pre-registered** (`eval/monitor_backtest.py`, written before the freeze): the 18 closed held-out
    deals, every filing under the target's CIK from the announcement to the completion 8-K, ground truth from EDGAR
    metadata only (5.07 vote, 2.01 closing, 1.02 without 2.01 termination, 1.01 with an EX-2 other than the base
    filing amendment, SC TO-T/A tender amendment), false alarms on earnings 8-Ks (items 2.02 and 9.01 only). Target CIK
    only: buyers' and bidders' deal filings (425, SC TO-T, DFAN14A) are listed under the target as subject company.
    Cost estimated first from the metadata and the dev deals' cost per filing ($1.58 for 485 filings read by the model;
    dev deals ran at about $0.003 per such filing including notes); run once with a hard stop at $5 of new spend.
47. **The backtest ran once** (18 deals, 1,158 filings, $2.28 of new spend; `results/monitor_backtest_1.4.md`) and
    nothing in the monitor was changed after it. Two fixes went into the report script only, both to match the
    pre-registered text: the filing "the base run read" had matched the preliminary card's stage label too, which scored
    two announcement 8-Ks as amendments; and the JSON file name lost its version suffix. The report hid the per-filing
    details of the five deals then planned for a blind hand check (E02, E03, E07, E08, E09) while
    `eval/spotcheck_lorenz.csv` was empty; their counts were in every number (lifted in decision 48). What the backtest
    found (one agreement per watched deal, elections, history read as news, repeated alerts on contested tenders, a
    parse failure read as "irrelevant") is "after seeing test failures": any fix is developed on dev deals, frozen as a
    new version and run once, next to 1.4.

## Clean-up before the deck

48. **No blind hand check; all 20 deals shown.** The blind hand check of E02, E03, E07, E08 and E09 did not take place,
    and the empty `eval/spotcheck_lorenz.csv` is deleted. What took place instead, in my words: "I worked through five
    deals (E02, E03, E07, E08, E09) by hand. For each of the 11 terms I searched the merger agreement and the press
    release, read the passages and decided the value myself (about 15 minutes per deal). I then pasted individual
    passages into an AI chat to clarify legal wording I was unsure about (about 5 minutes) and finished by
    double-checking every value against the text (5 to 7 minutes). In total this took about 25 to 27 minutes per deal.
    The review was not blind, and no agreement rate was recorded." With nothing left to keep blind, the reports show the
    five deals like the others: the error analysis lists all 21 disagreements of v3 on 1.1 (the 4 new ones: E07 offer
    price, the press release exhibit was a support agreement; E08 consideration type, cash plus a cash CVR read as
    mixed; E08 reverse fee, the second step of a stepped fee; E09 other approvals, an implicit "none"), the label
    agreement names them, and the monitor backtest report was regenerated from the stored run without the filter
    (`--report`, no LLM call; every number unchanged, 4 list items added). `eval/spotcheck.py` and its template stay:
    they compare two label sets (default `labels_model2.csv`). Nothing in the pipeline, the prompts, the verifier or
    `eval/labels.csv` changed. The scorer's title said "blind hand labels"; the labels come from a reviewer model, so
    the title now says "blind labels" (the same edit in the 1.x score files; rerunning the scorer on 1.1 gives them
    byte for byte).
49. **First person.** The texts people read (README, STATUS, DECISIONS, eval/README, docs, results, the app) speak as
    "I" and "my", not as "the author", "the PM" (where that meant me) or "the user"; report scripts carry the same
    wording. Quotes from filings, label files, run files and replays are unchanged.

## Agent ladder (spread for every version)

50. **Repeats of v0, v1 and v2.** Only v3 had three runs. I ran v0, v1 and v2 twice more on the 20 held-out deals into
    the existing repeat folders (`eval/run_eval.py --label 1.1-rep2 --fresh --versions v0,v1,v2`, the same for rep3):
    same model (claude-haiku-5-5), effort (low), prompts and verifier; the extraction code is identical to tag
    pipeline-1.1 (no diff in extract, schema, verifier, retrieval, chunking, edgar, llm, config or pipeline), and every
    call was made anew (no response cache hit). Cost estimated first at $4.45 from the original run's cost per deal;
    hard stop at $6.00 through the budget guard (`MUA_BUDGET_USD=17.0` against a ledger of $11.25). Actual: $3.43,
    lower because rep2 and rep3 ran in parallel and shared the API's prompt cache (cheaper input, same replies). The
    original run stays the reported result for accuracy, intervals and McNemar tests; the repeats give spread only.
    `eval/stability.py` now covers all four versions (accuracy per run with min, median, max and range, flipping cells,
    lowest deal per run with its reason, cost and seconds per run), and `eval/ladder.py` writes the ladder table
    (`results/eval_ladder_1.1.md`: criteria in rows, v0 to v3 plus the Sonnet ablation in columns, "n/a" where a
    criterion does not apply). Nothing was tuned on the repeats.
51. **E19 sensitivity and the v1 output limit.** v1 scored 0% on E19 in the original run because its single reply hit
    the 8,000-token output limit (`max_tokens` in `mua/extract.py`) at 378,014 input tokens: the JSON was cut off and no
    field could be parsed. I left the limit unchanged. It was set in the first prototype commit (bf10018, 2026-11-25
    20:23), before `eval/labels.csv` existed (21:20 the same day), and raising it now would be a change made after
    seeing a test failure. The truncation did not recur in rep2 or rep3 (v1 gave 16 and 19 verified values on E19); v2
    hit its own 8,000-token cap once (rep3, E07, 36,748 input tokens). As a sensitivity line, not a new headline, the
    stability and ladder reports give v1 and v3 without E19 for all three runs (v1 91.3%, 91.8%, 89.1%; v3 89.6%,
    89.1%, 92.3%) and McNemar v3 vs v1 on the original run without E19 (5 against 8, p = 0.58). v3's lead over v1 on
    accuracy rests on E19; the case for v3 is reliability (no lost deal, worst deal 77.8% in every run), citation
    validity and cost, which is how README and docs/deployment.md already frame it.

## Deck numbers and the check before publication

52. **Deck numbers from the repo.** `scripts/deck_numbers.py` recomputes every number on my slide deck from finished
    result files only (the ladder, scores, stats, stability, Sonnet ablation, error analysis, monitor backtest and the
    PTC memo); no model call, and no existing result file changes. It writes `results/deck_numbers.md` and `.json`
    with each figure, its formula and its source, and compares each with the deck at the deck's own decimals. Choices:
    (1) every figure is computed from unrounded inputs and rounded only for display, so a deck figure built on a
    rounded intermediate shows as a mismatch; for those I also show the same formula with the intermediate rounded
    first. Three mismatches, all of this kind, none edited away: minutes saved 70.78% (deck 70.77%, from 18.40 / 26),
    model bill per 100 deals $17.76 (deck $17.80, from $0.178 times 100) and the PTC break-even 12.83% (deck 12.82%,
    from the spread rounded to 4.59%). (2) The number of labelled deals per field is not stored in the score files;
    I recover it as the smallest count that makes every version's per-field accuracy a whole number of cells and
    check that the 11 fields add up to the 193 label cells (offer price 19, reverse fee 13, go-shop 1, the rest 20).
    (3) The impact inputs are assumptions from my hand review, not measurements: 15.00 + 5.00 + 6.00 = 26.00 minutes
    by hand (6.00 is the midpoint of 5 to 7), and with the agent v3's LLM seconds per deal / 60 plus 6.00 minutes of
    review, assumed equal to the double-check by hand. The model bill per deal is $0.05 for the run with memo
    (rounded, as in `docs/deployment.md`) plus the monitor's $0.128 per deal. (4) Dollar amounts under $1 are shown with
    three decimals, as on the deck; everything else with two.
53. **History scan before publication (report only).** Before the repo goes public I scanned all 16 commits on all
    refs, not only the working tree: `scripts/license_scan.py --p1-deals ... --worktree` (blocked paths, key formats,
    the local `.env` values, Capital IQ identifiers and mnemonics, Capital IQ, CRSP and Compustat column headers,
    Project 1 target lists, large CSVs and blobs) and a separate pass over `git log --all -p` for the Parley, Anthropic,
    OpenAI style, GitHub and AWS key formats, private keys, bearer tokens, key or token assignments, the `.env` values
    (whole and in part) and long token-like strings. Nothing found: the only key-format hit is the placeholder in
    `.env.example`, every long token-like string is a path, URL or hash, and the licensed sources are named only in
    prose, the scan rules and two scripts that read Project 1's files locally. What is committed from Project 1 is
    aggregates (`models/p1_constants.json`: model coefficients and summary statistics; `results/timing_eval.md`:
    errors of the timing models), never rows. I did not rewrite history and did not change the repo's visibility.

## Final deck

54. **Deck numbers for the final deck.** I updated the deck values in `scripts/deck_numbers.py` and added the new
    figures, each with its formula: the model bill split into reading (2.04 cents, part of the day-one run), the
    day-one run (about 5 cents, an assumption), monitoring ($2.30 / 18) and the total per deal and per 100 deals; the
    review break-even (26.00 minus the agent's 1.60 LLM minutes = 24.40 minutes); the five automatic terms (97 of 99
    right, none wrong with a passing quote); verified values right as counts (158 of 161; the scores keep only the
    rate, and 161 is the only count up to 193 that fits it, matching the three wrong verified cells of the error
    analysis); the labeling-rule sensitivity (173 + 10 = 183 of 193 if the ten abstentions on an implicit "no" counted
    as right; all ten labels are "no" or "none", which the scorer counts as values); and Sonnet over Haiku as about ten
    times (9.76 unrounded, 9.74 from cents rounded first). 143 of 148 deck values match. The five mismatches all come
    from rounding an intermediate figure first: the monitoring spend is $2.2968, so $2.30 / 18 = 12.78 cents on the
    deck is 12.76 cents unrounded, and the total is 17.76 cents per deal and $17.76 per 100 deals (deck 17.78); the two
    known ones (70.77% saved, 12.82% break-even) stay. I changed no figure to force a match.
55. **Field rules and baseline in the deployment plan.** Automatic fill now covers only the five tested terms that had
    no wrong value with a passing quote on the held-out deals (offer price, structure, target termination fee,
    outside date, shareholder vote). Specific performance moved to a person: it is extracted but not among the 11
    tested terms, so there is no evidence for it yet. The six other tested terms stay with a person by one rule: a
    wrong value passed the check (go-shop, consideration type), the definition was unclear (reverse termination fee),
    or agreements are often silent (HSR, other approvals, financing condition). Shadow mode also compares with vendor
    data where the fund has it; the exit test is unchanged, with the held-out reference (89.64% overall, 97.98% on the
    five automatic terms). The baseline is now the analyst who searches by hand and uses a chat LLM for wording (about
    26 minutes); v1 is the stronger AI baseline, which would also replace the search. README and STATUS said v1
    "stands for" the analyst with a chat LLM; I changed those sentences to match.

