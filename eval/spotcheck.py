"""Agreement between eval/labels.csv and a second label set in the same columns.

    1. Fill a copy of eval/spotcheck_template.csv (or of eval/labels_template.csv) from eval/packets/
       (vocabulary in eval/README.md) without looking at labels.csv or labels_evidence.md first.
    2. python eval/spotcheck.py [file]   -> agreement per field and overall, and every disagreement
       (default file: labels_model2.csv, the second labeler; results/label_agreement.md)

Uses the scorer's own parsing and comparison rules (money within 1%, same date, same go-shop days).
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from score import norm_label, same  # noqa: E402

FIELDS = ["offer_price", "consideration_type", "structure", "target_fee_usd_m", "reverse_fee_usd_m",
          "outside_date", "hsr_required", "other_approvals", "financing_condition", "go_shop_days",
          "shareholder_vote"]


def agree(field, a, b):
    if a is None or b is None:          # blank cell: not compared
        return None
    if not a[0] and not b[0]:           # both say not stated / none
        return True
    if a[0] != b[0]:
        return False
    return same(field, a[1], b[1])


def main() -> None:
    path = HERE / (sys.argv[1] if len(sys.argv) > 1 else "labels_model2.csv")
    hand = {r["deal_id"]: r for r in csv.DictReader(open(path))}
    model = {r["deal_id"]: r for r in csv.DictReader(open(HERE / "labels.csv"))}
    per, diffs, n, k = {}, [], 0, 0
    for did, h in hand.items():
        for f in FIELDS:
            r = agree(f, norm_label(f, h.get(f)), norm_label(f, model[did].get(f)))
            if r is None:
                continue
            n, k = n + 1, k + int(r)
            a, t = per.get(f, (0, 0))
            per[f] = (a + int(r), t + 1)
            if not r:
                diffs.append((did, f, h.get(f), model[did].get(f)))
    if not n:
        sys.exit("no filled cells to compare")
    print(f"Agreement: {k}/{n} = {k / n:.0%} over {len(hand)} deals")
    for f in FIELDS:
        if f in per:
            print(f"  {f:20s} {per[f][0]}/{per[f][1]}")
    for did, f, h, m in diffs:
        print(f"  differs  {did} {f}: hand={h!r}  model={m!r}")


if __name__ == "__main__":
    main()
