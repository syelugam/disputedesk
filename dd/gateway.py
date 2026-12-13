"""Week 10: an LLM gateway in front of every model call - routing, fallbacks, a circuit breaker,
exact and semantic caching, rate limiting and cost attribution."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .embed import Embedder, HashingEmbedder
from .llm import LLM, LLMError, LLMResponse


class TokenBucket:
    """Allow `rate` requests per second with bursts up to `capacity`."""

    def __init__(self, rate: float, capacity: int, clock: Callable[[], float] = time.monotonic):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens, self.t = float(capacity), clock()
        self.lock = threading.Lock()

    def allow(self, cost: float = 1.0) -> bool:
        raise NotImplementedError("w10: token-bucket rate limiter")


@dataclass
class Breaker:
    """Closed -> open after `threshold` consecutive failures; half-open after `cooldown_s`."""

    threshold: int = 3
    cooldown_s: float = 30.0
    clock: Callable[[], float] = time.monotonic
    failures: int = 0
    opened_at: float | None = None

    def available(self) -> bool:
        raise NotImplementedError("w10: circuit breaker - open after `threshold` consecutive failures, half-open after cooldown")

    def record(self, ok: bool) -> None:
        raise NotImplementedError("w10: record a call result")


@dataclass
class Route:
    name: str
    llm: LLM
    breaker: Breaker = field(default_factory=Breaker)


class Gateway:
    def __init__(self, routes: dict[str, list[Route]], limiter: TokenBucket | None = None,
                 cache_ttl_s: float = 3600, semantic: bool = False, semantic_threshold: float = 0.95,
                 embedder: Embedder | None = None):
        self.routes, self.limiter = routes, limiter
        self.cache: dict[str, tuple[float, LLMResponse]] = {}
        self.ttl = cache_ttl_s
        self.semantic, self.sem_th = semantic, semantic_threshold
        self.embedder = embedder or HashingEmbedder()
        self.sem_keys: list[np.ndarray] = []
        self.sem_vals: list[LLMResponse] = []
        self.ledger: list[dict] = []   # cost attribution: one row per call

    @staticmethod
    def key(tier: str, messages, system, tools) -> str:
        return hashlib.sha256(json.dumps([tier, messages, system, tools], sort_keys=True).encode()).hexdigest()

    def chat(self, tier: str, messages: list[dict], *, feature: str = "unknown", system: str | None = None,
             tools: list[dict] | None = None, **kw) -> LLMResponse:
        raise NotImplementedError("w10: cache -> rate limit -> route with fallback and breakers -> attribute cost")

    def cost_by_feature(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for row in self.ledger:
            f = out.setdefault(row["feature"], {"calls": 0, "cached": 0, "in": 0, "out": 0})
            f["calls"] += 1; f["cached"] += row["cached"]; f["in"] += row["in"]; f["out"] += row["out"]
        return out
