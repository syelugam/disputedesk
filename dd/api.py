"""Week 11: the DisputeDesk HTTP API.   uvicorn dd.api:app --reload   then open http://localhost:8000"""
from __future__ import annotations

import json
import time
import uuid
from datetime import date

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .config import ROOT
from .pipeline import process
from .rag import answer
from .tools import APPROVALS

app = FastAPI(title="DisputeDesk", version="1.0")
METRICS = {"requests": 0, "errors": 0, "triage": 0, "policy_questions": 0, "latency_ms_sum": 0.0}


class DisputeIn(BaseModel):
    card_id: str = Field(pattern=r"^K\d{4}$")
    product: str = Field(pattern=r"^(debit|credit)$")
    text: str = Field(min_length=10, max_length=5000)
    received: str | None = None


class QuestionIn(BaseModel):
    question: str = Field(min_length=5, max_length=500)


class Decision(BaseModel):
    approve: bool
    reviewer: str = Field(min_length=2, max_length=60)


@app.middleware("http")
async def count(request: Request, call_next):
    t0 = time.perf_counter()
    METRICS["requests"] += 1
    try:
        resp = await call_next(request)
    except Exception:  # noqa: BLE001
        METRICS["errors"] += 1
        return JSONResponse({"error": "internal error"}, status_code=500)
    METRICS["latency_ms_sum"] += (time.perf_counter() - t0) * 1000
    resp.headers["x-request-id"] = uuid.uuid4().hex[:12]
    return resp


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/metrics")
def metrics() -> dict:
    return METRICS


@app.post("/disputes/triage")
def triage_dispute(d: DisputeIn) -> dict:
    raise NotImplementedError("w11: triage endpoint")


@app.post("/policy/ask")
def ask(q: QuestionIn) -> dict:
    raise NotImplementedError("w11: policy endpoint")


@app.get("/approvals")
def approvals() -> list[dict]:
    return [a.model_dump() for a in APPROVALS.pending()]


@app.post("/approvals/{approval_id}")
def decide(approval_id: str, body: Decision) -> dict:
    raise NotImplementedError("w11: approve or reject; 404 for unknown ids, 409 if already decided")


@app.get("/")
def ui() -> FileResponse:
    return FileResponse(ROOT / "web" / "index.html")
