"""Weeks 4-5: chunk the policy library, index it two ways, fuse the rankings, optionally re-rank."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .bm25 import BM25
from .config import DATA
from .embed import Embedder, cosine_matrix, get_embedder


@dataclass
class Chunk:
    id: str          # "<file>#<n>"
    source: str      # policy file name
    heading: str     # nearest heading, kept with the chunk so it makes sense on its own
    text: str


def chunk_markdown(name: str, md: str, max_chars: int = 900, overlap: int = 150) -> list[Chunk]:
    """Split on headings first (structure-aware), then by size with overlap for long sections."""
    raise NotImplementedError("w04: structure-aware chunking with overlap")


def load_policy_chunks(folder: Path | None = None) -> list[Chunk]:
    folder = folder or DATA / "policies"
    out: list[Chunk] = []
    for p in sorted(folder.glob("*.md")):
        if p.name == "README.md":
            continue
        out += chunk_markdown(p.name, p.read_text())
    return out


def rrf(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion: score(d) = sum over rankings of 1 / (k + rank)."""
    raise NotImplementedError("w04: reciprocal rank fusion")


class PolicyIndex:
    def __init__(self, chunks: list[Chunk] | None = None, embedder: Embedder | None = None):
        self.chunks = chunks if chunks is not None else load_policy_chunks()
        self.embedder = embedder or get_embedder()
        texts = [c.text for c in self.chunks]
        self.vectors = self.embedder.embed(texts)
        self.bm25 = BM25(texts)

    def dense(self, query: str, k: int = 10) -> list[int]:
        sims = cosine_matrix(self.embedder.embed([query]), self.vectors)[0]
        return list(np.argsort(-sims)[:k])

    def lexical(self, query: str, k: int = 10) -> list[int]:
        s = np.array(self.bm25.scores(query))
        return [int(i) for i in np.argsort(-s)[:k] if s[i] > 0]

    def search(self, query: str, k: int = 4, mode: str = "hybrid", reranker=None) -> list[Chunk]:
        if mode == "dense":
            ids = self.dense(query, k * 3)
        elif mode == "lexical":
            ids = self.lexical(query, k * 3)
        else:
            ids = [i for i, _ in rrf([self.dense(query, 20), self.lexical(query, 20)])]
        hits = [self.chunks[i] for i in ids[: k * 3]]
        if reranker:
            hits = reranker(query, hits)
        return hits[:k]
