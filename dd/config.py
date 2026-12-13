"""Settings, read once from the environment (.env is loaded if python-dotenv is installed)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RUNS = ROOT / "runs"

try:  # optional
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass


def _f(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # fake | anthropic | openai   (openai also covers Ollama, LM Studio, vLLM and OpenRouter via DD_BASE_URL)
    provider: str = field(default_factory=lambda: os.getenv("DD_PROVIDER", "fake"))
    small_model: str = field(default_factory=lambda: os.getenv("DD_SMALL_MODEL", ""))
    large_model: str = field(default_factory=lambda: os.getenv("DD_LARGE_MODEL", ""))
    base_url: str | None = field(default_factory=lambda: os.getenv("DD_BASE_URL") or None)
    timeout_s: float = field(default_factory=lambda: _f("DD_TIMEOUT_S", 60))
    max_retries: int = field(default_factory=lambda: int(_f("DD_MAX_RETRIES", 4)))
    # USD per million tokens. Leave 0 until you copy today's numbers from your provider's pricing page.
    price_in_per_mtok: float = field(default_factory=lambda: _f("DD_PRICE_IN_PER_MTOK", 0))
    price_out_per_mtok: float = field(default_factory=lambda: _f("DD_PRICE_OUT_PER_MTOK", 0))
    confidence_threshold: float = field(default_factory=lambda: _f("DD_CONFIDENCE_THRESHOLD", 0.7))
    human_review_amount: float = field(default_factory=lambda: _f("DD_HUMAN_REVIEW_AMOUNT", 500))


def settings() -> Settings:
    return Settings()
