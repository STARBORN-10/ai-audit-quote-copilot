"""Every published price, the pricing rules around it and the arithmetic."""
from datetime import date

import pytest

from copilot.pricing import build_quote, catalog, package_price, split_milestones
from copilot.schemas import FeatureRequest, Requirements, rupees

DURING, AFTER = date(2026, 12, 28), date(2027, 2, 1)


def need(*features, **fields) -> Requirements:
    return Requirements(features=[FeatureRequest(feature=f, quote=f) for f in features], **fields)


@pytest.mark.parametrize("key,offer,regular", [("launch", 4999, 9999), ("business", 9999, 17999), ("pro", 19999, 29999), ("ecommerce", 24999, 39999), ("custom_app", 35000, 59999)])
def test_published_package_prices(key, offer, regular):
    assert package_price(key, DURING) == offer
    assert package_price(key, date(2027, 1, 31)) == offer
    assert package_price(key, AFTER) == regular
    assert package_price(key, DURING, slots_left=False) == regular


@pytest.mark.parametrize("key,low,high", [("extra_page", 750, 1500), ("landing_page", 2999, 2999), ("cms_blog", 2999, None), ("online_payment", 2499, None),
                                          ("whatsapp_automation", 2999, None), ("advanced_api", None, None), ("migration", 1999, None)])
def test_published_addon_prices(key, low, high):
    assert (catalog()["addons"][key]["low"], catalog()["addons"][key]["high"]) == (low, high)


def test_worked_example_store_with_whatsapp_updates():
    quote = build_quote(need("online_store", "online_payment", "whatsapp_automation", products=20), "ecommerce", DURING)
    assert quote.total_low == 27998 and quote.open_ended and quote.total_label == "from ₹27,998"
    assert [i.key for i in quote.items] == ["ecommerce", "whatsapp_automation"]
    assert any("Online payments" in line for line in quote.not_charged)
    assert sum(m["amount"] for m in quote.milestones) == 27998


def test_payment_gateway_is_charged_outside_the_store_package():
    quote = build_quote(need("online_payment", pages=5), "business", DURING)
    assert quote.total_low == 9999 + 2499


@pytest.mark.parametrize("total", [1, 4999, 9999, 27998, 35000, 100001])
def test_milestones_always_add_up(total):
    assert sum(m["amount"] for m in split_milestones(total)) == total


def test_extra_pages_and_cheaper_option():
    quote = build_quote(need(pages=15), "pro", DURING)
    assert (quote.total_low, quote.total_high) == (19999 + 3 * 750, 19999 + 3 * 1500)
    cheaper = build_quote(need(pages=9), "pro", DURING).alternatives
    assert cheaper and cheaper[-1].low == 9999 + 2 * 750 and cheaper[-1].high == 9999 + 2 * 1500


def test_cheaper_option_is_hidden_when_it_drops_a_requested_feature():
    assert build_quote(need("animations", pages=9), "pro", DURING).alternatives == []


def test_too_many_products_goes_to_a_person_instead_of_inventing_a_rate():
    quote = build_quote(need("online_store", products=60), "ecommerce", DURING)
    assert quote.total_low == 24999 and any("60 products" in line for line in quote.needs_review)


def test_budget_messages():
    over = build_quote(need("online_store", budget_inr=10000), "ecommerce", DURING).budget_message
    assert "₹14,999 over" in over and "Business Website" in over
    assert build_quote(need(pages=3, budget_inr=5000), "launch", DURING).budget_message.startswith("Fits")
    assert "No published website package" in build_quote(need("online_store", budget_inr=2000), "ecommerce", DURING).budget_message


@pytest.mark.parametrize("feature", ["mobile_app", "ai_automation", "marketing"])
def test_services_without_a_price_are_never_priced(feature):
    quote = build_quote(need(feature), "needs_human", DURING)
    assert quote.total_low is None and quote.items == [] and quote.total_label == "Custom quote"


def test_unpriced_addon_is_flagged_not_hidden():
    quote = build_quote(need("advanced_api", pages=5), "business", DURING)
    assert quote.total_low == 9999 and quote.open_ended and any("custom quote" in line for line in quote.needs_review)


def test_every_line_item_matches_the_catalogue():
    cat = catalog()
    for package in cat["packages"]:
        for item in build_quote(need(*[k for k in cat["addons"] if k != "extra_page"], pages=5), package, DURING).items:
            if item.key == package:
                assert item.low == cat["packages"][package]["offer_price"]
            else:
                assert item.low == (None if cat["addons"][item.key]["low"] is None else cat["addons"][item.key]["low"] * item.quantity)


def test_indian_number_format():
    assert [rupees(v) for v in (999, 4999, 124999, 10000000)] == ["₹999", "₹4,999", "₹1,24,999", "₹1,00,00,000"]
