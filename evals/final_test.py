"""Score the frozen system on the independently written final test set.

Usage: python -m evals.final_test            rules, trained model and the combination
       python -m evals.final_test --claude   also scores Claude (needs ANTHROPIC_API_KEY, about 98 calls)
"""
from __future__ import annotations

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix

from copilot import classifier, extract
from copilot.classifier import LABELS, decide, load_model, rule_package
from copilot.dataset import load
from copilot.extract import extract_with_rules, model_text
from evals.metrics import extraction, handoff, interval, scores

OUT = Path(__file__).parent / "final_results.json"


def fingerprint() -> dict:
    """Hashes of everything that affects a prediction, so a later change is visible."""
    files = {"rules": extract.__file__, "decision": classifier.__file__, "model": classifier.MODEL_PATH, "test_set": Path(__file__).parent.parent / "data" / "final2_inquiries.psv"}
    return {name: hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n") if name != "model" else Path(path).read_bytes()).hexdigest()[:16] for name, path in files.items()}


def claude_arm(rows, saved, probabilities) -> dict:
    """Claude reads the inquiry, then the same decision code chooses the package."""
    from copilot.llm import Claude, LLMUnavailable, extract_with_llm
    claude, failures = Claude(), 0

    def one(row):
        try:
            return extract_with_llm(claude, row.text)
        except LLMUnavailable:
            return None
    with ThreadPoolExecutor(4) as pool:
        replies = list(pool.map(one, rows))
    predictions, dropped, exact = [], 0, {"pages": 0, "products": 0, "budget": 0}
    for row, reply, p in zip(rows, replies, probabilities):
        if reply is None:
            failures += 1
        req, lost = reply if reply else (extract_with_rules(row.text), [])
        dropped += len(lost)
        predictions.append(decide(req, p, saved["threshold"]).package)
        exact["pages"] += req.pages == row.pages
        exact["products"] += req.products == row.products
        exact["budget"] += req.budget_inr == row.budget
    gold = [r.package for r in rows]
    return {**scores(gold, predictions), "interval": interval(gold, predictions), **{f"{k}_exact": round(v / len(rows), 3) for k, v in exact.items()},
            "claims_dropped_without_quote": dropped, "failed_calls": failures, "calls": claude.usage.calls,
            "cost_usd": None if claude.usage.cost_usd is None else round(claude.usage.cost_usd, 3)}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    rows, saved = load("final2"), load_model()
    texts, gold = [r.text for r in rows], [r.package for r in rows]
    requests = [extract_with_rules(t) for t in texts]
    probabilities = saved["model"].predict_proba([model_text(t) for t in texts])
    results = {}
    for name, predictions in {
        "Always the same class": ["business"] * len(rows),
        "Keyword rules only": [rule_package(r) or "launch" for r in requests],
        f"Trained model only ({saved['name']})": [LABELS[i] for i in probabilities.argmax(1)],
    }.items():
        results[name] = {**scores(gold, predictions), "interval": interval(gold, predictions)}
    decisions = [decide(r, p, saved["threshold"]) for r, p in zip(requests, probabilities)]
    combined = [d.package for d in decisions]
    results["Rules + trained model (in the app)"] = {**scores(gold, combined), "interval": interval(gold, combined)}
    if "--claude" in sys.argv:
        results["Claude extraction + same decision code"] = claude_arm(rows, saved, probabilities)
    languages = {}
    for language in ("english", "hinglish", "hindi"):
        hits = [c == g for c, g, r in zip(combined, gold, rows) if r.language == language]
        languages[language] = {"n": len(hits), "accuracy": round(float(np.mean(hits)), 3)}
    payload = {"size": len(rows), "fingerprint": fingerprint(), "results": results, "handoff": handoff(gold, decisions), "languages": languages,
               "labels": LABELS, "confusion": confusion_matrix(gold, combined, labels=LABELS).tolist(), "extraction": extraction(rows),
               "errors": [{"text": r.text, "expected": g, "got": d.package, "flagged": d.needs_review, "decided_by": d.source, "confidence": round(d.confidence, 2)}
                          for r, g, d in zip(rows, gold, decisions) if d.package != g]}
    if "--claude" not in sys.argv and OUT.exists():
        earlier = json.loads(OUT.read_text(encoding="utf-8"))
        kept = earlier["results"].get("Claude extraction + same decision code")
        if kept and earlier["fingerprint"] == payload["fingerprint"]:
            payload["results"]["Claude extraction + same decision code"] = kept
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    for name, row in results.items():
        print(f"{name}: {row}")
    print(payload["handoff"], languages, payload["extraction"], sep="\n")
    for e in payload["errors"]:
        print("  miss", e)


if __name__ == "__main__":
    main()
