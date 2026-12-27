"""Deterministic pricing. No model output ever becomes a price.

Every amount comes from data/catalog.json, which mirrors Cynbit's public price list.
"""
from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from .schemas import FEATURE_LABELS, LineItem, Option, Quote, Requirements, price_label, rupees

CATALOG_PATH = Path(__file__).parent / "data" / "catalog.json"

# Published services that have no public price. A person has to quote them.
UNPRICED = ("mobile_app", "ai_automation", "marketing")
# Requests with no published rate that can sit on top of a package.
UNPRICED_EXTRAS = {
    "multilingual": "More than one language has no published rate.",
    "advanced_seo": "Advanced SEO is only listed in Business Pro.",
    "animations": "Advanced animations are only listed in Business Pro.",
    "third_party_integration": "Third-party integrations are only listed in Business Pro and Custom Web Application.",
    "booking": "Appointment booking is not named on the price list.",
    "user_login": "User accounts are only listed in Custom Web Application.",
    "admin_dashboard": "An admin dashboard is only listed in Custom Web Application.",
    "custom_workflow": "Custom workflows are only listed in Custom Web Application.",
    "analytics": "Analytics setup is not listed in this package.",
}


@lru_cache(maxsize=1)
def catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def offer_is_live(on: date, slots_left: bool = True) -> bool:
    return slots_left and on <= date.fromisoformat(catalog()["offer"]["valid_until"])


def package_price(key: str, on: date, slots_left: bool = True) -> int:
    package = catalog()["packages"][key]
    return package["offer_price"] if offer_is_live(on, slots_left) else package["regular_price"]


def split_milestones(total: int) -> list[dict]:
    """50/30/20 in whole rupees. The last payment absorbs rounding, so the parts always add up."""
    stages, paid = [], 0
    rules = catalog()["milestones"]
    for index, rule in enumerate(rules):
        amount = total - paid if index == len(rules) - 1 else round(total * rule["share"] / 100)
        paid += amount
        stages.append({"share": rule["share"], "when": rule["when"], "amount": amount})
    return stages


def _addon(key: str, reason: str, words: str | None, quantity: int = 1) -> LineItem:
    rate = catalog()["addons"][key]
    return LineItem(
        key=key, name=rate["name"], quantity=quantity,
        low=None if rate["low"] is None else rate["low"] * quantity,
        high=None if rate["high"] is None else rate["high"] * quantity,
        open_ended=rate["open_ended"], reason=reason, client_words=words,
        rule=f"Add-on list: {rate['name']}, {price_label(rate['low'], rate['high'], rate['open_ended'])}"
             + (" each" if key == "extra_page" else ""),
    )


def _totals(items: list[LineItem]) -> tuple[int | None, int | None, bool]:
    priced = [i for i in items if i.low is not None]
    if not priced:
        return None, None, True
    low = sum(i.low for i in priced)
    open_ended = any(i.open_ended or i.low is None for i in items)
    high = None if open_ended else sum(i.high if i.high is not None else i.low for i in priced)
    return low, high, open_ended


def _alternatives(req: Requirements, package: str, low: int, on: date, slots_left: bool) -> list[Option]:
    """Cheaper ways to reach the same page count: a smaller package plus extra pages."""
    packages, options = catalog()["packages"], []
    order = ["launch", "business", "pro"]
    if package not in order or not req.pages:
        return options
    rate = catalog()["addons"]["extra_page"]
    for smaller in order[: order.index(package)]:
        extra = req.pages - packages[smaller]["max_pages"]
        lost = [FEATURE_LABELS[f.feature].lower() for f in req.features
                if f.feature in packages[package]["covers"] and f.feature not in packages[smaller]["covers"]]
        if extra <= 0 or lost:
            continue
        base = package_price(smaller, on, slots_left)
        option_low, option_high = base + extra * rate["low"], base + extra * rate["high"]
        if option_high < low:
            options.append(Option(
                title=f"{packages[smaller]['name']} + {extra} extra page{'s' if extra > 1 else ''}",
                low=option_low, high=option_high,
                detail=f"Same page count for less. Gives up the wider scope of {packages[package]['name']}.",
            ))
    return options


def _budget_message(req: Requirements, package: str, low: int | None, open_ended: bool,
                    options: list[Option], on: date, slots_left: bool) -> str | None:
    if not req.budget_inr or low is None:
        return None
    budget = req.budget_inr
    if low <= budget:
        note = " Confirm the final figure, because part of this price is a starting rate." if open_ended else ""
        return f"Fits the stated budget of {rupees(budget)}.{note}"
    gap = f"This scope starts at {rupees(low)}, which is {rupees(low - budget)} over the stated budget of {rupees(budget)}."
    fitting = [o for o in options if (o.high or o.low) <= budget]
    if fitting:
        best = fitting[-1]
        return f"{gap} {best.title} fits, at {price_label(best.low, best.high, False)}."
    affordable = [k for k in ("pro", "business", "launch") if package_price(k, on, slots_left) <= budget]
    if not affordable:
        return f"{gap} No published website package fits this budget."
    name, price = catalog()["packages"][affordable[0]]["name"], rupees(package_price(affordable[0], on, slots_left))
    if package == "ecommerce":
        return (f"{gap} {name} ({price}) fits as a first phase: show the products and take enquiries on WhatsApp, "
                "then add cart and checkout later.")
    return f"{gap} {name} ({price}) fits as a smaller first phase."


def _deciding_words(req: Requirements, package: str) -> str | None:
    """The client's words for a request that no cheaper package covers. That is why this package was chosen."""
    packages = catalog()["packages"]
    order = ["launch", "business", "pro", "custom_app"]
    if package not in order[1:]:
        return None
    cheaper = {f for name in order[:order.index(package)] for f in packages[name]["covers"]}
    return next((f.quote for f in req.features if f.feature in packages[package]["covers"] and f.feature not in cheaper), None)


def build_quote(req: Requirements, package: str, on: date | None = None, slots_left: bool = True) -> Quote:
    on = on or date.today()
    cat = catalog()
    review: list[str] = []
    questions: list[str] = []
    not_charged: list[str] = []
    terms = list(cat["terms"])
    basis = "launch offer" if offer_is_live(on, slots_left) else "regular"

    if package == "needs_human":
        asked = [FEATURE_LABELS[f.feature] for f in req.features if f.feature in UNPRICED]
        reason = f"{', '.join(asked)}: no published price." if asked else "The request does not match a published package."
        return Quote(
            package="needs_human", package_name="Needs a custom quote", items=[], included=[], not_charged=[],
            total_low=None, total_high=None, open_ended=True, price_basis=basis, milestones=[],
            needs_review=[reason], questions=["What should the finished system do, step by step?",
                                              "Which tools or systems do you use today?"],
            alternatives=[], terms=terms)

    pack = cat["packages"][package]
    price = package_price(package, on, slots_left)
    covers = set(pack["covers"])
    items = [LineItem(
        key=package, name=pack["name"], low=price, high=None if pack["open_ended"] else price,
        open_ended=pack["open_ended"], reason="Redesign of the current website" if package == "redesign" else "Smallest package that covers what was asked for",
        client_words=req.quote_for("online_store") or req.quote_for("redesign") or _deciding_words(req, package) or req.pages_quote or req.products_quote,
        rule=f"{'Add-on list' if package == 'redesign' else 'Package list'}: {pack['name']}, "
             f"{price_label(price, None if pack['open_ended'] else price, pack['open_ended'])} ({'add-on' if package == 'redesign' else basis} price)")]

    if pack["max_pages"] and req.pages and req.pages > pack["max_pages"]:
        extra = req.pages - pack["max_pages"]
        items.append(_addon("extra_page", f"{req.pages} pages asked for, {pack['max_pages']} included", req.pages_quote, extra))
    if pack["max_products"] and req.products and req.products > pack["max_products"]:
        review.append(f"{req.products} products asked for, {pack['max_products']} included. "
                      "No published rate for extra products, so the team must price them.")

    for wanted in req.features:
        key, label = wanted.feature, FEATURE_LABELS[wanted.feature]
        if key in ("redesign", "online_store", "maintenance"):
            continue
        if key in covers:
            if key in cat["addons"]:
                not_charged.append(f"{label}: already part of {pack['name']}, so the add-on is not charged.")
            if key == "cms_blog" and package == "business":
                review.append("Business Website lists CMS as optional. Confirm it is included at the package price.")
            if key == "booking":
                review.append("Appointment booking is assumed to be a basic integration. Confirm the tool.")
        elif key in cat["addons"]:
            items.append(_addon(key, f"{label} requested", wanted.quote))
        elif key in UNPRICED:
            review.append(f"{label} has no published price. Quote it separately.")
        elif key == "whatsapp_chat":
            review.append("A WhatsApp button is not named in this package. Confirm it is included.")
        elif key in UNPRICED_EXTRAS:
            review.append(UNPRICED_EXTRAS[key] + " Confirm scope and price.")

    if any(i.low is None for i in items):
        review.append("The total leaves out items that need a custom quote.")
    if package == "ecommerce":
        terms.append(cat["ecommerce_note"])
        if req.products is None:
            questions.append("How many products do you want to sell at launch? The package includes 25.")
    if package in ("launch", "business", "pro") and req.pages is None:
        questions.append("Roughly how many pages do you need, for example Home, About, Services and Contact?")
    if package == "custom_app":
        questions.append("Who will log in, and what should each type of user be able to do?")
    if package == "redesign":
        questions.append("How many pages does the current site have, and do you want to keep its content?")
    if req.budget_inr is None:
        questions.append("Do you have a budget range in mind?")
    if req.timeline is None:
        questions.append("When do you need this to be live?")

    low, high, open_ended = _totals(items)
    options = _alternatives(req, package, low, on, slots_left)
    care = None
    if req.wants("maintenance"):
        plan = cat["care_plans"]["growth"]
        care = f"{plan['name']}, {rupees(plan['monthly'])} a month ({plan['scope'].lower()}). Billed separately."

    return Quote(
        package=package, package_name=pack["name"], items=items, included=pack["includes"],
        not_charged=not_charged, total_low=low, total_high=high, open_ended=open_ended,
        price_basis=basis, milestones=split_milestones(low), needs_review=review, questions=questions[:3],
        alternatives=options, care_plan=care, terms=terms,
        budget_message=_budget_message(req, package, low, open_ended, options, on, slots_left))


def not_in_price(req: Requirements, quote: Quote) -> list[str]:
    """Requested features that this quote neither includes nor charges for."""
    if quote.package == "needs_human":
        return []
    paid = {item.key for item in quote.items}
    covers = catalog()["packages"][quote.package]["covers"]
    return [f.feature for f in req.features if f.feature in (*UNPRICED, *UNPRICED_EXTRAS) and f.feature not in covers and f.feature not in paid]


def rebuild_quote(req: Requirements, site: dict, on: date | None = None) -> Quote:
    """Price of replacing the current website with a new one of the same size. `site` comes from audit/style.js."""
    wanted = req.model_copy(deep=True)
    wanted.features = [f for f in wanted.features if f.feature != "redesign"]
    pages, has = wanted.pages or max(int(site.get("pages") or 1), 1), site.get("has") or {}
    if has.get("online_store") or wanted.wants("online_store"):
        package = "ecommerce"
    elif pages > 7 or wanted.wants("animations", "advanced_seo", "third_party_integration"):
        package = "pro"
    elif pages > 3 or has.get("cms_blog") or has.get("booking") or wanted.wants("booking", "cms_blog", "analytics"):
        package = "business"
    else:
        package = "launch"
    limit = catalog()["packages"][package]["max_pages"]
    wanted.pages = min(pages, limit) if limit else None
    quote = build_quote(wanted, package, on)
    found = f"The current homepage links to {pages} page{'s' if pages != 1 else ''}"
    quote.items[0].reason = f"New website of a similar size. {found}"
    quote.items[0].client_words = None
    if limit and pages > limit:
        quote.needs_review.append(f"{found}, and this package includes {limit}. Agree which pages move to the new website.")
    return quote
