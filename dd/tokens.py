"""Week 2: measure what you pay for and what users wait for.   python -m dd.tokens"""
from __future__ import annotations

import json
import time

from .classify import load_prompt
from .config import DATA, settings
from .llm import get_llm


def rough_tokens(text: str) -> int:
    """~4 characters per token is a common rule of thumb for English with modern BPE tokenizers.
    Use your provider's token-counting endpoint or tokenizer when the number matters."""
    return max(1, round(len(text) / 4))


def measure_ttft(text: str) -> dict:
    """Time to first token (prefill + queueing) vs total time (adds decode) using streaming."""
    raise NotImplementedError("w02: measure time-to-first-token and decode speed with streaming")


if __name__ == "__main__":
    d = json.loads(open(DATA / "golden_disputes.jsonl").readline())
    system = load_prompt("triage_v1")
    print("provider:", settings().provider)
    print("approx tokens - system prompt:", rough_tokens(system), " message:", rough_tokens(d["text"]))
    print(json.dumps(measure_ttft(d["text"]), indent=1))
