"""Runs the real app screens without a browser."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def test_example_to_quote():
    app = AppTest.from_file(str(ROOT / "views" / "quote.py"), default_timeout=60).run()
    next(b for b in app.button if b.label == "Store on a small budget").click().run()
    next(b for b in app.button if b.label == "Prepare quote").click().run()
    assert not app.exception and any("E-commerce Website: ₹24,999" in h.value for h in app.header)
    assert any("₹14,999 over" in w.value for w in app.warning)


def test_empty_form_asks_for_input():
    app = AppTest.from_file(str(ROOT / "views" / "quote.py"), default_timeout=60).run()
    next(b for b in app.button if b.label == "Prepare quote").click().run()
    assert not app.exception and app.warning


def test_other_pages_open():
    for page in ("decisions.py", "results.py"):
        assert not AppTest.from_file(str(ROOT / "views" / page), default_timeout=60).run().exception
