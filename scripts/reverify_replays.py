"""Re-check the recorded runs in replays/ with the current verifier rules (no LLM call) and refresh their summaries.

    python scripts/reverify_replays.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mua.pipeline import load_deal  # noqa: E402
from mua.verifier import reverify  # noqa: E402

for p in sorted((ROOT / "replays").glob("*.json")):
    r = json.loads(p.read_text())
    deal, _ = load_deal(cik=r["deal"]["cik"], announce_date=r["deal"]["announce_date"])
    for v, e in r["versions"].items():
        new = reverify(e["verify"]["fields"], deal.chunks)
        changed = [n for n in new["fields"] if new["fields"][n]["status"] != e["verify"]["fields"][n]["status"]]
        e["verify"] = new
        print(f"{p.stem} {v}: {len(changed)} changed {changed} -> {new['summary']}")
    r["extraction"]["verify"] = r["versions"][r["extraction"]["version"]]["verify"]
    p.write_text(json.dumps(r, indent=1, default=str))
