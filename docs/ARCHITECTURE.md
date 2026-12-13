# DisputeDesk architecture

```
cardholder message
   │
   ▼
guard.redact ─► guard.injection_signals ─► classify.triage (forced tool call + schema validation + repair)
   │                                              │
   │                                              ▼
   │                               pipeline: needs_human? (confidence, amount, injection)
   │                                              │
   ▼                                              ▼
guard.spotlight(text) ───────────────► agent.run_agent (bounded loop, allowlisted tools)
                                                  │
                    ┌─────────────────────────────┼──────────────────────────────┐
                    ▼                             ▼                              ▼
           read tools (ledger,            rag.answer (hybrid retrieval,     write tools ─► ApprovalStore
           deadlines, duplicates)         citations, refusal)               (pending until a person decides)
```

Every model call can go through `gateway.Gateway` (routing, fallbacks, breaker, cache, rate limit, cost ledger)
and `telemetry.span` (OpenTelemetry GenAI attributes).

## Key decisions
See `docs/DECISIONS.md`. Add one entry each week.
