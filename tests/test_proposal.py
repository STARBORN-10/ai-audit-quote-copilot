import pytest

from copilot.llm import LLMUnavailable
from copilot.pricing import build_quote
from copilot.extract import extract_with_rules
from copilot.proposal import Draft, mentions_price, template_draft, write_draft


class Writer:
    def __init__(self, reply): self.reply = reply
    def ask(self, *args, **kwargs):
        if isinstance(self.reply, Exception): raise self.reply
        return self.reply


def scene():
    text = "Online store for candles with 20 products"
    req = extract_with_rules(text)
    return text, req, build_quote(req, "ecommerce")


def draft(summary): return Draft(title="Your store", summary=summary, plan=["Design", "Build", "Launch"], next_step="Reply to confirm.")


def test_clean_ai_text_is_used():
    text, req, quote = scene()
    assert write_draft(req, quote, text, claude=Writer(draft("A store for your candles.")))[1] == "claude"


@pytest.mark.parametrize("summary", ["All this for ₹1.", "A 50% discount applies.", "Only 20k in total.", "Rs 9999 only", "We guarantee sales", "Costs 24999"])
def test_ai_text_with_money_or_promises_is_rejected(summary):
    text, req, quote = scene()
    assert write_draft(req, quote, text, claude=Writer(draft(summary)))[1] == "template"


def test_api_failure_falls_back():
    text, req, quote = scene()
    assert write_draft(req, quote, text, claude=Writer(LLMUnavailable("down")))[1] == "template"


@pytest.mark.parametrize("text", ["A store with 20 products", "Seven pages in Hindi", "Launch in 3 stages"])
def test_ordinary_numbers_are_allowed(text):
    assert not mentions_price(text)


def test_template_never_mentions_prices():
    _, req, quote = scene()
    made = template_draft(req, quote)
    assert not mentions_price(" ".join([made.title, made.summary, *made.plan, made.next_step]))


def test_hinglish_trade_words_become_plain_english():
    from copilot.proposal import business_phrase
    assert business_phrase("kapdo") == "your clothing shop" and business_phrase("ngo") == "your NGO" and business_phrase("pest control") == "your business"
