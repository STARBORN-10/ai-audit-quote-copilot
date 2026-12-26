"""Find the case study closest to an inquiry. TF-IDF by default, embeddings when they score better."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

PATH = Path(__file__).parent / "data" / "case_studies.json"
# Trade words clients use, mapped to the vocabulary of the case studies (covers Hinglish and Hindi).
SYNONYMS = {
    r"kapd\w*|saree|kurti\w*|boutique|garment\w*|jewell?ery|shoes|ज्वेलरी|जूते|कपड\S*": "fashion clothing",
    r"salon|parlou?r|gym|yoga|kirana|dukaan|shop|दुकान|showroom": "local business retail",
    r"doctor|dental|physio\w*|clinic|hospital|patients?|क्लिनिक|अस्पताल": "healthcare clinic",
    r"tuition|coaching|school|university|teacher|students?|स्कूल|कोचिंग": "education students",
    r"restaurant|cafe|bakery|mithai|cakes?|spices|tea|grocery|food|मिठाई|achaar|pickles?": "food restaurant",
    r"factory|inventory|dispatch|warehouse|erp|purani|outdated|redesign": "erp enterprise redesign",
    r"wedding|event\w*|ticket\w*|hotel": "events booking",
}


@lru_cache(maxsize=1)
def case_studies() -> list[dict]:
    return json.loads(PATH.read_text(encoding="utf-8"))


def expand(text: str) -> str:
    extra = [words for pattern, words in SYNONYMS.items() if re.search(rf"(?<!\w)(?:{pattern})", text, re.I)]
    return " ".join([text, *extra])


def _document(case: dict) -> str:
    return f"{case['industry']} {case['industry']} {case['title']} {case['challenge']} {case['solution']}"


@lru_cache(maxsize=1)
def _index():
    from sklearn.feature_extraction.text import TfidfVectorizer
    vectorizer = TfidfVectorizer(stop_words="english", sublinear_tf=True)
    return vectorizer, vectorizer.fit_transform([_document(c) for c in case_studies()])


def rank(text: str) -> list[tuple[dict, float]]:
    vectorizer, matrix = _index()
    scores = (matrix @ vectorizer.transform([expand(text)]).T).toarray().ravel()
    return [(case_studies()[i], float(scores[i])) for i in np.argsort(-scores)]


def best_match(text: str, minimum: float = 0.12) -> dict | None:
    """The closest case study, or None. No match is better than an unrelated one."""
    case, score = rank(text)[0]
    return {**case, "score": score, "url": f"https://cynbit.in/case-studies/{case['slug']}"} if score >= minimum else None
