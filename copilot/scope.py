"""Is everything the client asked for in the price? One plain verdict for each request, with what cynbit.in says about it."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path

from .schemas import FEATURE_LABELS, Quote, Requirements

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Need:
    """A specific request that has no line of its own on the price list."""
    key: str
    label: str
    plain: str  # what it means, for someone who has never heard of it
    pattern: str
    feature: str | None  # the priced feature it belongs to, if any
    facts: tuple[str, ...] = ()
    motion: str = ""
    said: str = ""  # what cynbit.in says about it, when it does say something


NEEDS = (
    Need("particle_morph", "Particle morph", "Hundreds of small dots that float and change from one shape into another", r"particles?\b(?!\s?board)(?:[ -]\w+){0,2}?[ -]morph\w*|morph\w*[ -]particles?|particles?\b(?!\s?board)(?: (?:effects?|animations?|system|background))?|morph(?:ing|s)?\b(?: (?:effects?|animations?))?",
         "animations", ("pro_animation", "webgpu"), "particles"),
    Need("webgl", "Interactive 3D (WebGL)", "A real 3D scene that runs inside the browser", r"three\.?js|web ?gl\b|web ?gpu\b|shaders?\b|spline 3d|3-?d (?:models?|product view\w*|configurator|scene|globe)", "animations", ("pro_animation", "webgpu", "blog_3d"), said="cynbit.in writes about 3D in the browser in a blog post, not as a service with a price."),
    Need("3d", "3D animation", "Objects that turn and move with depth", r"3-?d (?:animat\w*|motion|effects?|hero|website)", "animations", ("pro_animation", "blog_3d")),
    Need("scroll", "Scroll and motion effects", "Parts of the page move as the visitor scrolls or points", r"gsap|parallax|lottie|framer motion|micro-?interactions?|scroll[- ](?:animations?|effects?|trigger\w*|driven|based)", "animations", ("pro_animation",)),
    Need("ar", "AR try-on", "Visitors see a product on themselves or in their room through the camera", r"(?-i:\bAR\b)(?: try-?on| fitting room| view)?|augmented reality|virtual try-?on|\btry-?on\b", None, ("ar_case", "blog_3d"), said="Cynbit has built this for a client."),
    Need("vr", "360° or virtual tour", "Visitors look around a place on the screen", r"360(?:°|[- ]degrees?)?[- ](?:view|tour|video|photos?)|virtual tour|(?-i:\bVR\b)|virtual reality", None, ("blog_3d",)),
    Need("multi_vendor", "Marketplace with many sellers", "Several sellers list products and each gets their own orders", r"multi-?\s?vendor(?: marketplace)?|multiple (?:sellers|vendors)|marketplace (?:website|app|platform|site)|like (?:amazon|flipkart|meesho)", "custom_workflow", ("custom_app",)),
    Need("recurring", "Repeating payments", "Customers are charged every month without paying by hand", r"recurring payments?|subscription (?:plans?|payments?|model|billing)|membership (?:plans?|payments?|fees?|subscriptions?)|auto-?(?:debit|pay)\b", "online_payment", ("gateway_price", "gateway_fees")),
    Need("tracking", "Live tracking", "Customers watch a delivery or vehicle move on a map", r"live (?:location |order |delivery )?tracking|real-?time tracking|\bgps\b(?: tracking)?", "custom_workflow", ("custom_app",)),
    Need("live_chat", "Live chat", "A person answers visitors in a chat window", r"live chat|tawk\.?to|intercom|zendesk|freshchat", "third_party_integration", ("advanced_integrations",)),
    Need("maps", "Google Map", "Visitors see where you are and get directions", r"google maps?\b|location map", None, ("basic_integrations",)),
    Need("dark_mode", "Dark mode", "Visitors can switch the site to dark colours", r"dark (?:mode|theme)", None, ("dark_mode",), said="cynbit.in mentions dark mode only in a testimonial, not as a website service."),
    Need("video", "Video background", "A video plays behind the first screen", r"video (?:background|hero|banner|header)|background video|hero video", None),
    Need("voice", "Voice assistant", "Visitors talk to the site or a phone agent", r"voice (?:agents?|assistants?|bots?|search)", "ai_automation", ("voice",), said="Cynbit lists AI voice agents as a service, without a price."),
)
COMPILED = {n.key: re.compile(rf"(?<!\w)(?:{n.pattern})", re.I) for n in NEEDS}
FEATURE_FACTS = {
    "online_store": ("ecommerce",), "online_payment": ("gateway_price", "gateway_fees"), "cms_blog": ("blog",), "whatsapp_chat": ("contact_form",), "whatsapp_automation": ("whatsapp_auto",), "analytics": ("analytics",),
    "advanced_seo": ("advanced_seo",), "animations": ("pro_animation",), "booking": ("basic_integrations",), "third_party_integration": ("advanced_integrations",), "advanced_api": ("api",), "user_login": ("custom_app",),
    "admin_dashboard": ("custom_app",), "custom_workflow": ("custom_app",), "migration": ("migration",), "landing_page": ("landing",), "redesign": ("redesign",), "maintenance": ("care",), "mobile_app": ("web_mobile",),
    "ai_automation": ("ai_agents",), "marketing": ("ads",),
}
# Requests the site only covers in general words, so the detail has to be agreed.
LOOSE = {"booking"}


@lru_cache(maxsize=1)
def facts() -> dict[str, dict]:
    rows = json.loads((DATA / "site_facts.json").read_text(encoding="utf-8"))
    return {row["id"]: {**row, "url": f"https://cynbit.in/{row['page']}"} for row in rows}


def find_needs(text: str) -> list[tuple[Need, str]]:
    """Specific requests in `text` with the words used. Each part of the text is counted once."""
    found, taken = [], []
    for need in NEEDS:
        if (m := COMPILED[need.key].search(text)) and not any(m.start() < end and start < m.end() for start, end in taken):
            found.append((need, m[0].strip()))
            taken.append(m.span())
    return found


def motion(text: str) -> str:
    return next((need.motion for need, _ in find_needs(text) if need.motion), "")


@dataclass
class Row:
    asked: str
    label: str
    verdict: str  # yes, extra, agree or no
    why: str
    plain: str = ""
    facts: list[dict] = field(default_factory=list)
    on_site: str = ""  # what cynbit.in says, or that it says nothing
    feature: str | None = None


VERDICTS = {"yes": "In this price", "extra": "Added to this price", "agree": "Agree the detail first", "no": "Not in this price"}


def packages_with(feature: str) -> list[str]:
    from .pricing import catalog, package_price
    from datetime import date
    out = []
    for key, pack in catalog()["packages"].items():
        if feature in pack["covers"]:
            amount = f"₹{package_price(key, date.today()):,}"
            out.append(f"{pack['name']} ({'from ' if pack['open_ended'] else ''}{amount})")
    return out


def judge(quote: Quote, feature: str | None, need: Need | None = None, asked: str = "") -> Row:
    """The verdict on one request for one quote. Only the price list decides, never a model."""
    from .pricing import catalog
    cat = catalog()
    label = need.label if need else FEATURE_LABELS[feature]
    ids = need.facts if need else FEATURE_FACTS.get(feature, ())
    row = Row(asked or label, label, "no", "", need.plain if need else "", [facts()[i] for i in ids], feature=feature)
    if need:
        row.on_site = need.said or f"None of the 39 cynbit.in pages we read mentions {_low(label)}." + (" The closest published words are below." if ids else "")
    pack = cat["packages"].get(quote.package)
    if pack is None:
        row.why = "This request needs a custom quote, so nothing is priced yet."
        return row
    if need and need.key == "maps" and quote.package in ("business", "pro"):
        row.verdict, row.why = "agree", f"{quote.package_name} includes {'basic' if quote.package == 'business' else 'advanced third-party'} integrations but does not say whether a map is one of them. Ask for it to be written into the scope."
        return row
    if feature is None:
        row.why = f"It is not on Cynbit's price list, so the {quote.package_name} price does not cover it. The team must quote it."
        return row
    line = next((i for i in quote.items if i.key == feature), None)
    included = feature in pack["covers"] or (feature == "online_store" and quote.package == "ecommerce") or (feature == "redesign" and (quote.package == "redesign" or "New website" in quote.items[0].reason))
    if line:
        row.verdict, row.why = "extra", f"Charged as {line.name}: {'custom quote' if line.low is None else ('from ' if line.open_ended else '') + f'₹{line.low:,}'}."
    elif included:
        row.verdict = "yes"
        row.why = {"online_store": "The store, cart and checkout are the package itself.", "redesign": "This is the job being priced."}.get(feature, f"{quote.package_name} includes {_low(FEATURE_LABELS[feature])}.")
    elif feature == "maintenance":
        row.verdict, row.why = "extra", "Billed monthly as a care plan, separate from the website price."
    elif feature == "whatsapp_chat":
        row.verdict, row.why = "agree", f"{quote.package_name} does not name a WhatsApp button. Ask for it to be written into the scope."
    else:
        others = [p for p in packages_with(feature) if not p.startswith(quote.package_name)]
        addon = cat["addons"].get(feature)
        row.why = f"{quote.package_name} does not include {_low(FEATURE_LABELS[feature])}." + (f" {_join(others)} does." if len(others) == 1 else f" {_join(others)} do." if others else " It has no published price." if not addon else "")
    if row.verdict in ("yes", "extra") and (need or feature in LOOSE):
        row.verdict = "agree"
        row.why += f" It does not say how far that goes, so have {_low(label)} written into the scope before you pay."
    return row


def _low(label: str) -> str:
    return label if label.split()[0] in ("WhatsApp", "AI", "AR", "VR", "3D", "Google") else label[0].lower() + label[1:]


def _join(names: list[str]) -> str:
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def coverage(text: str, req: Requirements, quote: Quote) -> list[Row]:
    """Every request with its verdict. Requests the app cannot place are listed too, never dropped."""
    from .extract import requested_text
    needs = find_needs(requested_text(text))
    rows = [judge(quote, need.feature, need, asked) for need, asked in needs]
    told = {need.feature for need, _ in needs}
    rows += [judge(quote, f.feature, None, f.quote) for f in req.features if f.feature not in told and f.feature != "redesign"]
    for words in dict.fromkeys([*unfamiliar(text), *req.other_requests]):
        if not any(words.lower() in r.asked.lower() or (r.plain and r.asked.lower() in words.lower()) for r in rows):
            rows.append(Row(words, "Not recognised", "agree", "We do not know what this needs, so we cannot say the price covers it. The team will check it with you.", on_site="We found nothing about this on the cynbit.in pages we read."))
    return sorted(rows, key=lambda r: ("no", "agree", "extra", "yes").index(r.verdict))


# ---------- requests the app has never seen ----------
WISH = re.compile(r"\b(?:need|needs|want|wants|would like|looking for|must have|should have|should be|should|include|including|require|requirement|add|with|featuring|chahiye|chaiye|jisme|jismein|lagana|hona)\b", re.I)
WORD = re.compile(r"[A-Za-z][A-Za-z'-]{3,}")


@lru_cache(maxsize=1)
def known_words() -> frozenset[str]:
    """Words seen in development inquiries, in the site's facts and in the case studies."""
    root = DATA.parent.parent / "data"
    text = " ".join(p.read_text(encoding="utf-8") for p in [*root.glob("dev*.psv"), *root.glob("round1*.psv"), DATA / "site_facts.json", DATA / "case_studies.json", DATA / "catalog.json", DATA / "common_words.txt"] if p.exists())
    return frozenset(w.lower() for w in WORD.findall(text))


THING = r"effects?|cursor|integration|features?|functionality|widget|plug-?in|calculator|configurator|generator|scanner|simulator|quiz|games?|ticketing|recognition|feedback|checkout|background|transitions?|slider|filters?|engine|tool"
NAMED_THING = re.compile(rf"\b((?:[A-Za-z][\w'-]*\s){{1,2}}(?:{THING}))\b", re.I)
PLAIN = re.compile(r"^(?:(?:a|an|the|my|our|your|and|or|with|for|some|any|of|to|in|ek|koi|good|nice|new|all|these|those|this|that|jisme|jismein|mujhe|other|more|basic|simple|need|want|have|add|should|include|online|website|site|page)\s+)+", re.I)


def unfamiliar(text: str) -> list[str]:
    """Specific things a client wishes for that match nothing we know. Names, places and typing mistakes are ignored."""
    from .extract import COMPILED as FEATURES
    from .extract import requested_text, split_clauses
    known, out = known_words(), []
    for clause in split_clauses(requested_text(text)):
        for pattern in COMPILED.values():
            clause = pattern.sub(". ", clause)
        wish = WISH.search(clause)
        if not wish:
            continue
        for m in NAMED_THING.finditer(clause):
            phrase = PLAIN.sub("", m[1]).strip()
            if " " in phrase and not any(f.search(phrase) for f in FEATURES.values()):
                out.append(phrase)
        # A word nobody has used before, right after the wish: "with holographic ...".
        for wish in WISH.finditer(clause):
            after = re.match(r"\W*((?:[\w'-]+\s+){0,1}?)([a-z][a-z'-]{4,})(\s[a-z][a-z'-]{3,})?", clause[wish.end():])
            if not after or _is_known(after[2], known):
                continue
            phrase = (after[2] + (after[3] or "")).strip()
            if not any(phrase in o or o in phrase for o in out):
                out.append(phrase)
    return out


def _is_known(word: str, known: frozenset[str]) -> bool:
    w = word.lower().removesuffix("'s")
    stems = {w, w.rstrip("s"), w + "s", re.sub(r"(?:ing|ed|er|ly|es)$", "", w), re.sub(r"(?:ing|ed)$", "e", w), re.sub(r"ies$", "y", w)}
    return bool(stems & known) or bool(get_close_matches(w, known, 1, 0.84))


def to_agree(rows: list[Row]) -> list[str]:
    """The open points as sentences, for the proposal and the team."""
    return [f'"{r.asked}": {r.why}' for r in rows if r.verdict in ("agree", "no") and r.asked != r.label]
