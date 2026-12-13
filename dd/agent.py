"""Week 7 (v3): a bounded tool-calling loop with a human approval queue."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from .classify import load_prompt
from .llm import LLM, Usage, get_llm
from .tools import TOOL_FUNCS, WRITE_TOOLS, tool_list


@dataclass
class AgentResult:
    final: str
    trajectory: list[dict] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    stopped: str = "done"          # done | max_steps | max_tool_calls | loop_detected | budget


def run_agent(brief: dict, dispute_text: str, llm: LLM | None = None, allowed: list[str] | None = None,
              max_steps: int = 8, max_tool_calls: int = 10, token_budget: int = 60_000) -> AgentResult:
    """brief: the validated triage plus case facts (dispute_id, card_id, product, received...)."""
    raise NotImplementedError("w07: the agent loop - allowlist, argument errors returned to the model, loop and budget guards")
