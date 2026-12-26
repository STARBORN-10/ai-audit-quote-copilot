import json
from datetime import date
from pathlib import Path

from copilot.document import to_html, to_pdf
from copilot.feedback import redact, to_training_rows
from copilot.pipeline import read_pdf, run

ROOT = Path(__file__).resolve().parent.parent
DAY = date(2026, 12, 28)


def page(name): return json.loads((ROOT / "samples" / f"{name}.json").read_text(encoding="utf-8"))


def test_hinglish_store_end_to_end():
    result = run("Namaste, meri kapdo ki dukaan hai. Online store chahiye, 20 products hai, UPI payment aur order updates WhatsApp par automatic jaye. Budget 30 hazaar.", use_ai=False, on=DAY)
    assert result.quote.package == "ecommerce" and result.quote.total_low == 27998
    assert result.requirements.products == 20 and result.requirements.budget_inr == 30000 and result.quote.budget_message.startswith("Fits")
    assert result.case["client"] in ("Urban Wardrobe", "EliteVogue")


def test_website_alone_becomes_a_redesign():
    result = run("", page("demo_shop"), use_ai=False, on=DAY)
    assert result.quote.package == "redesign" and result.quote.total_low == 4999 and result.audit.findings


def test_website_plus_store_request_becomes_a_store():
    assert run("We want to sell online with cart and checkout", page("demo_shop"), use_ai=False, on=DAY).quote.package == "ecommerce"


def test_html_in_a_message_is_escaped():
    result = run("Online store for <script>alert(1)</script> candles", use_ai=False, on=DAY)
    result.draft.title = "<script>alert(1)</script>"
    assert "<script>" not in to_html(result.draft, result.quote, False)


def test_pdf_is_made_and_readable():
    result = run("3 page website, budget 5000", use_ai=False, on=DAY)
    data = to_pdf(to_html(result.draft, result.quote, False))
    assert data[:4] == b"%PDF" and "4,999" in read_pdf(data) and "Draft for review" in read_pdf(data)


def test_contact_details_are_removed_before_saving():
    assert redact("Call +91 98765 43210 or me@shop.in") == "Call [phone] or [email]"
    assert to_training_rows([{"inquiry": "a|b\nc", "final": "launch"}]) == "launch|english|||||a b c\n"
