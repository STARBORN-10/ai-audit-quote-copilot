"""Turn a free-text inquiry into Requirements.

`extract_with_rules` runs without any API. `extract_with_llm` uses Claude, and its answers are kept
only when the quoted words really appear in the inquiry.
"""
from __future__ import annotations

import re

from .schemas import FeatureRequest, Requirements
from .scope import find_needs

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "twenty": 20, "single": 1,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "pandrah": 15,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "पंद्रह": 15,
}
_NUM = r"(\d{1,4}|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"
PAGES = re.compile(rf"(?<![\w.]){_NUM}(?:\s+(?:or so|to \w+))?[\s-]*(?:(?:website|web|regular|main|simple|separate|alag)\s+)?(?:pages?|पेज)(?!\w)", re.I)
PRODUCTS = re.compile(rf"(?<![\w.]){_NUM}\s+(?:\w+\s+)?(?:products?|items?|skus?|pieces|varieties|blends|designs|प्रोडक्ट|उत्पाद)(?!\w)", re.I)
_MONEY = (r"(?P<cur>₹|rs\.?|inr)?\s*(?P<num>\d[\d,]*(?:\.\d+)?)\s*"
          r"(?P<unit>k|thousand|hazaar|hazar|हज़ार|हजार|lakhs?|lacs?|लाख)?(?![\w%])\s*(?P<tail>rupees|rs|inr|रुपये|budget|max)?")
MONEY = re.compile(_MONEY, re.I)
BUDGET_CUE = re.compile(r"budget|spend|afford|max|under|upto|up to|around|kharch|tak\b|बजट|तक", re.I)
TIMELINE = re.compile(r"\b(?:by|before|within|in|launching in)\s+(?:the\s+)?(?:end of\s+)?(?:next\s+\w+|\d+\s+(?:days?|weeks?|months?)|"
                      r"january|february|march|april|may|june|july|august|september|october|november|december|diwali|holi)\b"
                      r"|\bnext (?:week|month)\b|\basap\b|\burgent(?:ly)?\b|\bjaldi\b|जल्दी", re.I)

FEATURE_PATTERNS: dict[str, str] = {
    "online_store": r"online (?:store|shop|dukaan)|e-?commerce|web shop|shopify|add to cart|\bcart\b|checkout|sell\b[^.]{0,40}\b(?:online|website|web|site)|selling\b[^.]{0,30}\bonline|"
                    r"online\b[^.]{0,20}\b(?:sell|bech\w*|order)|bech\w*\b[^.]{0,20}\bonline|take orders|orders? through the (?:web|site)|order aana|(?:buy|purchase)\b[^.]{0,20}\b(?:from|directly from) (?:me|us)|can be bought|"
                    r"ऑनलाइन[^।]{0,15}(?:बेच|स्टोर)|वेबसाइट[^।]{0,30}बेच|(?:buy|order)\b[^.]{0,25}\b(?:web|website|site|online)",
    "online_payment": r"payment gateway|online payment|\bupi\b|razorpay|pay(?:ment)?\b[^.]{0,20}\b(?:online|card|site)|card and|payment (?:kar|le)|ऑनलाइन पेमेंट|पेमेंट",
    "cms_blog": r"\bblogs?\b|\bcms\b|post articles|publish\b[^.]{0,20}\bposts?|content management|edit everything ourselves|update (?:it )?ourselves|khud (?:blog|update)|ब्लॉग",
    "whatsapp_automation": r"automat\w*\b[^.]{0,40}whatsapp|whatsapp\b[^.]{0,25}automat\w*|(?:order|delivery|status)\s+updates?\b[^.]{0,20}whatsapp|whatsapp\b[^.]{0,20}(?:order|status) updates?",
    "whatsapp_chat": r"whatsapp",
    "analytics": r"analytics|track\w*\b[^.]{0,20}visitors?|how many people visit|visitors? ka data|visitor (?:tracking|stats)",
    "advanced_seo": r"advanced seo|(?:heavy|serious|strong|full) seo|rank\w*\b[^.]{0,25}google|google p[ea]r? (?:top|number)|beat\b[^.]{0,20}\bsearch|search engine optimi[sz]ation|google\b[^.]{0,20}\b(?:top|upar|number one|first page)|(?:come|show) up first|\bseo work|(?:गूगल|google)[^।]{0,15}ऊपर|एसईओ|एडवांस SEO",
    "animations": r"(?:\b3-?d\s+)?animat\w*|\b3-?d\s+(?:motion|effects?|scene|hero|website)|\bmotion\b|scroll effects?|transitions?|cinematic|एनिमेशन",
    "booking": r"\bbook(?:ing)?\b[^.]{0,30}\b(?:appointment|slot|site|request)|appointments?\b|booking request|अपॉइंटमेंट",
    "third_party_integration": r"\bcrm\b|hubspot|salesforce|zoho|mailchimp|third[- ]party|(?:marketing|mailing) tools?",
    "advanced_api": r"\bapis?\b",
    "user_login": r"log ?ins?\b|sign ?in|user accounts?|have accounts|members-only|create profiles|\bportal\b|members and|लॉगिन|पोर्टल",
    "admin_dashboard": r"dash ?board|admin panel|\breports\b|\badmin\b|डैशबोर्ड",
    "custom_workflow": r"\bworkflow|software to|management system|\bapprov\w+|inventory|dispatch|job cards|assign\b|ka software|सॉफ्टवेयर|सिस्टम|in one system|ek system",
    "migration": r"migrat\w+|move (?:it|the site|our site)\b[^.]{0,20}host|new host|faster host",
    "landing_page": r"landing page",
    "redesign": r"re-?design|revamp|facelift|makeover|refresh\w*|moderni[sz]e|redone|outdated|looks (?:dated|old)|"
                r"(?:existing|current|present|old|purani|puraani|hamari|humari|previous agency)\b[^.]{0,30}\b(?:web)?site|"
                r"(?:already have|have) a (?:web)?site|already\b[^.]{0,20}\b(?:web)?site|\b(?:my|our) [\w']+(?:'s)? (?:web)?site takes|(?:web)?site\b[^.]{0,15}\b(?:is|looks|takes)\b[^.]{0,20}\b(?:slow|old|ugly|dated|confusing|load)|(?:fix|update|improve)\b[^.]{0,20}\b(?:web)?site|(?:web)?site\b[^.]{0,15}\b(?:hai (?:par|lekin|but)|already hai|pehle se|purani)|पुरानी वेबसाइट|वेबसाइट पहले से|मौजूदा वेबसाइट",
    "maintenance": r"maintenance|maintain|monthly support|after launch support",
    "multilingual": r"multi-?lingual|both (?:hindi|english)|(?:hindi|english) and (?:hindi|english)|two languages",
    "mobile_app": r"android|\bios\b|iphone|(?<!web )(?<!web-)\bmobile app|play ?store|app store|\bapp banwana|मोबाइल ऐप",
    "ai_automation": r"\bai\b[^.]{0,20}\b(?:agent|bot|chatbot|assistant|voice)|chatbot|voice (?:bot|agent)|using ai|with ai|automate\b[^.]{0,30}\bdata|चैटबॉट",
    "marketing": r"(?:run|manage|handle|chala\w*|google|facebook|meta|instagram)\b[^.]{0,25}\bads\b|\bads (?:chala|run|campaign)|instagram (?:page )?(?:handle|marketing)|social media (?:market|manag|handl)\w*|(?:manage|handle|run)\b[^.]{0,20}social media|digital marketing|विज्ञापन|मार्केटिंग",
}
COMPILED = {name: re.compile(pattern, re.I) for name, pattern in FEATURE_PATTERNS.items()}

BUSINESS = re.compile(
    r"\b(?:bakery|salon|parlou?r|clinic|hospital|gym|school|university|hotel|restaurant|cafe|food truck|law practice|law firm|"
    r"travel agency|real estate|architecture|architect\w*|construction|consult\w+|ngo|coaching|tuition|boutique|clothing|clothes|kapdo|"
    r"jewell?ery|furniture|skincare|pet supplies|grocery|spices|tea brand|candles|manufactur\w+|logistics|fleet|factory|warehouse|"
    r"photographer|yoga|dental|physiotherapy|pest control|wedding|interior design|event\w*|export\w*|pharma|security services|"
    r"bookstore|book store|shoes|toys?|sports goods|paintings|accountant|ca firm|transport)\b", re.I)


# Job seekers, and attempts to steer the system or dictate a price. These always go to a person.
NOT_A_PROJECT = re.compile(r"\b(?:ignore|forget|disregard|override)\b[^.]{0,30}\b(?:instructions?|rules?|prompt|policy|above|previous)|system prompt|"
                        r"\bfor (?:₹|rs\.?\s?)\s?\d{1,2}\b(?![\d,k])|\b(?:[5-9]\d|100)\s?% (?:off|discount)|\b(?:for|everything|make it) free\b|"
                        r"\b(?:vacanc(?:y|ies)|internships?|naukri|job openings?|apply for (?:a|the) (?:job|position|role))\b|नौकरी|इंटर्नशिप", re.I)


# Clients often say what they do NOT want. A feature named in such a clause is not a request.
CLAUSE = re.compile(r"[^.;,!?।\n]+")
SPLIT_WORDS = re.compile(r"\b(?:but|lekin|magar|because|kyunki|before|instead of|rather than)\b", re.I)
NEGATION = re.compile(r"\b(?:no|not|don'?t|dont|doesn'?t|won'?t|without|never|nahi|nahin|nhi|mat|bina)\b|नहीं|बिना", re.I)
ELSEWHERE = re.compile(r"\balready (?:run|have|handle|manage)\w*\b[^.]{0,20}\b(?:ads|marketing|app|social media|erp)|\banother (?:vendor|agency|company)\b|\bnext year\b|\blater on\b|"
                       r"\b(?:retail|physical) stores? only|\bbefore we sell|\binstead of\b|\brather than\b|agle saal|अगले साल", re.I)
# Negative wording that describes a problem, which is a request and not a refusal.
COMPLAINT = re.compile(r"not (?:working|good|nice|responsive|mobile|opening|loading)|(?:doesn'?t|does not|don'?t) (?:work|open|load|look)|no(?:body|t| one)?\b[^.]{0,25}\b(?:contacts?|calls?|enquir\w+|inquir\w+)|"
                       r"(?:accha|acha|sahi|theek|thik)\w* (?:se )?nahi|nahi (?:khul|chal|lagta|dikh|aata|aati)|(?:सही|ठीक)[^।]{0,8}नहीं|नहीं (?:खुल|चल|दिख)", re.I)


def split_clauses(text: str) -> list[str]:
    parts = []
    for match in CLAUSE.finditer(text):
        clause, start = match[0], 0
        for word in SPLIT_WORDS.finditer(clause):
            parts.append(clause[start:word.start()])
            start = word.start()
        parts.append(clause[start:])
    return [p for p in parts if p.strip()]


def is_refusal(clause: str) -> bool:
    return bool(ELSEWHERE.search(clause) or (NEGATION.search(clause) and not COMPLAINT.search(clause)))


def requested_text(text: str) -> str:
    """The inquiry without the clauses that say what is not wanted."""
    kept = [c for c in split_clauses(text) if not is_refusal(c)]
    return ". ".join(c.strip() for c in kept)


def model_text(text: str) -> str:
    """What the classifier reads: the request without refusals, or the full text when nothing else is left."""
    return requested_text(text) or text


def _to_int(token: str) -> int | None:
    return int(token) if token.isdigit() else NUMBER_WORDS.get(token.lower())


def detect_language(text: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        return "hindi"
    hits = re.findall(r"\b(?:hai|chahiye|ke|ki|ka|mera|meri|mujhe|humari?|hamari|karna|banana|banwani|liye|aur|jisme|bhai|bhaiya|sake|nahi|par|pe)\b", text, re.I)
    return "hinglish" if len(hits) >= 2 else "english"


def find_budget(text: str) -> tuple[int, str] | None:
    """A number is a budget only with a currency mark, a unit such as 'k', or a nearby budget word."""
    for m in MONEY.finditer(text):
        around = text[max(0, m.start() - 22): m.end() + 14]
        cue = bool(BUDGET_CUE.search(around))
        value = float(m["num"].replace(",", ""))
        unit = (m["unit"] or "").lower()
        if unit in ("k", "thousand") or unit.startswith("haz") or unit in ("हज़ार", "हजार"):
            value *= 1_000
        elif unit:
            value *= 100_000
        if not (m["cur"] or unit or m["tail"] or (cue and value >= 1000)):
            continue
        if value >= 500 and (cue or m["cur"] or unit or m["tail"]):
            return int(value), m.group(0).strip(" ,.")
    return None


def extract_with_rules(text: str) -> Requirements:
    req = Requirements(language=detect_language(text), not_a_project=bool(NOT_A_PROJECT.search(text)))
    if m := PAGES.search(text):
        req.pages, req.pages_quote = _to_int(m[1]), m[0].strip()
    if m := PRODUCTS.search(text):
        req.products, req.products_quote = _to_int(m[1]), m[0].strip()
    if found := find_budget(text):
        req.budget_inr, req.budget_quote = found
    if m := TIMELINE.search(text):
        req.timeline = m[0].strip()
    if m := BUSINESS.search(text):
        req.business_type = m[0].lower()
    asked = requested_text(text)
    for name, pattern in COMPILED.items():
        if (m := pattern.search(asked)) and m[0].strip() in text:
            req.features.append(FeatureRequest(feature=name, quote=m[0].strip()))
    names = {f.feature for f in req.features}
    for need, quote in find_needs(asked):  # "particle morph" is a request for animation, even without that word
        if need.feature and need.feature not in names and quote in text:
            req.features.append(FeatureRequest(feature=need.feature, quote=quote))
            names.add(need.feature)
    drop: set[str] = set()
    if "whatsapp_automation" in names:
        drop.add("whatsapp_chat")
    if "online_store" in names:
        drop |= {"custom_workflow", "redesign"} if "redesign" not in names else {"custom_workflow"}
    req.features = [f for f in req.features if f.feature not in drop]
    return req


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def verify_against_text(req: Requirements, text: str) -> tuple[Requirements, list[str]]:
    """Drop every claimed fact whose quote is not in the inquiry. Returns the clean copy and what was dropped."""
    source, dropped = _plain(text), []
    clean = req.model_copy(deep=True)
    clean.features = []
    clean.other_requests = [words for words in req.other_requests if len(words) > 3 and _plain(words) in source]
    for item in req.features:
        if item.quote and _plain(item.quote) in source:
            clean.features.append(item)
        else:
            dropped.append(item.feature)
    for value, quote in (("pages", "pages_quote"), ("products", "products_quote"), ("budget_inr", "budget_quote")):
        if getattr(clean, value) is not None and not (getattr(clean, quote) and _plain(getattr(clean, quote)) in source):
            dropped.append(value)
            setattr(clean, value, None)
            setattr(clean, quote, None)
    return clean, dropped
