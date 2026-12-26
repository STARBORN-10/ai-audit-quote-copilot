"""Shared scoring helpers."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import accuracy_score, f1_score

from copilot.classifier import LABELS
from copilot.extract import extract_with_rules


def scores(gold, predicted) -> dict:
    return {"accuracy": round(accuracy_score(gold, predicted), 3), "macro_f1": round(f1_score(gold, predicted, average="macro", labels=LABELS, zero_division=0), 3)}


def interval(gold, predicted, rounds: int = 4000) -> list[float]:
    """95% bootstrap interval for accuracy."""
    hits, rng = np.array(gold) == np.array(predicted), np.random.default_rng(0)
    return [round(float(v), 3) for v in np.percentile(hits[rng.integers(0, len(hits), (rounds, len(hits)))].mean(1), [2.5, 97.5])]


def handoff(gold, decisions) -> dict:
    """How much is decided automatically, how accurate that is, and how many mistakes a person would see."""
    auto = [d.package == g for d, g in zip(decisions, gold) if not d.needs_review]
    wrong = [d for d, g in zip(decisions, gold) if d.package != g]
    return {"automatic_share": round(len(auto) / len(gold), 3), "automatic_accuracy": round(float(np.mean(auto)), 3) if auto else None,
            "mistakes": len(wrong), "mistakes_flagged": sum(d.needs_review for d in wrong)}


def extraction(rows) -> dict:
    tp = fp = fn = 0
    exact = {"pages": 0, "products": 0, "budget": 0}
    for row in rows:
        req = extract_with_rules(row.text)
        found = {f.feature for f in req.features}
        tp, fp, fn = tp + len(found & row.features), fp + len(found - row.features), fn + len(row.features - found)
        exact["pages"] += req.pages == row.pages
        exact["products"] += req.products == row.products
        exact["budget"] += req.budget_inr == row.budget
    return {"feature_precision": round(tp / (tp + fp), 3), "feature_recall": round(tp / (tp + fn), 3), **{f"{k}_exact": round(v / len(rows), 3) for k, v in exact.items()}}
