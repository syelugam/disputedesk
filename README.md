# DisputeDesk

An AI case assistant for card disputes at a fictional issuer, **Northwind Card Services**. It is the project you
build, week by week, in the AI Launchpad course (v3). All data is synthetic.

What it does when it's finished:

1. **Reads** a cardholder's message, removes personal data and flags prompt-injection attempts.
2. **Triages** it into a Visa dispute category and reason code with a validated, structured output.
3. **Answers** agents' policy questions from a policy library, with citations, and refuses when the answer isn't there.
4. **Prepares the case** with an agent that looks up transactions, computes Regulation E / Z deadlines, finds duplicates,
   and *requests* actions (provisional credit, letters, escalation) in a human approval queue. It never moves money.
5. **Proves its quality** with evals (golden sets, LLM-as-judge calibrated against your labels, agent trajectory checks)
   and a CI gate that blocks regressions.
6. **Runs in production**: gateway with routing, fallbacks, caching and rate limits; tracing; FastAPI; Docker; cloud deploy.

## Quick start (works offline, no API key)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # DD_PROVIDER=fake: offline rules, free
python data/gen_data.py         # already generated; re-run any time (deterministic)
python -m pytest -q             # starter: most tests fail until you implement them - that's the course
uvicorn dd.api:app --reload     # http://localhost:8000
```
Switch to a real model by setting `DD_PROVIDER`, `DD_SMALL_MODEL`, `DD_LARGE_MODEL` and the API key in `.env`.

## Starter vs reference
- `disputedesk/` (starter): the functions you write in each week raise `NotImplementedError("wNN: ...")`.
  Tests for a week: `python -m pytest -q -m w03`.
- `reference-solution/`: the finished project. Write yours first; compare after.

## Product versions you ship
| Version | Week | What's new |
|---|---|---|
| v0 | 1 | One prompt classifies a dispute; baseline accuracy on the golden set |
| v0.5 | 2 | Token, cost and latency measurements (TTFT vs decode) |
| v1 | 3 | Structured triage with schema validation and a repair loop |
| v1.5 | 4 | Policy search: embeddings, BM25, hybrid with reciprocal rank fusion |
| v2 | 5 | Cited policy answers with refusal; retrieval and answer metrics |
| v2.5 | 6 | Eval harness, calibrated judge, statistics, CI gate |
| v3 | 7 | Case agent with tools, deadlines and a human approval queue |
| v3.5 | 8 | MCP server; multi-step workflows; tracing |
| v4 | 9 | Guardrails: PII redaction, injection defences, letter checks, red-team report |
| v4.5 | 10 | Gateway: routing, fallbacks, circuit breaker, caching, rate limits, cost by feature |
| v5 | 11 | API, UI, Docker, CI/CD, monitoring, deployed |
| v5.5 | 13 | Classical baseline vs LLM vs fine-tuned model, compared on one golden set |

## Layout
```
data/          synthetic customers, cards, transactions, disputes, golden sets, policy library
dd/            the application (one module per capability)
dd/prompts/    versioned prompts
dd/evals/      eval harness, statistics, judge, gate, thresholds
ml/            classical baseline and fine-tuning data (week 13)
tests/         one file per week (pytest markers w01 ... w13)
docs/          architecture, decision log, design-doc and red-team templates
web/           a minimal UI served by the API
```

## Safety by design
- Write actions only create approvals; a person approves every credit, letter and escalation.
- Untrusted text is redacted, spotlighted and never treated as instructions.
- Tests and CI run against the offline model, so they're free and deterministic.

The regulation summaries in `data/policies/` are simplified for learning and are not legal advice.
