"""LLM-as-judge for faithfulness (week 6). Calibrate it against your own labels before trusting it."""
from __future__ import annotations

import json
import re

from ..classify import load_prompt
from ..llm import LLM, get_llm
from ..rag import build_context


def judge_faithfulness(question: str, answer_text: str, chunks, llm: LLM | None = None) -> dict:
    raise NotImplementedError("w06: a binary, rubric-based judge that returns parseable JSON")
