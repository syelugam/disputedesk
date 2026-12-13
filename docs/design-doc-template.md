# Design doc: <system>   (week 15)

1. **Problem and users** - who, what job, what "good" means in numbers
2. **Requirements** - functional; non-functional (latency p95, cost per case, availability, compliance)
3. **Scale estimate** - requests/day, tokens/request, peak QPS, monthly token cost
4. **Architecture** - diagram; data flow; where models sit; sync vs async
5. **Model choices** - which tier for which step, and why; fallback plan
6. **Retrieval** - corpus, chunking, index, hybrid, re-ranking, freshness, permissions
7. **Agents and tools** - tools, permissions, human approval points, stop conditions
8. **Evaluation** - golden sets, metrics, judge calibration, online signals, release gate
9. **Safety and security** - threat model (OWASP LLM / Agentic), PII, injection, abuse
10. **Operations** - gateway, caching, observability, incident playbook, cost controls
11. **Risks and trade-offs** - what you chose not to do and why
12. **Rollout** - shadow mode, canary, success criteria, rollback
