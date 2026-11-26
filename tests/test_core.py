"""Offline tests of the deterministic parts (no LLM, no network).   python -m pytest -q"""
from __future__ import annotations

import math

from mua.chunking import chunk_agreement, resolve
from mua.returns import P1, compute, p_break_model
from mua.timing import parse_expected_closing
from mua.verifier import check_field, dates_in, memo_violations, numbers_in, verify

TOC = "\n".join(["TABLE OF CONTENTS", "ARTICLE I DEFINITIONS 1", "Section 1.1 Definitions 1", "ARTICLE II THE MERGER 5",
                 "Section 2.1 The Merger 5", "Section 2.2 Closing 5", "ARTICLE III TERMINATION 9", "Section 3.1 Termination 9",
                 "Section 3.2 Termination Fees 10"])
BODY = "\n".join([
    "This AGREEMENT AND PLAN OF MERGER, dated as of March 3, 2025, is entered into by and among Parent Inc., Merger Sub Inc. and Target Corp.",
    "WHEREAS, the parties wish to merge.", "ARTICLE I", "DEFINITIONS", "Section 1.1 Definitions. As used herein:",
    *[f"“Term {i}” means the thing number {i} in this Agreement, as amended from time to time and in effect." for i in range(1, 8)],
    "“Company Termination Fee” means an amount equal to $125,000,000.",
    "ARTICLE II", "THE MERGER",
    "Section 2.1 The Merger. Upon the terms and subject to the conditions set forth in this Agreement, Merger Sub shall merge with and into "
    "the Company, and each Share shall be converted into the right to receive $56.50 in cash, without interest.",
    "Section 2.2 Closing. The closing shall take place on the third Business Day after the satisfaction of the conditions in Section 3.1, "
    "unless another date is agreed in writing by the parties hereto.",
    "ARTICLE III", "TERMINATION",
    "Section 3.1 Termination. This Agreement may be terminated by either party if the Merger has not been consummated on or before "
    "December 31, 2025 (the “End Date”), provided that the End Date shall be extended by thirty (30) days if needed.",
    "Section 3.2 Termination Fees. (a) The Company shall pay Parent the Company Termination Fee if this Agreement is terminated "
    "because of a Superior Proposal. Section 3.1 notwithstanding, nothing herein limits remedies.",
    "IN WITNESS WHEREOF, the parties have signed this Agreement."])
TEXT = TOC + "\n" + BODY


def chunks():
    return chunk_agreement(TEXT)


def test_chunker_skips_toc_and_keeps_sections():
    ch = chunks()
    secs = [c.section for c in ch if c.part == 1 and c.section[0].isdigit()]
    assert secs == ["1.1", "2.1", "2.2", "3.1", "3.2"]
    assert all("TABLE OF CONTENTS" not in c.text for c in ch if c.section[0].isdigit())
    assert any(c.section == "Preamble" and "dated as of March 3, 2025" in c.text for c in ch)


def test_resolve_section_numbers():
    ch = chunks()
    assert resolve("Section 3.02(a)", ch)[0].section == "3.2"
    assert resolve("3.1", ch)[0].section == "3.1"
    assert resolve("nonsense", ch) == []


def test_verifier_quote_and_numbers():
    ch = chunks()
    ok = check_field("offer_price_per_share", {"value": 56.5, "section": "2.1", "quote": "receive $56.50 in cash, without interest"}, ch)
    assert ok["status"] == "pass"
    wrong = check_field("offer_price_per_share", {"value": 57.0, "section": "2.1", "quote": "receive $56.50 in cash, without interest"}, ch)
    assert wrong["status"] == "fail" and "quote does not" in wrong["reasons"][0]
    elsewhere = check_field("offer_price_per_share", {"value": 56.5, "section": "3.1", "quote": "receive $56.50 in cash"}, ch)
    assert elsewhere["status"] == "fail" and "2.1" in elsewhere["reasons"][0]
    curly = check_field("outside_date", {"value": "2025-12-31", "section": "3.1", "quote": 'December 31, 2025 (the "End Date")'}, ch)
    assert curly["status"] == "pass"
    fee = check_field("target_termination_fee_usd", {"value": 125000000, "section": "1.1", "quote": "an amount equal to $125,000,000"}, ch)
    assert fee["status"] == "pass" and "Company Termination Fee" in fee["section_label"]
    assert check_field("go_shop_days", {"value": None, "section": None, "quote": None}, ch)["status"] == "not stated"
    res = verify({"offer_price_per_share": {"value": 56.5, "section": "2.1", "quote": "$56.50 in cash"}}, ch)
    assert res["summary"]["pass"] == 1 and res["fields"]["structure"]["status"] == "fail"      # missing -> fail


def test_numbers_and_dates_in_text():
    assert 30.0 in numbers_in("thirty (30) days") and 45.0 in numbers_in("forty-five days")
    assert 1.25e9 in numbers_in("$1.25 billion")
    assert {d.isoformat() for d in dates_in("on or before Sept. 28, 2026")} == {"2026-09-28"}


def test_expected_closing_parser():
    g = parse_expected_closing("in the second half of 2026", "2025-11-03")
    assert (g["lo"], g["hi"]) == ("2026-07-01", "2026-12-31")
    g = parse_expected_closing("in Q1 FY27", "2025-09-29", "0331")              # fiscal year ending March
    assert (g["lo"], g["hi"]) == ("2026-04-01", "2026-06-30")
    g = parse_expected_closing("by the end of 2025", "2025-06-02")
    assert g["lo"] == "2025-06-02" and g["hi"] == "2025-12-31"
    assert parse_expected_closing("subject to customary conditions", "2025-01-01") is None


def test_return_arithmetic():
    r = compute(offer=100.0, price=98.0, unaffected=80.0, days_to_close=120.0)
    sp = 100 / 98 - 1
    assert math.isclose(r["spread"], sp)
    assert math.isclose(r["break_even_p_break"], sp / (sp + P1["loss_if_break"]))
    assert math.isclose(r["p_mkt"], 2 / 20)
    pc = 1 - r["p_break"] - P1["p_topped"]
    er = pc * sp + P1["p_topped"] * (sp + P1["topping_bump"]) - r["p_break"] * P1["loss_if_break"]
    assert math.isclose(r["expected_return"], er)
    assert p_break_model(0.5, 0.05) > p_break_model(0.05, 0.05)
    assert compute(None, 98.0, 80.0, 120.0).get("spread") is None


def test_memo_number_check():
    allowed = numbers_in('{"spread": "1.20%", "price": "$207.52", "days": "235", "date": "2026-05-22", "fee": "$1.00 billion"}')
    years = {2026}
    assert memo_violations("The spread is 1.2% at $207.52, closing 2026-05-22 after 235 days; fee $1.0 billion.", allowed, years) == []
    bad = memo_violations("The spread is 2.4% and the fee $900 million (Section 8.3).", allowed, years)
    assert [b["token"] for b in bad] == ["2.4%", "$900 million"]


def test_meaning_rule_window_shop_is_not_a_go_shop():
    text = "\n".join(["Section 1.1 Definitions. As used herein:",
                      *[f"“Term {i}” means the thing number {i} in this Agreement, as amended from time to time and in effect." for i in range(1, 7)],
                      "“Window Shop Period” means the period ending at 11:59 p.m. on the date that is forty-five (45) days after the date of this Agreement.",
                      "“Go-Shop Period” means the period ending on the date that is thirty (30) days after the date of this Agreement.",
                      "Section 2.1 The Merger. Merger Sub shall merge with and into the Company on the terms set forth in this Agreement.",
                      "Section 2.2 Closing. The closing shall take place on the third Business Day after the conditions are satisfied."])
    ch = chunk_agreement(text)
    sec = next(c.id for c in ch if c.section == "1.1")
    bad = check_field("go_shop_days", {"value": 45, "section": sec, "quote": "the date that is forty-five (45) days after the date of this Agreement"}, ch)
    assert bad["status"] == "fail" and bad["reasons"][0].startswith("meaning")
    good = check_field("go_shop_days", {"value": 30, "section": sec, "quote": "the date that is thirty (30) days after the date of this Agreement"}, ch)
    assert good["status"] == "pass"


def test_live_quote_skips_unfinished_bar():
    import pandas as pd
    from mua.market import complete_bars
    h = pd.DataFrame({"Close": [107.72, 108.70, float("nan")]}, index=pd.to_datetime(["2026-11-23", "2026-11-24", "2026-11-25"]))
    c = complete_bars(h)
    assert len(c) == 2 and c["Close"].iloc[-1] == 108.70
    assert complete_bars(pd.DataFrame({"Close": [float("nan")]})) is None


def test_memo_break_risk_rules():
    from mua.memo import break_risk, break_risk_violations
    br = break_risk({"p_break": 0.026, "break_even_p_break": 0.128, "p_mkt": 0.148, "unaffected_price": 144.03, "price": 196.0,
                     "p_break_source": "P1 day-1 market logistic (p_mkt and spread)"})
    assert "below the break-even" in br["verdict"] and br["raw_market_implied"] == "14.8%"
    facts = {"break_risk": br}
    good = {"summary": "At $196.00 the spread is 4.59%. P1's calibrated break probability of 2.6% sits well below the 12.8% "
                       "break-even. The raw market-implied 14.8% assumes a fall back to the unaffected $144.03.",
            "risks": [], "thesis_breakers": [], "monitoring": []}
    assert break_risk_violations(good, facts) == []
    bad = {"summary": "The market-implied break probability of 14.8% is above the 12.8% break-even, so the spread pays thinly.",
           "risks": [], "thesis_breakers": ["The spread widens well beyond the 12.8% break-even break probability."], "monitoring": []}
    v = break_risk_violations(bad, facts)
    assert any("summary must weigh" in x for x in v)
    assert any("instead of" in x for x in v)
    assert any("spread is compared" in x for x in v)
