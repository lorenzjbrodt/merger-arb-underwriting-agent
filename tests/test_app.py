"""Headless smoke test of the Streamlit app in replay mode (no API call, no network)."""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


@pytest.mark.skipif(not list((ROOT / "replays").glob("*.json")), reason="no recorded runs")
def test_app_replays_every_recorded_deal_and_version():
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=120).run()
    assert not at.exception
    if at.toggle and not at.toggle[0].value:
        at.toggle[0].set_value(True).run()
    assert not at.exception
    deals = at.selectbox[0].options
    assert deals
    for d in deals:
        at.selectbox[0].set_value(d).run()
        assert not at.exception
        assert any("underwriting memo" in m.value for m in at.markdown)
        for v in at.radio[0].options:
            at.radio[0].set_value(v).run()
            assert not at.exception


def test_app_opens_on_the_default_replay():
    default = (ROOT / "replays" / "default.txt")
    if not default.exists():
        pytest.skip("no default replay")
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=120).run()
    if at.toggle and not at.toggle[0].value:
        at.toggle[0].set_value(True).run()
    slug = default.read_text().strip()
    company = __import__("json").loads((ROOT / "replays" / f"{slug}.json").read_text())["deal"]["company"]
    assert at.selectbox[0].value.startswith(company)


def test_monitor_tab_opens_on_the_default_deal():
    if not list((ROOT / "replays" / "monitor").glob("*.json")):
        pytest.skip("no recorded monitor timeline")
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=120).run()
    if at.toggle and not at.toggle[0].value:
        at.toggle[0].set_value(True).run()
    assert not at.exception
    sel = at.selectbox(key="monitor_deal")
    default = (ROOT / "replays" / "default.txt").read_text().strip().split("_")[0]
    assert sel.value == default
    at.toggle(key="monitor_all").set_value(True).run()
    assert not at.exception
