"""Package classifiers.

Three trainable candidates share one interface: `fit(texts, labels)` and `predict_proba(texts)`.
`decide` combines the chosen model with facts found in the inquiry and hands unclear cases to a person.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .extract import model_text
from .pricing import UNPRICED
from .schemas import PACKAGES, Requirements

MODEL_PATH = Path(__file__).resolve().parent / "data" / "package_model.joblib"
LABELS = list(PACKAGES)


class TfidfModel:
    """Character and word n-grams. Handles typos and Hinglish spelling without a pretrained model."""
    name = "TF-IDF + logistic regression"

    def __init__(self, c: float = 4.0):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline, make_union
        self.pipe = make_pipeline(
            make_union(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2),
                       TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w+\b")),
            LogisticRegression(C=c, max_iter=3000, class_weight="balanced"))

    def fit(self, texts, labels):
        self.pipe.fit(texts, labels)
        return self

    def predict_proba(self, texts):
        order = [list(self.pipe.classes_).index(label) for label in LABELS]
        return self.pipe.predict_proba(texts)[:, order]


class EmbeddingModel:
    """Multilingual sentence embeddings with logistic regression."""
    name = "Embeddings + logistic regression"

    def __init__(self, c: float = 4.0):
        from sklearn.linear_model import LogisticRegression
        self.head = LogisticRegression(C=c, max_iter=3000, class_weight="balanced")

    def fit(self, texts, labels):
        from .embeddings import embed
        self.head.fit(embed(texts), labels)
        return self

    def predict_proba(self, texts):
        from .embeddings import embed
        order = [list(self.head.classes_).index(label) for label in LABELS]
        return self.head.predict_proba(embed(texts))[:, order]


class TorchModel:
    """Small PyTorch network on the same embeddings. Training only, averaged over several seeds."""
    name = "Embeddings + PyTorch network"

    def __init__(self, hidden: int = 128, epochs: int = 25, seeds: int = 2):
        self.hidden, self.epochs, self.seeds, self.nets = hidden, epochs, seeds, []

    def fit(self, texts, labels):
        import torch
        from torch import nn

        from .embeddings import embed
        x = torch.tensor(embed(texts))
        y = torch.tensor([LABELS.index(label) for label in labels])
        self.nets = []
        for seed in range(self.seeds):
            torch.manual_seed(seed)
            net = nn.Sequential(nn.Dropout(0.1), nn.Linear(x.shape[1], self.hidden), nn.GELU(), nn.Dropout(0.3),
                                nn.Linear(self.hidden, len(LABELS)))
            optimiser = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=1e-2)
            loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)
            for _ in range(self.epochs):
                for batch in torch.randperm(len(x)).split(64):
                    optimiser.zero_grad()
                    loss_fn(net(x[batch]), y[batch]).backward()
                    optimiser.step()
            self.nets.append(net.eval())
        return self

    def predict_proba(self, texts):
        import torch

        from .embeddings import embed
        x = torch.tensor(embed(texts))
        with torch.no_grad():
            return torch.stack([net(x).softmax(-1) for net in self.nets]).mean(0).numpy()


class BlendModel:
    """Average of the TF-IDF and embedding models."""
    name = "TF-IDF and embeddings blended"

    def __init__(self):
        self.parts = [TfidfModel(), EmbeddingModel()]

    def fit(self, texts, labels):
        for part in self.parts:
            part.fit(texts, labels)
        return self

    def predict_proba(self, texts):
        return np.mean([part.predict_proba(texts) for part in self.parts], axis=0)


def rule_package(req: Requirements) -> str | None:
    """Package implied by explicit facts, or None when the text gives no clear signal."""
    if req.not_a_project:
        return "needs_human"
    if req.wants(*UNPRICED) and not req.wants("online_store", "redesign", "user_login"):
        return "needs_human"
    if req.wants("online_store"):
        return "ecommerce"
    if req.wants("user_login", "custom_workflow", "admin_dashboard", "advanced_api"):
        return "custom_app"
    if req.wants("redesign"):
        return "redesign"
    if req.wants("animations", "advanced_seo", "third_party_integration") or (req.pages or 0) > 7:
        return "pro"
    if req.wants("booking", "cms_blog", "analytics") or (req.pages or 0) > 3:
        return "business"
    if req.pages:
        return "launch"
    return None


@dataclass
class Decision:
    package: str
    confidence: float
    source: str
    model_choice: str
    rule_choice: str | None
    needs_review: bool
    why: str


def decide(req: Requirements, probabilities: np.ndarray, threshold: float) -> Decision:
    """Combine explicit facts with the model. Below `threshold` the model alone is not trusted."""
    top = int(np.argmax(probabilities))
    model_choice, confidence = LABELS[top], float(probabilities[top])
    rule = rule_package(req)
    if rule is None:
        unsure = confidence < threshold
        why = ("The wording gives no page count or feature to go on, so the trained model decided."
               if not unsure else "The model is not confident and no explicit detail settles it.")
        return Decision(model_choice, confidence, "model", model_choice, None, unsure, why)
    if rule == model_choice:
        return Decision(rule, confidence, "both", model_choice, rule, False, "Explicit details and the trained model agree.")
    if model_choice == "needs_human" and confidence >= 0.6:
        return Decision("needs_human", confidence, "model", model_choice, rule, True,
                        "The model reads this as something outside the published packages.")
    return Decision(rule, float(probabilities[LABELS.index(rule)]), "rules", model_choice, rule, True,
                    "Explicit details point to one package and the trained model to another, so a person should check.")


@lru_cache(maxsize=1)
def load_model():
    import joblib
    return joblib.load(MODEL_PATH)


def classify(text: str, req: Requirements) -> Decision:
    saved = load_model()
    return decide(req, saved["model"].predict_proba([model_text(text)])[0], saved["threshold"])
