"""One small client for every model provider DisputeDesk supports.

Internal message format (provider-neutral):
    {"role": "user", "content": "..."}
    {"role": "assistant", "content": "...", "tool_calls": [{"id": "...", "name": "...", "arguments": {...}}]}
    {"role": "tool", "tool_call_id": "...", "name": "...", "content": "..."}
Tools are {"name", "description", "input_schema"} (JSON Schema), the shape both big APIs accept.
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Protocol

from .config import Settings, settings


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0

    def cost_usd(self, s: Settings) -> float:
        return (self.input_tokens * s.price_in_per_mtok + self.output_tokens * s.price_out_per_mtok) / 1e6


@dataclass
class LLMResponse:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    usage: Usage = field(default_factory=Usage)
    model: str = ""
    stop_reason: str = ""
    latency_s: float = 0.0


class LLMError(Exception):
    """Raised for failures after retries; `retryable` says whether a retry could have helped."""

    def __init__(self, msg: str, retryable: bool = False):
        super().__init__(msg)
        self.retryable = retryable


class LLM(Protocol):
    model: str

    def chat(self, messages: list[dict], *, system: str | None = None, tools: list[dict] | None = None,
             tool_choice: str | None = None, max_tokens: int = 1024, temperature: float = 0.0) -> LLMResponse: ...

    def stream(self, messages: list[dict], *, system: str | None = None, max_tokens: int = 1024,
               temperature: float = 0.0) -> Iterator[str]: ...


# ----------------------------------------------------------------------------------------------- retries
RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}


def with_retries(fn: Callable[[], LLMResponse], *, max_retries: int, base: float = 0.5, cap: float = 20.0,
                 sleep: Callable[[float], None] = time.sleep) -> LLMResponse:
    """Call fn, retrying retryable LLMErrors with exponential backoff and full jitter."""
    raise NotImplementedError("w01: retry with exponential backoff + full jitter")


def _status_of(exc: Exception) -> int | None:
    return getattr(exc, "status_code", None) or getattr(getattr(exc, "response", None), "status_code", None)


def _wrap(exc: Exception) -> LLMError:
    status = _status_of(exc)
    name = type(exc).__name__.lower()
    retryable = (status in RETRYABLE_STATUS) or "timeout" in name or "connection" in name
    return LLMError(f"{type(exc).__name__}: {exc}", retryable=retryable)


# ----------------------------------------------------------------------------------------------- Anthropic
class AnthropicLLM:
    def __init__(self, model: str, s: Settings):
        import anthropic  # pip install anthropic

        self.model, self.s = model, s
        self.client = anthropic.Anthropic(timeout=s.timeout_s, max_retries=0)  # we retry ourselves

    @staticmethod
    def _messages(messages: list[dict]) -> list[dict]:
        out: list[dict] = []
        for m in messages:
            if m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
            elif m["role"] == "assistant" and m.get("tool_calls"):
                blocks = [{"type": "text", "text": m["content"]}] if m.get("content") else []
                blocks += [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["arguments"]}
                           for c in m["tool_calls"]]
                out.append({"role": "assistant", "content": blocks})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        return out

    def chat(self, messages, *, system=None, tools=None, tool_choice=None, max_tokens=1024, temperature=0.0):
        kw: dict[str, Any] = dict(model=self.model, max_tokens=max_tokens, temperature=temperature,
                                  messages=self._messages(messages))
        if system:
            kw["system"] = system
        if tools:
            kw["tools"] = tools
            if tool_choice:
                kw["tool_choice"] = {"type": "tool", "name": tool_choice}

        def call() -> LLMResponse:
            t0 = time.perf_counter()
            try:
                r = self.client.messages.create(**kw)
            except Exception as e:  # noqa: BLE001 - normalise SDK errors
                raise _wrap(e) from e
            text = "".join(b.text for b in r.content if b.type == "text")
            calls = [ToolCall(b.id, b.name, dict(b.input)) for b in r.content if b.type == "tool_use"]
            u = r.usage
            usage = Usage(u.input_tokens, u.output_tokens, getattr(u, "cache_read_input_tokens", 0) or 0)
            return LLMResponse(text, calls, usage, r.model, r.stop_reason or "", time.perf_counter() - t0)

        return with_retries(call, max_retries=self.s.max_retries)

    def stream(self, messages, *, system=None, max_tokens=1024, temperature=0.0):
        kw: dict[str, Any] = dict(model=self.model, max_tokens=max_tokens, temperature=temperature,
                                  messages=self._messages(messages))
        if system:
            kw["system"] = system
        with self.client.messages.stream(**kw) as st:
            yield from st.text_stream


# ----------------------------------------------------------------------------------------------- OpenAI-compatible
class OpenAICompatLLM:
    """OpenAI's Chat Completions API shape. Also works with Ollama (DD_BASE_URL=http://localhost:11434/v1),
    LM Studio, vLLM's OpenAI-compatible server and OpenRouter."""

    def __init__(self, model: str, s: Settings):
        import openai  # pip install openai

        self.model, self.s = model, s
        key = None if not s.base_url else (__import__("os").getenv("OPENAI_API_KEY") or "not-needed")
        self.client = openai.OpenAI(base_url=s.base_url, api_key=key, timeout=s.timeout_s, max_retries=0)

    def _limits(self, max_tokens: int, temperature: float) -> dict[str, Any]:
        """OpenAI's own API uses max_completion_tokens, and its reasoning models reject a custom temperature.
        Compatible servers (Ollama, vLLM, LM Studio) still expect max_tokens and accept temperature."""
        if self.s.base_url is None:
            kw: dict[str, Any] = {"max_completion_tokens": max_tokens}
            if __import__("os").getenv("DD_OPENAI_SEND_TEMPERATURE") == "1":
                kw["temperature"] = temperature
            return kw
        return {"max_tokens": max_tokens, "temperature": temperature}

    @staticmethod
    def _messages(messages: list[dict], system: str | None) -> list[dict]:
        out: list[dict] = [{"role": "system", "content": system}] if system else []
        for m in messages:
            if m["role"] == "assistant" and m.get("tool_calls"):
                out.append({"role": "assistant", "content": m.get("content") or None, "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                    for c in m["tool_calls"]]})
            elif m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        return out

    def chat(self, messages, *, system=None, tools=None, tool_choice=None, max_tokens=1024, temperature=0.0):
        kw: dict[str, Any] = dict(model=self.model, messages=self._messages(messages, system), **self._limits(
            max_tokens, temperature))
        if tools:
            kw["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                             "parameters": t["input_schema"]}} for t in tools]
            if tool_choice:
                kw["tool_choice"] = {"type": "function", "function": {"name": tool_choice}}

        def call() -> LLMResponse:
            t0 = time.perf_counter()
            try:
                r = self.client.chat.completions.create(**kw)
            except Exception as e:  # noqa: BLE001
                raise _wrap(e) from e
            ch = r.choices[0]
            calls = []
            for c in ch.message.tool_calls or []:
                try:
                    args = json.loads(c.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {"_raw": c.function.arguments}
                calls.append(ToolCall(c.id, c.function.name, args))
            u = r.usage
            cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", 0) or 0
            usage = Usage(u.prompt_tokens, u.completion_tokens, cached) if u else Usage()
            return LLMResponse(ch.message.content or "", calls, usage, r.model, ch.finish_reason or "",
                               time.perf_counter() - t0)

        return with_retries(call, max_retries=self.s.max_retries)

    def stream(self, messages, *, system=None, max_tokens=1024, temperature=0.0):
        r = self.client.chat.completions.create(model=self.model, messages=self._messages(messages, system),
                                                stream=True, **self._limits(max_tokens, temperature))
        for chunk in r:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


# ----------------------------------------------------------------------------------------------- factory
def get_llm(tier: str = "small", s: Settings | None = None) -> LLM:
    """tier: 'small' (fast, cheap: classification, extraction) or 'large' (reasoning, letters, agents)."""
    s = s or settings()
    if s.provider == "fake":
        from .fake import FakeLLM

        return FakeLLM()
    model = s.small_model if tier == "small" else (s.large_model or s.small_model)
    if not model:
        raise ValueError("Set DD_SMALL_MODEL (and optionally DD_LARGE_MODEL) in .env for provider " + s.provider)
    if s.provider == "anthropic":
        return AnthropicLLM(model, s)
    if s.provider == "openai":
        return OpenAICompatLLM(model, s)
    raise ValueError(f"Unknown DD_PROVIDER={s.provider!r} (use fake, anthropic or openai)")
