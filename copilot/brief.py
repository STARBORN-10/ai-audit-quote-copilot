"""Turn simple answers into the same kind of message a client would write, so both go through one tested path."""
from __future__ import annotations

# What a visitor can tick: label, icon, the sentence it adds.
GOALS = {
    "Sell products online": (":material/shopping_bag:", "I want an online store."),
    "Take payments": (":material/payments:", "It should take online payment."),
    "Take bookings": (":material/event_available:", "Customers should be able to book appointments."),
    "WhatsApp button": (":material/chat:", "Add a WhatsApp button."),
    "Automatic WhatsApp updates": (":material/forum:", "Send automatic order updates on WhatsApp."),
    "Blog or news": (":material/article:", "I want a blog."),
    "Customer login": (":material/lock:", "Customers need a login."),
    "Rank higher on Google": (":material/trending_up:", "I want advanced SEO."),
    "Moving 3D homepage": (":material/view_in_ar:", "I want a 3D animation on the homepage."),
    "Hindi and English": (":material/translate:", "It should be in Hindi and English."),
}
SIZES = {"Small, up to 3 pages": 3, "Medium, up to 7": 7, "Large, up to 12": 12, "Not sure": None}
WHEN = {"No hurry": "", "As soon as possible": "I need it ASAP.", "Within a month": "I need it within 1 month.", "Within 3 months": "I need it within 3 months."}
FIXES = {
    "Look modern": "It looks old.", "Work better on phones": "It should work well on phones.", "Load faster": "It is slow to load.",
    "Get more enquiries": "Nobody contacts us through it.", "Start selling online": "I want an online store.", "Take bookings": "Customers should be able to book appointments.",
    "Add 3D or animation": "I want a 3D animation on the homepage.",
}


def _common(budget: int | None, when: str | None, words: str) -> list[str]:
    return [f"My budget is ₹{budget:,}." if budget else "", WHEN.get(when or "", ""), words.strip()]


def new_website(name: str, trade: str, goals: list[str], size: str | None, products: int | None, budget: int | None, when: str | None, words: str) -> str:
    who = ", ".join(x.strip() for x in (name, trade) if x and x.strip())
    pages = SIZES.get(size or "")
    parts = [f"I need a new website for my business{': ' + who if who else ''}.", *(GOALS[g][1] for g in goals or []), f"I need {pages} pages." if pages else "",
             f"I have {products} products to sell." if products and "Sell products online" in (goals or []) else "", *_common(budget, when, words)]
    return " ".join(p for p in parts if p)


def upgrade(goals: list[str], budget: int | None, when: str | None, words: str) -> str:
    return " ".join(p for p in ["Please redesign our existing website.", *(FIXES[g] for g in goals or []), *_common(budget, when, words)] if p)
