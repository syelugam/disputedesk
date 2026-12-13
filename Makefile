.PHONY: setup data test week eval gate serve mcp
setup:            ## create .venv and install
	python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && cp -n .env.example .env || true
data:             ## regenerate synthetic data (deterministic)
	python data/gen_data.py
test:             ## all tests
	python -m pytest -q
week:             ## one week's tests, e.g. make week W=w03
	python -m pytest -q -m $(W)
eval:             ## classifier + RAG + agent evals
	python -m dd.evals.classify_eval && python -m dd.evals.rag_eval && python -m dd.evals.agent_eval
gate:             ## CI quality gate
	python -m dd.evals.gate
serve:            ## API + UI on http://localhost:8000
	uvicorn dd.api:app --reload
mcp:              ## MCP server over stdio
	python -m dd.mcp_server
