"""Compare two ways of finding a relevant case study on 23 labelled inquiries.

Usage: python -m evals.retrieval_test
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from copilot.retrieval import _document, best_match, case_studies, rank

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    from copilot.embeddings import embed
    cases = [line.split("|", 1) for line in (ROOT / "data" / "retrieval_cases.psv").read_text(encoding="utf-8").splitlines() if line]
    documents = embed([_document(c) for c in case_studies()])
    answerable = [(set(gold.split(",")), text) for gold, text in cases if gold != "none"]
    unrelated = [text for gold, text in cases if gold == "none"]
    vectors = embed([t for _, t in answerable])
    slugs = [c["slug"] for c in case_studies()]
    meaning = [slugs[i] in gold for (gold, _), i in zip(answerable, (vectors @ documents.T).argmax(1))]
    words = [rank(text)[0][0]["slug"] in gold for gold, text in answerable]
    shown = [(m := best_match(text)) is not None and m["slug"] in gold for gold, text in answerable]
    silent = [best_match(text) is None for text in unrelated]
    result = {"answerable": len(answerable), "tfidf_top1": round(float(np.mean(words)), 3), "embedding_top1": round(float(np.mean(meaning)), 3),
              "in_app_correct": round(float(np.mean(shown)), 3), "unrelated": len(unrelated), "unrelated_left_blank": sum(silent)}
    (Path(__file__).parent / "retrieval_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result)
    for (gold, text), ok in zip(answerable, shown):
        if not ok:
            top, score = rank(text)[0]
            print("  miss", text, "->", top["slug"], round(score, 2))
    print("  wrongly matched:", [t for t, s in zip(unrelated, silent) if not s])


if __name__ == "__main__":
    main()
