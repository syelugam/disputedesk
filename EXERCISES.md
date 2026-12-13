# Exercises in this starter

Each line is a function you implement. Run `python -m pytest -q -m wNN` for that week's tests.

- w01 dd/classify.py: v0 classifier - one prompt, normalise the one-word answer
- w01 dd/llm.py: retry with exponential backoff + full jitter
- w02 dd/tokens.py: measure time-to-first-token and decode speed with streaming
- w03 dd/classify.py: structured triage with validation and a repair loop
- w03 dd/schemas.py: the Triage schema (fields, constraints, cross-field validation)
- w04 dd/bm25.py: BM25 index (term frequencies, document frequencies, average length)
- w04 dd/bm25.py: BM25 scoring
- w04 dd/embed.py: cosine similarity with NumPy (normalise, then one matrix multiply)
- w04 dd/evals/rag_eval.py: retrieval metrics - hit@k and MRR against the expected source document
- w04 dd/retrieve.py: reciprocal rank fusion
- w04 dd/retrieve.py: structure-aware chunking with overlap
- w05 dd/rag.py: retrieve -> prompt with numbered context -> parse citations -> validate them
- w06 dd/evals/gate.py: compare each metric with its threshold
- w06 dd/evals/judge.py: a binary, rubric-based judge that returns parseable JSON
- w06 dd/evals/stats.py: Cohen's kappa
- w06 dd/evals/stats.py: bootstrap confidence interval
- w06 dd/evals/stats.py: precision / recall / F1 per class and macro average
- w07 dd/agent.py: the agent loop - allowlist, argument errors returned to the model, loop and budget guards
- w07 dd/evals/agent_eval.py: trajectory constraints
- w07 dd/tools.py: deterministic deadline calculator (Reg E for debit, Reg Z for credit)
- w07 dd/tools.py: duplicate finder
- w09 dd/guard.py: PII redaction (Luhn-checked card numbers, SSNs, emails, phones)
- w09 dd/guard.py: injection heuristics
- w09 dd/guard.py: output checks for letters to cardholders (policy 08)
- w09 dd/guard.py: spotlighting
- w09 dd/guard.py: the Luhn checksum
- w10 dd/gateway.py: cache -> rate limit -> route with fallback and breakers -> attribute cost
- w10 dd/gateway.py: circuit breaker - open after `threshold` consecutive failures, half-open after cooldown
- w10 dd/gateway.py: record a call result
- w10 dd/gateway.py: token-bucket rate limiter
- w11 dd/api.py: approve or reject; 404 for unknown ids, 409 if already decided
- w11 dd/api.py: policy endpoint
- w11 dd/api.py: triage endpoint
- w13 ml/baseline.py: train and evaluate the classical baseline
- w13 ml/make_sft_data.py: build SFT train/validation files in the messages format most trainers accept
