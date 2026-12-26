"""Choose a model with 5-fold cross-validation on the individually written development inquiries, then freeze it.

Usage: python -m evals.select_model
The final test set is never read here. Rule fixed in advance: highest macro F1 wins, and within one point the lighter model wins.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import StratifiedKFold

from copilot import classifier
from copilot.classifier import LABELS, MODEL_PATH, BlendModel, EmbeddingModel, TfidfModel, TorchModel, decide, rule_package
from copilot.dataset import DATA, generate_training, load
from copilot.extract import extract_with_rules, model_text
from evals.metrics import extraction, handoff, scores

OUT = Path(__file__).parent / "selection.json"
CANDIDATES = [TfidfModel, EmbeddingModel, TorchModel, BlendModel]  # lightest first
HAND_WEIGHT = 3  # individually written rows count three times, because generated text is easier than real text


def fit(factory, texts, labels, hand_texts, hand_labels):
    return factory().fit(texts + hand_texts * HAND_WEIGHT, labels + hand_labels * HAND_WEIGHT)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    train, hand = generate_training(), load("dev") + load("dev2") + load("round1")
    if (DATA / "feedback_inquiries.psv").exists():  # exported from the Decisions page
        hand += load("feedback")
    x, y = [e.text for e in train], [e.package for e in train]
    hx, hy = np.array([model_text(e.text) for e in hand], dtype=object), np.array([e.package for e in hand], dtype=object)
    requests = [extract_with_rules(e.text) for e in hand]
    folds = list(StratifiedKFold(5, shuffle=True, random_state=0).split(hx, hy))

    table, held_out = {}, {}
    table["Keyword rules only"] = scores(hy, [rule_package(r) or "launch" for r in requests])
    for factory in CANDIDATES:
        started, probabilities = time.time(), np.zeros((len(hx), len(LABELS)))
        for fitted, held in folds:
            probabilities[held] = fit(factory, x, y, list(hx[fitted]), list(hy[fitted])).predict_proba(list(hx[held]))
        held_out[factory.name] = probabilities
        table[factory.name] = {**scores(hy, [LABELS[i] for i in probabilities.argmax(1)]), "seconds": round(time.time() - started, 1)}
        print(factory.name, table[factory.name])
    best = max(table[f.name]["macro_f1"] for f in CANDIDATES)
    chosen = next(f for f in CANDIDATES if table[f.name]["macro_f1"] >= best - 0.01)

    sweep = []
    for threshold in np.arange(0.30, 0.90, 0.05):
        made = [decide(r, p, float(threshold)) for r, p in zip(requests, held_out[chosen.name])]
        sweep.append({"threshold": round(float(threshold), 2), "accuracy": scores(hy, [d.package for d in made])["accuracy"], **handoff(hy, made)})
        print("  ", sweep[-1])
    reached = [row for row in sweep if row["automatic_accuracy"] and row["automatic_accuracy"] >= 0.99]
    pick = max(reached, key=lambda r: r["automatic_share"]) if reached else max(sweep, key=lambda r: r["automatic_accuracy"] or 0)
    made = [decide(r, p, pick["threshold"]) for r, p in zip(requests, held_out[chosen.name])]
    table["Rules + chosen model"] = scores(hy, [d.package for d in made])
    for e, d in zip(hand, made):
        if d.package != e.package:
            print(f"  miss want {e.package} got {d.package} by {d.source} conf {d.confidence:.2f} flagged {d.needs_review}: {e.text}")

    joblib.dump({"model": fit(chosen, x, y, list(hx), list(hy)), "threshold": pick["threshold"], "name": chosen.name}, MODEL_PATH, compress=3)
    OUT.write_text(json.dumps({
        "sizes": {"generated": len(train), "hand_written": len(hand)}, "cross_validation": table, "chosen": chosen.name, "threshold": pick["threshold"],
        "sweep": sweep, "extraction": extraction(hand), "model_sha256": hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()}, indent=2), encoding="utf-8")
    print("chosen", chosen.name, pick, table["Rules + chosen model"], extraction(hand), f"{MODEL_PATH.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
