"""Week 4: embeddings. HashingEmbedder works offline with no downloads; swap in a real model for quality.

Real options (install what you choose):
- OpenAI-compatible embeddings endpoint: set DD_EMBED_PROVIDER=openai and DD_EMBED_MODEL to a current
  embedding model from your provider's docs.
- sentence-transformers locally: DD_EMBED_PROVIDER=st, DD_EMBED_MODEL=all-MiniLM-L6-v2 (downloads once).
"""
from __future__ import annotations

import hashlib
import os
import re
from typing import Protocol

import numpy as np

TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> np.ndarray: ...


def normalize(m: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(m, axis=1, keepdims=True)
    return m / np.where(n == 0, 1, n)


def cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cosine similarity between every row of a and every row of b."""
    raise NotImplementedError("w04: cosine similarity with NumPy (normalise, then one matrix multiply)")


class HashingEmbedder:
    """Signed feature hashing of words and word pairs. Not semantic, but fast, deterministic and offline:
    good enough to build and test the whole pipeline before paying for a real embedding model."""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def _feats(self, text: str) -> list[str]:
        w = TOKEN.findall(text.lower())
        return w + [a + "_" + b for a, b in zip(w, w[1:])]

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for f in self._feats(t):
                h = int(hashlib.md5(f.encode()).hexdigest(), 16)
                out[i, h % self.dim] += 1.0 if (h >> 64) & 1 else -1.0
        return normalize(out)


class OpenAIEmbedder:
    def __init__(self, model: str):
        import openai

        self.client, self.model = openai.OpenAI(base_url=os.getenv("DD_BASE_URL") or None), model
        self.dim = 0

    def embed(self, texts: list[str]) -> np.ndarray:
        r = self.client.embeddings.create(model=self.model, input=texts)
        m = np.array([d.embedding for d in r.data], dtype=np.float32)
        self.dim = m.shape[1]
        return normalize(m)


class STEmbedder:
    def __init__(self, model: str):
        from sentence_transformers import SentenceTransformer

        self.m = SentenceTransformer(model)
        self.dim = self.m.get_sentence_embedding_dimension()

    def embed(self, texts: list[str]) -> np.ndarray:
        return normalize(np.asarray(self.m.encode(texts), dtype=np.float32))


def get_embedder() -> Embedder:
    p, model = os.getenv("DD_EMBED_PROVIDER", "hashing"), os.getenv("DD_EMBED_MODEL", "")
    if p == "openai":
        return OpenAIEmbedder(model)
    if p == "st":
        return STEmbedder(model or "all-MiniLM-L6-v2")
    return HashingEmbedder()
