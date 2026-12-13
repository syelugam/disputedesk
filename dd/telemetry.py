"""Week 10: tracing. Uses OpenTelemetry if installed (pip install opentelemetry-sdk), otherwise JSON logs.
Attribute names follow the OpenTelemetry GenAI semantic conventions (gen_ai.*)."""
from __future__ import annotations

import contextlib
import contextvars
import json
import logging
import time
import uuid

log = logging.getLogger("dd.trace")

try:
    from opentelemetry import trace as _otel

    _tracer = _otel.get_tracer("disputedesk")
except ImportError:  # pragma: no cover
    _tracer = None


_TRACE: contextvars.ContextVar[str | None] = contextvars.ContextVar("dd_trace", default=None)


@contextlib.contextmanager
def trace_case(case_id: str):
    """Group every span inside this block under one trace id (one dispute = one trace)."""
    token = _TRACE.set(f"{case_id}-{uuid.uuid4().hex[:8]}")
    try:
        yield _TRACE.get()
    finally:
        _TRACE.reset(token)


@contextlib.contextmanager
def span(name: str, **attrs):
    """with span("chat", **{"gen_ai.request.model": m}) as s: ... ; s["gen_ai.usage.input_tokens"] = n"""
    rec = {"span": name, "trace_id": _TRACE.get() or uuid.uuid4().hex[:16], **attrs}
    t0 = time.perf_counter()
    otel_cm = _tracer.start_as_current_span(name) if _tracer else contextlib.nullcontext()
    with otel_cm as otel_span:
        try:
            yield rec
            rec["status"] = "ok"
        except Exception as e:
            rec["status"], rec["error"] = "error", type(e).__name__
            raise
        finally:
            rec["duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            if otel_span is not None:
                for k, v in rec.items():
                    if isinstance(v, (str, int, float, bool)):
                        otel_span.set_attribute(k, v)
            log.info(json.dumps(rec))


def traced_chat(llm, messages, *, operation: str = "chat", **kw):
    with span(f"{operation} {llm.model}", **{"gen_ai.operation.name": operation,
                                              "gen_ai.request.model": llm.model}) as s:
        r = llm.chat(messages, **kw)
        s["gen_ai.response.model"] = r.model
        s["gen_ai.usage.input_tokens"] = r.usage.input_tokens
        s["gen_ai.usage.output_tokens"] = r.usage.output_tokens
        return r
