"""Offline tests of the monitor's deterministic parts: triage rules, the item mask, diff, urgency, the field check,
the note check and the backtest's ground truth (no LLM, no network)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from mua import monitor as M
from mua.chunking import Chunk

ROOT = Path(__file__).resolve().parents[1]


def _f(form, items=(), role="target"):
    return {"form": form, "items": list(items), "role": role, "filing_date": "2026-01-05", "cik": "0000000001",
            "accession": "0000000001-26-000001", "acceptance": "2026-01-05T12:00:00.000Z", "url": "u"}


def test_triage_rules_skip_routine_forms_and_route_deal_forms_to_the_model():
    for form in ("4", "10-Q", "10-K", "SC 13G/A", "SCHEDULE 13G", "S-8 POS", "144", "EFFECT"):
        r = M.rule_triage(_f(form), "target")
        assert r and not r["relevant"], form
    assert M.rule_triage(_f("25-NSE"), "target")["events"] == ["closing"]
    for form in ("8-K", "425", "DEFA14A", "DEFM14A", "SC TO-T/A", "SC 14D9/A", "SC 13D/A"):
        assert M.rule_triage(_f(form), "target") is None, form
    assert not M.rule_triage(_f("8-K", role="buyer"), "buyer", mentions_target=False)["relevant"]
    assert M.rule_triage(_f("8-K", role="buyer"), "buyer", mentions_target=True) is None


def test_triage_never_sees_item_numbers():
    docs = {"docs": [{"type": "8-K", "sequence": "1", "filename": "a.htm", "description": "8-K",
                      "text": "Item 5.07 Submission of Matters to a Vote of Security Holders.\nOn January 2, 2026 the "
                              "stockholders approved the Merger Proposal.\nItem 9.01. Financial Statements and Exhibits."},
                     {"type": "EX-99.1", "sequence": "2", "filename": "b.htm", "description": "Press release",
                      "text": "Under Item 2.01 the company reports Completion of Acquisition or Disposition of Assets."}]}
    f = {**_f("8-K", items=["5.07", "9.01"]), "filed_by": ["Target Inc."]}
    text = M.triage_input({"target": "Target Inc.", "buyer": "Buyer", "announce_date": "2025-10-01"}, f, docs)
    for leak in ("5.07", "9.01", "2.01", "Submission of Matters", "Completion of Acquisition", "Financial Statements and Exhibits"):
        assert leak not in text, leak
    assert "stockholders approved the Merger Proposal" in text


def _chunks():
    return [Chunk("D1-1", "filing", "8-K (main document)", "", "", "",
                  "On December 19, 2025, the FTC granted early termination of the waiting period under the HSR Act. "
                  "The special meeting of stockholders will be held on January 22, 2026.", 1, 1)]


def test_status_field_check_quote_and_date():
    ok = M.check_update("vote_date", {"value": "2026-01-22", "section": "D1-1",
                                      "quote": "The special meeting of stockholders will be held on January 22, 2026"}, _chunks())
    assert ok["status"] == "pass"
    bad = M.check_update("vote_date", {"value": "2026-01-23", "section": "D1-1",
                                       "quote": "The special meeting of stockholders will be held on January 22, 2026"}, _chunks())
    assert bad["status"] == "fail"
    made_up = M.check_update("approvals_received", {"value": ["HSR waiting period expired"], "section": "D1-1",
                                                    "quote": "the FTC cleared the deal"}, _chunks())
    assert made_up["status"] == "fail"
    assert M.check_update("vote_date", {"value": None, "section": None, "quote": None}, _chunks())["status"] == "not stated"


def test_diff_applies_only_verified_values_and_grows_lists():
    terms = {"outside_date": {"value": "2026-06-30"}, "approvals_received": {"value": ["HSR waiting period expired"]}}
    ver = {"outside_date": {"status": "pass", "value": "2026-09-30", "section_id": "D1-1", "section_label": "x", "quote": "q"},
           "approvals_received": {"status": "pass", "value": ["HSR waiting period expired", "European Commission clearance"],
                                  "section_id": "D1-1", "section_label": "x", "quote": "q"},
           "offer_price_per_share": {"status": "fail", "value": 60.0, "section_id": None, "section_label": None, "quote": "q"},
           "vote_date": {"status": "not stated", "value": None, "section_id": None, "section_label": None, "quote": None}}
    new, ch = M.diff(terms, ver, {"accession": "a"})
    assert {c["field"] for c in ch} == {"outside_date", "approvals_received"}
    assert new["approvals_received"]["value"] == ["HSR waiting period expired", "European Commission clearance"]
    assert "offer_price_per_share" not in new
    _, again = M.diff(new, ver, {"accession": "b"})
    assert again == []                                     # the same facts again: no change


def test_urgency_is_deterministic():
    st = {"terms": {"outside_date": {"value": "2026-06-30"}}, "base_done": True}
    assert M.urgency(["termination"], [], dict(st), "2026-01-05")[0] == "action"
    assert M.urgency(["regulatory_delay"], [], dict(st), "2026-01-05")[0] == "action"
    assert M.urgency(["approval_received"], [], dict(st), "2026-01-05")[0] == "info"
    assert M.urgency(["proxy_or_tender_document"], [], dict(st), "2026-01-05")[0] == "info"
    assert M.urgency([], [{"field": "offer_price_per_share"}], dict(st), "2026-01-05")[0] == "action"
    assert M.urgency([], [], dict(st), "2026-01-05") == ("none", [])
    late = dict(st)
    lvl, why = M.urgency([], [], late, "2026-07-01")
    assert lvl == "action" and "passed" in why[0]
    assert M.urgency([], [], late, "2026-07-02")[0] == "none"          # flagged once


def test_note_check_rejects_numbers_not_in_the_facts():
    facts = {"changes": [{"field": "Outside date", "before": "2026-06-30", "after": "2026-09-30"}], "after": {"spread": "1.20%"}}
    good = {"headline": "Outside date extended", "what_changed": "The outside date moved from 2026-06-30 to 2026-09-30.",
            "so_what": "The spread is 1.20%."}
    assert M.note_check(good, facts) == []
    bad = dict(good, so_what="The spread is 1.45% and the deal is worth $12.3 billion.")
    assert M.note_check(bad, facts)


def test_backtest_ground_truth_from_metadata():
    spec = importlib.util.spec_from_file_location("bt", ROOT / "eval" / "monitor_backtest.py")
    bt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bt)
    ev = lambda form, items, ex=(): {"form": form, "items": list(items), "accession": "x", "exhibits": [{"type": t} for t in ex]}  # noqa: E731
    assert bt.ground_truth(ev("8-K", ["5.07"]), "base") == {"vote"}
    assert bt.ground_truth(ev("8-K", ["1.02", "2.01", "3.01"]), "base") == {"closing"}
    assert bt.ground_truth(ev("8-K", ["1.02"]), "base") == {"termination"}
    assert bt.ground_truth(ev("8-K", ["1.01", "9.01"], ["EX-2.1"]), "base") == {"amendment"}
    assert bt.ground_truth({**ev("8-K", ["1.01", "9.01"], ["EX-2.1"]), "accession": "base"}, "base") == set()
    assert bt.ground_truth(ev("SC TO-T/A", []), "base") == {"tender_amendment"}
    assert bt.irrelevant_by_metadata(ev("8-K", ["2.02", "9.01"]))
    assert not bt.irrelevant_by_metadata(ev("8-K", ["8.01"]))


def test_diff_ignores_restatements():
    terms = {"expected_closing": {"value": "in the second half of 2026"},
             "litigation": {"value": "Steinbrecher v. Kenvue, Case No. 25-cv-1923, filed December 8, 2025"}}
    p = lambda v: {"status": "pass", "value": v, "section_id": "D1-1", "section_label": "x", "quote": "q"}  # noqa: E731
    ver = {"expected_closing": p("second half of 2026"),
           "litigation": p("A Kenvue stockholder sued in the Eastern District of Wisconsin (Case No. 25-cv-1923, filed December 8, 2025)"),
           "financing_status": p("The filing does not describe the financing.")}
    _, ch = M.diff(terms, ver, {"accession": "a"}, "2025-11-03")
    assert ch == []
    ver2 = {"expected_closing": p("fourth quarter of calendar year 2026"),
            "litigation": p("Settled on March 3, 2026 for supplemental disclosures")}
    _, ch2 = M.diff(terms, ver2, {"accession": "b"}, "2025-11-03")
    assert {c["field"] for c in ch2} == {"expected_closing", "litigation"}
