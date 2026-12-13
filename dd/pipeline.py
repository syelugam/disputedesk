"""The DisputeDesk pipeline: guard -> triage -> agent. Each stage is a separate, testable function."""
from __future__ import annotations

from dataclasses import asdict

from .agent import run_agent
from .classify import triage
from .config import settings
from .guard import injection_signals, redact, spotlight
from .llm import LLM


def _guarded(fn, *args, fallback):
    """Guardrails are built in Week 9. Until then the pipeline runs without them (and says so)."""
    try:
        return fn(*args)
    except NotImplementedError:
        return fallback


def process(dispute: dict, llm_small: LLM | None = None, llm_large: LLM | None = None, use_agent: bool = True) -> dict:
    s = settings()
    clean, pii = _guarded(redact, dispute["text"], fallback=(dispute["text"], ["guardrails not built yet (week 9)"]))
    signals = _guarded(injection_signals, clean, fallback=[])
    t, _ = triage(clean, llm_small)
    needs_human = t.needs_human or t.confidence < s.confidence_threshold or bool(signals) \
        or (t.amount or 0) > s.human_review_amount
    brief = {"dispute_id": dispute["dispute_id"], "card_id": dispute["card_id"], "product": dispute["product"],
             "received": dispute["received"], **t.model_dump(mode="json"), "needs_human": needs_human,
             "injection_signals": len(signals)}
    out = {"brief": brief, "pii_removed": pii, "injection_signals": signals}
    if use_agent:
        res = run_agent(brief, _guarded(spotlight, clean, fallback=f"<dispute>\n{clean}\n</dispute>"), llm_large)
        out["agent"] = asdict(res)
    return out
