import numpy as np
import pytest

from dd.bm25 import BM25
from dd.embed import HashingEmbedder, cosine_matrix
from dd.evals.rag_eval import retrieval_metrics
from dd.retrieve import chunk_markdown, load_policy_chunks, rrf

pytestmark = pytest.mark.w04


def test_cosine():
    a = np.array([[1.0, 0.0], [1.0, 1.0]])
    m = cosine_matrix(a, a)
    assert m.shape == (2, 2) and abs(m[0, 0] - 1) < 1e-9 and abs(m[0, 1] - 1 / np.sqrt(2)) < 1e-9


def test_hashing_embedder_is_deterministic_and_normalised():
    e = HashingEmbedder(256)
    v1, v2 = e.embed(["duplicate charge"]), e.embed(["duplicate charge"])
    assert np.allclose(v1, v2) and abs(np.linalg.norm(v1) - 1) < 1e-5


def test_bm25_prefers_rare_matching_terms():
    docs = ["the card was charged twice", "the card was declined", "refund for the card"]
    s = BM25(docs).scores("charged twice")
    assert s[0] > s[1] and s[0] > s[2] and s[1] == 0


def test_bm25_length_normalisation():
    docs = ["duplicate", "duplicate " + "filler " * 50]
    s = BM25(docs).scores("duplicate")
    assert s[0] > s[1]


def test_rrf():
    fused = rrf([[1, 2, 3], [3, 1, 4]])
    assert [d for d, _ in fused][:2] == [1, 3]
    assert abs(dict(fused)[1] - (1 / 61 + 1 / 62)) < 1e-12


def test_chunks_keep_headings_and_respect_size():
    md = "# Title\n\n## A\n" + ("word " * 400) + "\n\n## B\nshort"
    ch = chunk_markdown("x.md", md, max_chars=500, overlap=100)
    assert all(len(c.text) <= 500 + len(c.heading) + 1 for c in ch)
    assert ch[0].heading == "Title > A" and ch[-1].heading == "Title > B"
    assert len([c for c in ch if c.heading == "Title > A"]) >= 3


def test_policy_library_loads():
    ch = load_policy_chunks()
    assert len(ch) >= 9 and all(c.source.endswith(".md") for c in ch)


def test_retrieval_metrics_on_policy_library():
    m = retrieval_metrics("hybrid", k=4)
    assert m["n"] == 22 and m["hit_at_k"] >= 0.8 and 0 < m["mrr"] <= 1
