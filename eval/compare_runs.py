"""Are two evaluation runs identical in what is scored? Compares, per deal and extraction version, the verifier's
fields (value, status, section, quote, reasons), the verifier summary, the timing forecast and the stated closing;
the run label, code version, cache flag, usage and seconds are ignored.

    python eval/compare_runs.py 1.1 1.4
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs"
KEYS = ("fields", "summary", "timing", "stated_closing", "error", "model", "effort")


def main(a: str, b: str) -> int:
    fa = sorted(p.relative_to(RUNS / a) for p in (RUNS / a).glob("E*/*.json"))
    fb = sorted(p.relative_to(RUNS / b) for p in (RUNS / b).glob("E*/*.json"))
    if fa != fb:
        print(f"different file sets: {len(fa)} in {a}, {len(fb)} in {b}")
        return 1
    diff = []
    for rel in fa:
        x, y = json.loads((RUNS / a / rel).read_text()), json.loads((RUNS / b / rel).read_text())
        bad = [k for k in KEYS if x.get(k) != y.get(k)]
        if bad:
            diff.append(f"{rel}: {', '.join(bad)}")
    print(f"{len(fa)} run files compared ({a} vs {b}): {len(fa) - len(diff)} identical, {len(diff)} different")
    for d in diff:
        print("  " + d)
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
