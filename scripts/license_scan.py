"""Licence and secret scan of the repository and its complete git history.

    python scripts/license_scan.py [--p1-deals PATH] [--worktree]

Reads every blob reachable from any ref (all commits), every path any commit touched and every commit message; with
--worktree also the files git would add now. Prints paths, blob ids and counts, never a matched value; exit 1 on a
finding. Checks:
  blocked paths   .env files, data/, models/local/, tabular and pickle formats, and course material (PDF, notebooks,
                  Office files)
  secrets         key formats (Parley, Anthropic, GitHub, AWS, private keys; placeholders like sk-parley-your-key-here
                  excepted) and the values in the local .env, which are read in process and never printed
  Capital IQ      identifiers in Capital IQ's format (IQTR... transactions, IQ... companies), matched against Project 1's
                  deal table when --p1-deals is given (read only); Capital IQ Excel mnemonics (IQ_...)
  row data        a header line or JSON records with three or more Capital IQ (Project 1), CRSP or Compustat column
                  names; a blob naming 20 or more of Project 1's targets (a deal-level table without identifiers)
  size            CSV files over 100 rows, blobs over 2 MB
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKED = re.compile(r"(^|/)\.env($|\.(?!example$))|(^|/)data/|(^|/)models/local/|\.(parquet|pkl|pickle|joblib|npz|"
                     r"feather|xls|xlsx|xlsm|dta|sas7bdat|db|sqlite|pdf|ipynb|docx|pptx)$", re.I)
SECRET = re.compile(r"sk-parley-[\w-]{8,}|sk-ant-[\w-]{8,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
PLACEHOLDER = re.compile(r"your|xxx|example|placeholder|dummy|redacted", re.I)       # e.g. sk-parley-your-key-here
CIQ_ID = re.compile(r"\bIQ(?:TR)?\d{5,12}\b")
CIQ_MNEMONIC = re.compile(r"\bIQ_[A-Z0-9_]{3,}\b")
CRSP_COMPUSTAT = {"permno", "permco", "gvkey", "dlyprc", "dlyret", "dlycaldt", "dlyvol", "dlycap", "shrout", "hsiccd",
                  "ncusip", "datadate", "fyear", "cshoq", "prccq", "ceqq", "atq", "ltq", "sich", "naicsh"}
# Project 1 columns too generic to mark a Capital IQ table (they are also this repo's own field names)
GENERIC = {"target", "status", "year", "label", "geo", "cik", "sic", "consideration", "deal_value", "buyers", "sellers",
           "deal_id", "company_id", "exchange_ticker", "announced_date", "closed_date", "offer_per_share", "cash_pct",
           "stock_pct", "target_mktcap", "special_committee", "change_of_control"}
SUFFIX = {"inc", "corp", "corporation", "co", "company", "ltd", "limited", "llc", "lp", "plc", "holdings", "holding",
          "group", "sa", "nv", "ag", "se", "incorporated"}


def git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True, check=True).stdout


def history_blobs() -> list[tuple[str, str, bytes]]:
    objs = [ln.split(" ", 1) for ln in git("rev-list", "--all", "--objects").decode().splitlines()]
    paths = {o[0]: o[1] for o in objs if len(o) == 2}
    kinds = git("cat-file", "--batch-check", data="\n".join(o[0] for o in objs).encode()).decode().splitlines()
    shas = [k.split()[0] for k in kinds if k.split()[1] == "blob"]
    raw, out, i = git("cat-file", "--batch", data="\n".join(shas).encode()), [], 0
    for sha in shas:
        head_end = raw.index(b"\n", i)
        size = int(raw[i:head_end].split()[2])
        out.append((paths.get(sha, ""), sha[:10], raw[head_end + 1: head_end + 1 + size]))
        i = head_end + 1 + size + 1
    return out


def worktree_files() -> list[tuple[str, str, bytes]]:
    names = [p for p in git("ls-files", "-co", "--exclude-standard", "-z").decode().split("\0") if p]
    return [(p, "worktree", (ROOT / p).read_bytes()) for p in names if (ROOT / p).is_file()]


def env_values() -> dict[str, str]:
    vals = {}
    for ln in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:
        k, _, v = ln.partition("=")
        v = v.strip().strip("\"'")
        if k.strip() and not ln.lstrip().startswith("#") and len(v) >= 12:
            vals[k.strip()] = v
    return vals


def name_index(targets) -> dict[str, set]:
    idx: dict[str, set] = {}
    for t in targets:
        toks = re.findall(r"[a-z0-9]+", str(t).lower())
        while toks and toks[-1] in SUFFIX:
            toks.pop()
        if toks and toks[0] == "the":
            toks = toks[1:]
        if len(toks) >= 2:
            idx.setdefault(toks[0], set()).add(tuple(toks))
    return idx


def names_found(text: str, idx: dict) -> set:
    toks, found = re.findall(r"[a-z0-9]+", text.lower()), set()
    for i, t in enumerate(toks):
        for cand in idx.get(t, ()):
            if tuple(toks[i:i + len(cand)]) == cand:
                found.add(cand)
    return found


def header_hit(text: str, cols: set) -> int | None:
    for n, line in enumerate(text.splitlines(), 1):
        if sum(line.count(c) for c in ",\t|") >= 2:
            cells = {c.strip().strip("\"'`").lower() for c in re.split(r"[,\t|]", line)}
            if len(cells & cols) >= 3:
                return n
    return None


def json_hit(text: str, cols: set) -> bool:
    try:
        stack = [json.loads(text)]
    except ValueError:
        return False
    while stack:
        x = stack.pop()
        if isinstance(x, list):
            if sum(isinstance(r, dict) and len({str(k).lower() for k in r} & cols) >= 3 for r in x) >= 5:
                return True
            stack.extend(x)
        elif isinstance(x, dict):
            if len({str(k).lower() for k in x} & cols) >= 3 and any(isinstance(v, (list, dict)) and len(v) >= 5 for v in x.values()):
                return True
            stack.extend(x.values())
    return False


def secret(text: str) -> bool:
    return any(not PLACEHOLDER.search(m.group(0)) for m in SECRET.finditer(text))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--p1-deals", help="Project 1's deal table (parquet), read only, to match its identifiers and targets")
    ap.add_argument("--worktree", action="store_true", help="also scan the files git would add now")
    a = ap.parse_args()
    items = history_blobs() + (worktree_files() if a.worktree else [])
    touched = {p for p in git("log", "--all", "--format=", "--name-only").decode().splitlines() if p}
    messages = git("log", "--all", "--format=%B%x00").decode()
    env = env_values()
    p1_ids, idx, cols = set(), {}, set(CRSP_COMPUSTAT)
    if a.p1_deals:
        import pandas as pd
        d = pd.read_parquet(a.p1_deals)
        p1_ids = set(d["deal_id"].dropna().astype(str)) | set(d["company_id"].dropna().astype(str))
        idx = name_index(d["target"].dropna().unique())
        cols |= {c.lower() for c in d.columns} - GENERIC
    find: dict[str, list[str]] = {k: [] for k in ("blocked paths", "secret formats", ".env values", "Capital IQ ids",
                                                    "Capital IQ mnemonics", "row-data headers or records",
                                                    "Project 1 targets (20 or more in one blob)", "CSV over 100 rows",
                                                    "blobs over 2 MB")}
    find["blocked paths"] += sorted(p for p in touched | {i[0] for i in items} if BLOCKED.search(p))
    if secret(messages):
        find["secret formats"].append("a commit message")
    find[".env values"] += [f"{k} in a commit message" for k, v in env.items() if v in messages]
    most = (0, "")
    for path, blob, data in items:
        where = f"{path} ({blob})"
        if len(data) > 2_000_000:
            find["blobs over 2 MB"].append(where)
        if b"\0" in data[:8000]:
            continue
        text = data.decode("utf-8", "replace")
        if secret(text):
            find["secret formats"].append(where)
        find[".env values"] += [f"{k} in {where}" for k, v in env.items() if v in text]
        ids = CIQ_ID.findall(text)
        if ids:
            find["Capital IQ ids"].append(f"{where}: {len(ids)} ({sum(x in p1_ids for x in ids)} in Project 1's table)")
        if CIQ_MNEMONIC.search(text):
            find["Capital IQ mnemonics"].append(where)
        line = None if path == "scripts/license_scan.py" else header_hit(text, cols)     # its own column list
        if line or (path.endswith(".json") and json_hit(text, cols)):
            find["row-data headers or records"].append(f"{where}" + (f" line {line}" if line else " records"))
        if idx:
            n = len(names_found(text, idx))
            most = max(most, (n, where))
            if n >= 20:
                find["Project 1 targets (20 or more in one blob)"].append(f"{where}: {n}")
        if path.lower().endswith(".csv") and text.count("\n") - 1 > 100:
            find["CSV over 100 rows"].append(where)
    commits = len(git("rev-list", "--all").splitlines())
    print(f"Scope: {commits} commits on all refs, {sum(b != 'worktree' for _, b, _ in items)} blobs, {len(touched)} paths "
          f"ever committed, {commits} commit messages" + (f", {sum(b == 'worktree' for _, b, _ in items)} worktree files" if a.worktree else "")
          + f"; {len(env)} .env values; " + (f"{len(p1_ids):,} Project 1 identifiers, {sum(map(len, idx.values())):,} target names, "
                                             f"{len(cols)} column names" if a.p1_deals else "no Project 1 table given"))
    for k, v in find.items():
        print(f"  {k:<44} {len(v)}")
        for x in v:
            print(f"      {x}")
    if idx:
        print(f"  most Project 1 target names in one blob: {most[0]} ({most[1]})")
    return 1 if any(find.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
