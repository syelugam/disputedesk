"""Week 5 (v2): answer agents' policy questions with citations, and refuse when the library has no answer."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .classify import load_prompt
from .llm import LLM, get_llm
from .retrieve import Chunk, PolicyIndex

REFUSAL = "I can't find this in the policy library, so I can't answer it."
_INDEX: PolicyIndex | None = None


def index() -> PolicyIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = PolicyIndex()
    return _INDEX


@dataclass
class Answer:
    text: str
    sources: list[Chunk] = field(default_factory=list)   # the chunks actually cited
    retrieved: list[Chunk] = field(default_factory=list)
    refused: bool = False


def build_context(chunks: list[Chunk]) -> str:
    return "\n".join(f'<doc id="{i}" source="{c.source}">\n{c.text}\n</doc>' for i, c in enumerate(chunks, 1))


def answer(question: str, llm: LLM | None = None, k: int = 4, min_score_mode: str = "hybrid") -> Answer:
    raise NotImplementedError("w05: retrieve -> prompt with numbered context -> parse citations -> validate them")
