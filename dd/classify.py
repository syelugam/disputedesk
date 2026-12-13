"""Week 1 (v0): one prompt, one word. Week 3 (v1): a validated, structured triage via a forced tool call."""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import ValidationError

from .llm import LLM, LLMResponse, get_llm
from .schemas import Category, Triage

PROMPTS = Path(__file__).parent / "prompts"


def load_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text()


# ------------------------------------------------------------------------------------------ v0 (week 1)
def classify_v0(text: str, llm: LLM | None = None) -> tuple[str, LLMResponse]:
    """Return (category, raw response). Unknown answers map to 'unknown' instead of crashing."""
    raise NotImplementedError("w01: v0 classifier - one prompt, normalise the one-word answer")


# ------------------------------------------------------------------------------------------ v1 (week 3)
def triage_prompt_name() -> str:
    """Which prompt file triage uses. Switch versions without code changes: DD_TRIAGE_PROMPT=triage_v2"""
    return os.getenv("DD_TRIAGE_PROMPT", "triage_v1")


TRIAGE_TOOL = {
    "name": "record_triage",
    "description": "Record the triage of one card dispute message.",
    "input_schema": Triage.model_json_schema(),
}


def triage(text: str, llm: LLM | None = None, max_repairs: int = 1) -> tuple[Triage, list[LLMResponse]]:
    """Force a tool call shaped by the Triage schema, validate it, and give the model one chance to repair."""
    raise NotImplementedError("w03: structured triage with validation and a repair loop")
