"""Prepare spoken words for the form.

The browser turns speech into text. For Hindi it writes everything in Devanagari, English words too ("कार्ट", "वेबसाइट"),
and it leaves out full stops. `tidy` puts both right, and `answers` works out which boxes on the form the words already fill.
"""
from __future__ import annotations

import re
import unicodedata

from .concept import KINDS, kind_of
from .extract import extract_with_rules, requested_text


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# English words as Hindi speech recognition writes them. One line per English word, with the spellings that occur.
_LOANS = {
    "website": "वेबसाइट वेबसाईट वैबसाइट", "app": "ऐप एप", "online": "ऑनलाइन ऑनलाईन", "store": "स्टोर", "shop": "शॉप", "cart": "कार्ट", "checkout": "चेकआउट",
    "payment": "पेमेंट पेमेन्ट", "gateway": "गेटवे", "UPI": "यूपीआई यूपीआइ", "WhatsApp": "व्हाट्सएप व्हाट्सऐप व्हाट्सअप वॉट्सऐप वाट्सएप वॉट्सएप", "button": "बटन", "chat": "चैट",
    "order": "ऑर्डर आर्डर", "orders": "ऑर्डर्स", "update": "अपडेट", "updates": "अपडेट्स", "automatic": "ऑटोमेटिक ऑटोमैटिक", "product": "प्रोडक्ट", "products": "प्रोडक्ट्स", "item": "आइटम", "items": "आइटम्स",
    "page": "पेज", "pages": "पेजेस पेजेज", "home page": "होमपेज", "design": "डिजाइन डिज़ाइन", "redesign": "रीडिजाइन रिडिजाइन रीडिज़ाइन रिडिज़ाइन", "modern": "मॉडर्न", "simple": "सिंपल",
    "appointment": "अपॉइंटमेंट अपॉइन्टमेंट अपॉइंटमेन्ट अप्वाइंटमेंट अपॉइंटमैंट अपाइंटमेंट अप्वाइन्टमेंट", "appointments": "अपॉइंटमेंट्स अप्वाइंटमेंट्स", "booking": "बुकिंग", "book": "बुक", "table": "टेबल", "menu": "मेनू मेन्यू", "room": "रूम", "call": "कॉल", "calls": "कॉल्स", "enquiry": "इंक्वायरी इन्क्वायरी इंक्वारी इनक्वायरी", "hello": "हेलो हैलो", "login": "लॉगिन लॉगइन", "dashboard": "डैशबोर्ड", "admin": "एडमिन", "portal": "पोर्टल", "software": "सॉफ्टवेयर सॉफ़्टवेयर", "system": "सिस्टम",
    "blog": "ब्लॉग", "SEO": "एसईओ", "Google": "गूगल", "ranking": "रैंकिंग", "rank": "रैंक", "site": "साइट साईट", "dealer": "डीलर", "dealers": "डीलर्स", "approve": "अप्रूव", "teacher": "टीचर", "trainer": "ट्रेनर", "single": "सिंगल", "link": "लिंक", "number": "नंबर", "location": "लोकेशन", "map": "मैप", "banner": "बैनर", "slider": "स्लाइडर", "result": "रिजल्ट", "results": "रिजल्ट्स", "animation": "एनिमेशन एनीमेशन", "3D": "थ्रीडी", "video": "वीडियो", "photo": "फोटो फ़ोटो", "gallery": "गैलरी", "logo": "लोगो",
    "budget": "बजट", "customer": "कस्टमर", "customers": "कस्टमर्स", "business": "बिजनेस बिज़नेस", "service": "सर्विस", "services": "सर्विसेज सर्विसेस", "contact": "कॉन्टैक्ट कांटेक्ट", "form": "फॉर्म फ़ॉर्म", "mobile": "मोबाइल", "phone": "फोन फ़ोन",
    "slow": "स्लो", "fast": "फास्ट फ़ास्ट", "student": "स्टूडेंट", "students": "स्टूडेंट्स", "coaching": "कोचिंग", "centre": "सेंटर", "school": "स्कूल", "college": "कॉलेज", "class": "क्लास", "course": "कोर्स", "courses": "कोर्सेज कोर्सेस",
    "bakery": "बेकरी", "cake": "केक", "restaurant": "रेस्टोरेंट रेस्टोरेन्ट रेस्टुरेंट", "cafe": "कैफे कैफ़े", "hotel": "होटल", "homestay": "होमस्टे", "clinic": "क्लिनिक क्लीनिक", "hospital": "हॉस्पिटल", "doctor": "डॉक्टर", "dental": "डेंटल", "yoga": "योगा", "gym": "जिम",
    "salon": "सैलून", "parlour": "पार्लर", "beauty": "ब्यूटी", "boutique": "बुटीक", "jewellery": "ज्वेलरी ज्वैलरी", "fashion": "फैशन फ़ैशन", "furniture": "फर्नीचर फ़र्नीचर", "interior": "इंटीरियर", "studio": "स्टूडियो", "travel": "ट्रैवल", "tour": "टूर",
    "portfolio": "पोर्टफोलियो", "photographer": "फोटोग्राफर फ़ोटोग्राफ़र", "company": "कंपनी", "agency": "एजेंसी", "particle": "पार्टिकल", "morph": "मॉर्फ मोर्फ मार्फ", "effect": "इफेक्ट इफ़ेक्ट", "scroll": "स्क्रॉल", "chatbot": "चैटबॉट", "AI": "एआई",
    "urgent": "अर्जेंट", "month": "मंथ", "week": "वीक", "minute": "मिनट", "option": "ऑप्शन", "feature": "फीचर फ़ीचर", "features": "फीचर्स फ़ीचर्स", "price": "प्राइस", "discount": "डिस्काउंट", "free": "फ्री फ़्री", "work": "वर्क", "project": "प्रोजेक्ट", "projects": "प्रोजेक्ट्स", "client": "क्लाइंट", "clients": "क्लाइंट्स", "team": "टीम", "sale": "सेल", "sell": "सेल्ल", "collection": "कलेक्शन", "professional": "प्रोफेशनल प्रोफ़ेशनल", "premium": "प्रीमियम", "old": "ओल्ड", "new": "न्यू", "speed": "स्पीड", "load": "लोड", "open": "ओपन", "desktop": "डेस्कटॉप", "laptop": "लैपटॉप", "language": "लैंग्वेज", "Hindi": "हिंदी हिन्दी", "member": "मेंबर", "members": "मेंबर्स", "account": "अकाउंट", "register": "रजिस्टर", "report": "रिपोर्ट", "reports": "रिपोर्ट्स", "real estate": "रियलएस्टेट", "property": "प्रॉपर्टी", "architect": "आर्किटेक्ट", "tiffin": "टिफिन टिफ़िन", "sweets": "स्वीट्स", "shoes": "शूज", "dress": "ड्रेस", "academy": "एकेडमी अकादमी", "institute": "इंस्टीट्यूट", "tuition": "ट्यूशन", "resort": "रिसॉर्ट", "taxi": "टैक्सी", "spa": "स्पा", "makeup": "मेकअप", "bridal": "ब्राइडल", "delivery": "डिलीवरी", "tracking": "ट्रैकिंग", "inventory": "इन्वेंटरी", "API": "एपीआई", "CRM": "सीआरएम", "WordPress": "वर्डप्रेस", "English": "इंग्लिश", "Instagram": "इंस्टाग्राम",
}
LOANS = {_nfc(hindi): english for english, spellings in _LOANS.items() for hindi in spellings.split()}
# Words `extract` already knows in Hindi script. In a Hindi message they stay Hindi, in the spelling it knows.
_KNOWN = "website online store payment page product blog SEO Google animation appointment login portal dashboard software system budget".split()
HINDI = {_nfc(spelling): _nfc(_LOANS[word].split()[0]) for word in _KNOWN for spelling in _LOANS[word].split()}
_NUMBERS = {"एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14, "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18,
            "उन्नीस": 19, "बीस": 20, "पच्चीस": 25, "तीस": 30, "पैंतीस": 35, "चालीस": 40, "पैंतालीस": 45, "पचास": 50, "साठ": 60, "सत्तर": 70, "पचहत्तर": 75, "अस्सी": 80, "नब्बे": 90, "सौ": 100, "डेढ़": 1.5, "ढाई": 2.5}
NUMBERS = {_nfc(word): value for word, value in _NUMBERS.items()}
# Everyday Hindi words, spelled the way people type them on a phone.
_ROMAN = {
    "मुझे": "mujhe", "मेरा": "mera", "मेरी": "meri", "मेरे": "mere", "हमें": "hame", "हमारी": "hamari", "हमारा": "hamara", "हमारे": "hamare", "अपना": "apna", "अपनी": "apni", "अपने": "apne", "मैं": "main", "हम": "hum",
    "के": "ke", "का": "ka", "की": "ki", "को": "ko", "से": "se", "में": "mein", "पर": "par", "और": "aur", "या": "ya", "भी": "bhi", "तो": "to", "यह": "yeh", "ये": "ye", "वह": "woh", "वो": "wo", "है": "hai", "हैं": "hain", "हो": "ho", "था": "tha", "थी": "thi",
    "लिए": "liye", "साथ": "saath", "चाहिए": "chahiye", "चाहिये": "chahiye", "नहीं": "nahi", "बनाना": "banana", "बनवाना": "banwana", "बनवानी": "banwani", "करना": "karna", "करनी": "karni", "कर": "kar", "सकें": "sake", "सके": "sake", "सकते": "sakte",
    "एक": "ek", "नया": "naya", "नयी": "nayi", "नई": "nayi", "पुरानी": "purani", "पुराना": "purana", "दुकान": "dukaan", "दुकानें": "dukaane", "साड़ी": "saree", "साड़ियां": "sarees", "साड़ियों": "sareeyon", "कपड़े": "kapde", "कपड़ों": "kapdo", "मिठाई": "mithai",
    "हजार": "hazaar", "हज़ार": "hazaar", "लाख": "lakh", "रुपये": "rupees", "जल्दी": "jaldi", "महीने": "mahine", "हफ्ते": "hafte", "लोग": "log", "बेचना": "bechna", "बेचने": "bechne", "बेचनी": "bechni", "जिसमें": "jisme", "जिससे": "jisse", "उसमें": "usme", "उसको": "usko",
    "कोई": "koi", "ऊपर": "upar", "धीरे": "dheere", "धीमा": "dheema", "चलती": "chalti", "खुलती": "khulti", "आता": "aata", "आती": "aati", "आए": "aaye", "ठीक": "theek", "सही": "sahi", "जयपुर": "Jaipur", "दिल्ली": "Delhi", "मुंबई": "Mumbai", "जोधपुर": "Jodhpur", "उदयपुर": "Udaipur", "कोटा": "Kota", "राजस्थान": "Rajasthan", "मेरेको": "mereko", "हूं": "hoon", "हूँ": "hoon", "बना": "bana", "दो": "do", "दीजिए": "dijiye", "मिठाइयां": "mithaiyan", "गहने": "gehne", "जूते": "joote", "किताबें": "kitabein", "खाना": "khana", "यात्रा": "yatra", "शादी": "shaadi", "घर": "ghar", "गई": "gayi", "गया": "gaya", "गए": "gaye", "हुई": "hui", "सिर्फ": "sirf", "सिर्फ़": "sirf", "जरूरत": "zaroorat", "ज़रूरत": "zaroorat", "मरीज": "mareez", "मरीज़": "mareez", "किराना": "kirana", "किराने": "kirane", "लड़के": "ladke", "बच्चों": "bachchon", "हमारे यहां": "hamare yahan", "वहां": "wahan", "यहां": "yahan", "जहां": "jahan", "जहाँ": "jahan", "करें": "karein", "क्या": "kya", "बहुत": "bahut", "अच्छा": "accha", "अच्छी": "acchi", "ग्राहक": "grahak", "मेहंदी": "mehndi", "धीमी": "dheemi", "तक": "tak", "वाली": "wali", "वाला": "wala", "नमस्ते": "namaste", "लेकिन": "lekin", "मगर": "magar", "क्योंकि": "kyunki", "बिना": "bina",
}
ROMAN = {_nfc(hindi): latin for hindi, latin in _ROMAN.items()}

_CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह", "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split()))
_VOWELS = dict(zip("अआइईउऊऋएऐओऔऑ", "a aa i ee u u ri e ai o au o".split()))
_SIGNS = dict(zip("ािीुूृेैोौॉ", "aa i ee u u ri e ai o au o".split()))
_DOTTED = {"ड": "d", "ढ": "dh", "ज": "z", "फ": "f"}
_WORD = re.compile(r"[\u0900-\u0963\u0970-\u097F]+")


def _letters(word: str) -> str:
    """Letter by letter, for words that are not in the lists. The silent 'a' is dropped at the end and inside, as people do."""
    parts: list[list[str]] = []  # [consonants, vowel]
    for ch in word:
        if ch in _CONSONANTS:
            parts.append([_CONSONANTS[ch], "a"])
            last = ch
        elif ch in _VOWELS:
            parts.append(["", _VOWELS[ch]])
        elif ch in _SIGNS and parts:
            parts[-1][1] = _SIGNS[ch]
        elif ch == "्" and parts:
            parts[-1][1] = ""
        elif ch == "़" and parts:
            parts[-1][0] = _DOTTED.get(last, parts[-1][0])
        elif ch in "ंँ" and parts:
            parts.append(["n", ""])
    if len(parts) > 1 and parts[-1][1] == "a":
        parts[-1][1] = ""
    if len(parts) > 1 and word[-1] in "ाी":  # 'kamra' and 'chalti', not 'kamraa' and 'chaltee'
        parts[-1][1] = "a" if word[-1] == "ा" else "i"
    for i in range(len(parts) - 2, 0, -1):
        if parts[i][1] == "a" and parts[i][0] and parts[i - 1][1] and parts[i + 1][0] and parts[i + 1][1]:
            parts[i][1] = ""
    return "".join(a + b for a, b in parts)


# Words speech recognition is known to mix up, corrected only where the right word is clear from what surrounds it.
_MISHEARD = [(re.compile(pattern, re.I), right) for pattern, right in (
    ("(?<![\u0900-\u097F])बकरी(?= (?:है|हैं|के|की|का|शॉप|चलाता|चलाती|और)(?![\u0900-\u097F]))", "बेकरी"),  # goat, for bakery
    ("(?<![\u0900-\u097F])(?:सालों|सलून|सैलुन|सैलॉन|सलोन)(?= (?:के लिए|की|का|है|और)(?![\u0900-\u097F]))", "सैलून"),  # years, for salon
    ("पार्टिकल (?:मोर|मोड|मोव|मूव|मौत)(?![\u0900-\u097F])", "पार्टिकल मॉर्फ"), ("(?:मार्कशीट|वहां से|वहाँ से|वॉट्सअप|वाट्सअप|वॉट्स अप|व्हाट्स ऐप|व्हाट्स एप) (?=बटन|चैट)", "व्हाट्सएप "), ("(?<![\u0900-\u097F])साथ (?=पेज)", "सात "),
    ("ब्लॉक(?= (?:भी|नहीं|और|चाहिए|या|के साथ)(?![\u0900-\u097F]))", "ब्लॉग"), ("होम (?=पेज)", "होम"),
    (r"\b(want|need|add|have|with|without|no|any)( an?)? block\b", r"\1\2 blog"),
    (r"\b(?:but it|but it's|but its|budget it|bajat|badget) (?:is )?(?=(?:rs\.?|₹|around|about|only|up ?to)?\s*\d)", "budget is "),
    (r"\b(?:what's ?app|whats app|watsapp|vats ?app|what sap)\b", "WhatsApp"), (r"\bvid (?=[a-z])", "with "), (r"\bat?tend (?=pages?\b)", "a ten "), ("नमस्ते (?=के लिए|की वेबसाइट)", "होमस्टे "), (r"\bweb ?side\b|\bweb site\b", "website"),
    (r"\btakes to (?=long|much)", "takes too "), (r"\bpartical\b", "particle"), (r"\b(?:particle|article) (?:more|mor|morf|moth|mouse|move)\b", "particle morph"), (r"\bthree d\b|\b3 d\b", "3D"))]


def _corrected(text: str) -> str:
    for pattern, right in _MISHEARD:
        text = pattern.sub(right, text)
    return text


def roman(text: str) -> str:
    """Hindi script to the Roman spelling used in Hinglish messages."""
    return _WORD.sub(lambda m: LOANS.get(m[0]) or ROMAN.get(m[0]) or _letters(m[0]), _nfc(text)).replace("।", ".")


def _amounts(text: str) -> str:
    """'पंद्रह हजार रुपए' becomes '15000 रुपये', so that the price rules can read it."""
    text = re.sub(r"रु(?:पए|पया|पयों|पै|पयै)(?![\u0900-\u097F])", "रुपये", text)
    words = "|".join(sorted(NUMBERS, key=len, reverse=True))

    def number(m: re.Match) -> str:
        return str(round((NUMBERS[m[1]] if m[1] in NUMBERS else float(m[1])) * (100_000 if m[2] == "लाख" else 1_000)))
    return re.sub(rf"(?<![\u0900-\u097F\d.])({words}|\d+(?:\.\d+)?)\s*({_nfc('हज़ार')}|हजार|लाख)(?![\u0900-\u097F])", number, text)


def _stops(text: str, stop: str = ".") -> str:
    """Speech has no full stops. Without them, one 'nahi chahiye' would cancel everything said before it."""
    text = re.sub(r"((?:चाहिए|चाहिये|chahiye|chahie))\s+(?=\S)(?!जिस|jis|था|थी|tha\b|thi\b|है|hai\b|होगा|hoga\b|के |ke |[.,।])", rf"\1{stop} ", text, flags=re.I)
    text = re.sub(r"(?<![\w\u0900-\u097F])(है|हैं|हूं|हूँ|hai|hain|hoon)\s+(?!(?:और|aur|पर|par|उस[\u0900-\u097F]*|us\w*|जिस[\u0900-\u097F]*|jis\w*|कि|ki|तो|to|लेकिन|lekin|मगर|magar|या|ya|क्योंकि|kyunki|ना|na)(?![\w\u0900-\u097F]))(?=\S+\s+\S)", rf"\1{stop} ", text, flags=re.I)
    text = re.sub(r"(?<=\w)(?<!\band)(?<!\bis)(?<!\bor)(?<!\bthere)(?<!\bhas)(?<!\bhave)(?<!\bwith)(?<!\bget)(?<!\bgets)\s+(?=no (?!one\b|body\b|longer\b|more\b|matter\b|problem\b|idea\b)[a-z])", f"{stop} ", text, flags=re.I)
    # "...book kar sake" and "...login ho" also end a request.
    text = re.sub(r"(?<![\w\u0900-\u097F])(सकें|सके|sake|sakein|sakte hain|हो|ho)\s+(?!(?:और|aur|कि|ki|तो|to|ताकि|या|ya|ग[\u0900-\u097F]*|ga\w*|जा[\u0900-\u097F]*|ja\w*|रह[\u0900-\u097F]*|rah\w*|सक[\u0900-\u097F]*|sak\w*|है|हैं|hain?|था|थी|tha|thi|चुक[\u0900-\u097F]*|chuk\w*)(?![\w\u0900-\u097F]))(?=\S+\s+\S)", rf"\1{stop} ", text, flags=re.I)
    text = re.sub(r"(?<=[\w\u0900-\u097F])(?<!\band)(?<!\bmy)(?<!\baur)(?<!और)(?<!\bmera)(?<!मेरा)(?<!\bthe)(?<!\bour)(?<!\ba)\s+(?=(?:(?:my|our|mera|मेरा|the) )?budget (?:is\b|hai\b|है|₹|\d))", f"{stop} ", text, flags=re.I)
    return re.sub(r"(?<=\w)(?<!\band)(?<!\bif)(?<!\bthat)(?<!\bwhat)(?<!\bwhich)(?<!\ball)(?<!\bbecause)(?<!\bas)(?<!\bwhen)(?<!\bso)(?<!\bwhere)(?<!\bbut)(?<!\bor)\s+(?=(?:I|we) (?:want|need|don'?t|do not|also|have)\b)", ". ", text, flags=re.I)


def tidy(text: str, language: str = "hinglish") -> str:
    """What goes into the text box. `language` is hinglish (Roman letters), hindi or english."""
    text = re.sub(r"थ्री\s*डी(?![\u0900-\u097F])", "3D", re.sub(r"\s+", " ", _nfc(text)).strip())
    text = _amounts(_corrected(text))
    text = _WORD.sub(lambda m: (HINDI.get(m[0]) if language == "hindi" else None) or LOANS.get(m[0], m[0]), text)
    text = _stops(text, "।") if language == "hindi" else _stops(roman(text))
    if not text:
        return ""
    text = re.sub(r"([.।])(?:\s*[.।])+", r"\1", text)
    text = re.sub(r"(^|[.!?।]\s+)([a-z])", lambda m: m[1] + m[2].upper(), text)
    return text if text[-1] in ".!?।" else text + ("।" if language == "hindi" else ".")


# Which box each request fills in. Labels are those of `brief.GOALS` and `brief.FIXES`.
TICKS = {"online_store": "Sell products online", "online_payment": "Take payments", "booking": "Take bookings", "whatsapp_chat": "WhatsApp button", "whatsapp_automation": "Automatic WhatsApp updates",
         "cms_blog": "Blog or news", "user_login": "Customer login", "advanced_seo": "Rank higher on Google", "animations": "Moving 3D homepage"}
REPAIRS = {"Look modern": r"\bold\b|\bpura+n[aie]\b|outdated|modern|redesign", "Work better on phones": r"\bmobile\b|on (?:a |the |my )?phones?\b|phone (?:par|pe|mein)\b", "Load faster": r"\bslow|dheem|dhim|dheere|dhire|load faster|\bfast(?:er)?\b|takes? (?:too |so )?(?:long|much time)|time le(?:ti|ta)",
           "Get more enquiries": r"(?:no ?body|no one|koi)\b[^.]{0,25}\b(?:contact|call|enquir|inquir|nahi)|enquir|inquir", "Start selling online": "online_store", "Take bookings": "booking", "Add 3D or animation": "animations"}


def answers(text: str) -> dict:
    """The boxes these words already answer. Only what was said: nothing is guessed."""
    found, plain = extract_with_rules(text), requested_text(roman(text))
    also = extract_with_rules(tidy(text, "hinglish"))  # the same words in Roman letters, which the rules know best
    features = {f.feature for f in found.features} | {f.feature for f in also.features}
    if re.search(r"\b3-?d\b(?! ?print| ?model)", plain, re.I):
        features.add("animations")
    if re.search(r"\bgoogle\b[^.]{0,30}\brank|\brank\w*[^.]{0,30}\bgoogle", plain, re.I):
        features.add("advanced_seo")
    if "whatsapp_automation" in features:
        features.discard("whatsapp_chat")
    if re.search(r"\bbook(?:ing|ings)?\b", plain, re.I):
        features.add("booking")
    if (found.products or also.products) and "online_payment" in features:  # products paid for online are an online store
        features.add("online_store")
    kind, pages = kind_of(plain), found.pages or also.pages
    return {"kind": KINDS[kind].label if kind != "services" else None, "goals": [label for name, label in TICKS.items() if name in features],
            "fixes": [label for label, sign in REPAIRS.items() if (sign in features if "_" in sign or sign.isalpha() else re.search(sign, plain, re.I))],
            "products": found.products or also.products, "budget": found.budget_inr or also.budget_inr,
            "size": None if not pages or pages > 12 else "Small, up to 3 pages" if pages <= 3 else "Medium, up to 7" if pages <= 7 else "Large, up to 12"}
