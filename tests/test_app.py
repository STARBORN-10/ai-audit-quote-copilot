"""Runs the real app screens without a browser."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from copilot.pipeline import run
from ui import parts

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    """Screen tests must never spend credit, even on a machine that has a key."""
    monkeypatch.setattr("copilot.llm.has_key", lambda: False)
    monkeypatch.setattr("copilot.pipeline.has_key", lambda: False)


def click(app, label):
    return next(b for b in app.button if b.label == label).click().run()


def html(app) -> str:
    return " ".join(str(h.proto.body) for h in app.get("html"))


def quote_page():
    return AppTest.from_file(str(ROOT / "views" / "quote.py"), default_timeout=60).run()


def test_one_click_example_gives_a_quote():
    app = click(quote_page(), "Store on a small budget")
    assert not app.exception
    assert "₹24,999" in html(app) and "₹14,999 over" in html(app)


def test_website_example_shows_agents_and_numbered_findings():
    app = click(quote_page(), "Old shop website")
    assert not app.exception
    assert "checks passed" in html(app) and 'class="pin"' in html(app) and 'class="no">1<' in html(app)


def test_empty_forms_ask_for_input():
    for way_in, button in (("Start my new website", "Show my website and price"), ("Check my website", "Check my website"), ("Cynbit team: turn a client's message into a quote", "Prepare quote")):
        app = click(click(quote_page(), way_in), button)
        assert not app.exception and app.warning, way_in


def test_private_address_is_refused_with_a_clear_message():
    app = click(quote_page(), "Check my website")
    app.text_input(key="site").set_value("http://127.0.0.1/").run()
    app = click(app, "Check my website")
    assert not app.exception and app.error and app.text_input(key="site").value == "http://127.0.0.1/"


def test_new_website_shows_design_and_price_and_keeps_the_answers():
    app = click(click(quote_page(), "Start my new website"), "Fill in an example for me")
    assert not app.exception and "gulmoharsarees.in" in html(app) and "₹24,999" in html(app)
    app = click(app, "Show my website and price")
    assert not app.exception and 'class="handset"' in html(app) and "Fits your budget" in html(app) and "You wrote:" in html(app) and "Client's words" not in html(app)
    assert "Gulmohar Sarees" in app.text_input(key="draft_title").value
    assert any("40 products asked for, 25 included" in m.value for m in app.markdown)
    app = click(app, "Change my answers")
    assert app.text_input(key="name").value == "Gulmohar Sarees" and app.number_input(key="budget").value == 30000


def test_upgrade_advises_a_new_site_and_the_proposal_follows_the_choice():
    app = click(quote_page(), "Old shop website")
    assert app.session_state.package == "launch" and "Launch Website" in app.text_input(key="draft_title").value
    app = click(app, "Choose this")
    assert app.session_state.package == "redesign" and "redesign" in app.text_input(key="draft_title").value.lower()
    app.text_input(key="draft_title").set_value("Our own title").run()
    app = click(app, "Choose this")
    assert app.session_state.package == "launch" and app.text_input(key="draft_title").value == "Our own title"


def test_healthy_website_is_not_sold_a_new_design():
    app = click(quote_page(), "Cynbit's own homepage")
    assert not app.exception and app.session_state.package == "redesign" and 'class="handset"' not in html(app)
    assert any("does not need a new design" in h.value for h in app.header)


def test_other_pages_open():
    for page in ("decisions.py", "results.py"):
        assert not AppTest.from_file(str(ROOT / "views" / page), default_timeout=60).run().exception


def test_highlights_escape_html_and_never_overlap():
    result = run("Online store for <script>alert(1)</script> candles, 20 products, UPI payment", use_ai=False)
    text = parts.marked(result.inquiry, result.requirements)
    assert "<script>" not in text and text.count("<mark>") >= 3
    found = parts.spans(result.inquiry, result.requirements)
    assert all(a[1] <= b[0] for a, b in zip(found, found[1:]))


def test_questions_tab_answers_about_an_unusual_request():
    app = click(quote_page(), "Cynbit team: turn a client's message into a quote")
    app.text_area[0].set_value("I need a 5 page website for my design studio with a strong particle morph effect")
    app = click(app, "Prepare quote")
    assert not app.exception and "Agree the detail first" in html(app) and "₹19,999" in html(app)
    app.text_input(key="question").set_value("Kitne din lagenge?")
    app = click(app, "Ask")
    assert not app.exception and "we will not guess" in html(app) and any("Kitne din" in s.value for s in app.subheader)
