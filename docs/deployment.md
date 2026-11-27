# Deployment at the fund

**Baseline.** Today an analyst reads the agreement with a chat LLM; v1 (the whole agreement in one prompt) stands for
that practice. On the held-out deals v3 is not significantly more accurate than v1. What it adds is reliability: more
of its quotes pass the verifier, it costs a fifth of v1 per deal, and no deal fails outright (v1 scored 0% on one
whose whole-document reply was unusable). The rollout measures this against the analysts' own values.

**Rollout in three stages.** Move on only when the exit test holds for two consecutive months.
1. *Shadow mode.* The agent runs on every new deal; analysts work as today (with their chat LLM) and nothing reaches
   the PM. Analyst and agent values are compared field by field. Exit: field accuracy of at least 90% on the monthly sample and no wrong
   value among the fields that will be filled automatically.
2. *First draft with mandatory sign-off.* Memo and term sheet arrive as a draft with the memo gate (ship / human
   review); an analyst signs off every key term before it enters the book. Exit: override rate below 10%.
3. *Default.* Verified values flow into the deal sheet automatically; the fields below stay with a person.

**Field rules.**
- *Automatic:* verified values for offer price, structure, target termination fee, outside date, shareholder vote and
  specific performance. On the held-out deals 98% of verified values were right, and the scored fields here gave
  the same answer in all three repeated runs.
- *Always a person:* regulatory approvals (HSR, foreign, CFIUS, sector), financing condition, go-shop, consideration
  type, reverse termination fee, anything that points to a disclosure schedule, every "not stated" or failed field,
  and every memo at "human review". The held-out errors and run-to-run differences cluster here: an implicit "no",
  approvals named only in a schedule, a window-shop read as a go-shop, cash plus a CVR read as mixed.

**Trigger.** On announcement day there is usually only the press release; the agreement follows by 8-K (Item 1.01,
EX-2.x) within four business days. The monitor's stage 0 covers day one: a preliminary card from the press release,
every value quoted and verified, marked "agreement pending" (developed on Cidara; in the held-out backtest it fired on
three deals and filled no field the base run left open). Poll EDGAR every 10 minutes in market hours for
8-Ks with Item 1.01 whose exhibits include a merger agreement (EX-2.x), within the SEC's rate limit and with a declared
`SEC_USER_AGENT`; the full run then replaces the card. A PM can also start a run by ticker or CIK; amendments (8-K/A,
DEFM14A, SC TO-T/A) trigger a re-run. After the announcement, the same poll feeds the monitor
([monitoring.md](monitoring.md)) for every watched deal's target and buyer CIKs: each new filing is triaged, changed
fields are re-read with quotes, and an *action* item (termination, price change, second request, competing bid,
outside date extended or passed) goes to the PM at once; *info* items go into the daily deal sheet. A monitor value
enters the book under the same field rules as the base run.

**Deal sheet.** Each run becomes one row per deal; every term cell links to its quote, its section and the EDGAR
document, and the memo is attached. Prices refresh daily from the quote feed and move the spread, the expected return
and the verdict; the terms change only with a new filing.

**Monitoring.**
- *Monthly sample:* ten new deals labelled blind by an analyst (`eval/labels_template.csv`) and scored with
  `eval/score.py` against the held-out baseline (v3: 89.6% field accuracy, 95% interval 85.9% to 93.3%).
- *Override rate:* the share of automatically filled values that analysts change; alert above 10%.
- *Cost and latency* per deal from the ledger (about $0.05 and two minutes), under a budget guard.
- *Drift:* share of "not stated", sections found by the chunker, memo gate outcomes.

**Governance.** Only public filings and public market data enter a prompt: no material non-public information and no
licensed data. Every value carries its section, verbatim quote, verifier verdict, model and pipeline tag, and all of it
is stored. The agent places no orders: it informs sizing, and trades go through the PM and the order system's own
checks. Changes are developed on dev deals, frozen and run once on the held-out set before release.

**Risks.**
- *Prompt injection through a filing:* an exhibit could carry instructions aimed at the model. The model only reads
  and returns JSON, its tools only search and read the deal's own documents, every value needs a verbatim quote,
  numbers come from code, and no tool sends data or trades. Still to build: flag filings with instruction-like text.
- *Model change on Parley:* a retired or changed model breaks the evidence behind stage 3. Model IDs are pinned; any
  switch first reruns the dev deals and the held-out set, while replays and the response cache keep the desk running.
- *Late timing on large regulated deals* and approvals hidden in non-public schedules: both stay with a person.
