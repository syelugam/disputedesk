"""Week 4: BM25 from scratch (Okapi BM25 with the usual k1 and b). Interviewers ask for this."""
from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("a an the and or of to in on for is are was were be by with at as it this that from not no do does "
           "did we you i my our your they their".split())


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()) if w not in STOP]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.5, b: float = 0.75):
        raise NotImplementedError("w04: BM25 index (term frequencies, document frequencies, average length)")

    def scores(self, query: str) -> list[float]:
        raise NotImplementedError("w04: BM25 scoring")
