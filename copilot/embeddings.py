"""Multilingual sentence embeddings through ONNX, so the app does not need PyTorch at run time."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL)


_seen: dict[str, np.ndarray] = {}


def embed(texts: list[str]) -> np.ndarray:
    """Unit-length vectors, remembered so that cross-validation embeds each text once."""
    new = [t for t in dict.fromkeys(texts) if t not in _seen]
    if new:
        _seen.update(zip(new, (np.asarray(v, dtype=np.float32) for v in _model().embed(new))))
    vectors = np.stack([_seen[t] for t in texts])
    return vectors / np.clip(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9, None)
