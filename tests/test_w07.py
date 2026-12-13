from pathlib import Path
import json

import pytest

from dd.agent import run_agent
from dd.evals.agent_eval import constraints
from dd.fake import FakeLLM
from dd.llm import LLMResponse, ToolCall
from dd.pipeline import process
from dd.tools import APPROVALS, compute_deadlines, find_duplicates, recommend_provisional_credit

pytestmark = pytest.mark.w07


def test_debit_deadline_skips_weekend_and_thanksgiving():
    d = compute_deadlines("debit", "2026-11-20", today="2026-11-30")
    assert d["decide_or_provisionally_credit_by"] == "2026-12-07"
    assert d["business_days_left_to_decide"] == 5 and d["urgent"] is False


def test_credit_deadlines():
    d = compute_deadlines("credit", "2026-11-20")
    assert d["acknowledge_by"] == "2026-12-20" and d["resolve_by_at_latest"] == "2027-02-18"


def test_duplicate_finder_on_seeded_data():
    from dd.tools import ledger

    tx = ledger()["transactions"]
    seen = {}
    pair = None
    for t in tx:
        k = (t["card_id"], t["merchant"], t["amount"], t["posted"])
        if k in seen:
            pair = (seen[k], t["txn_id"])
            break
        seen[k] = t["txn_id"]
    assert pair, "the generator seeds real duplicates"
    assert find_duplicates(pair[0])["is_duplicate_likely"]


def test_write_tools_only_request_approval_and_are_idempotent():
    a = recommend_provisional_credit("D1", 40.0, "policy 04")
    b = recommend_provisional_credit("D1", 40.0, "policy 04")
    assert a["status"] == "pending_human_approval" and a["approval_id"] == b["approval_id"]
    assert len(APPROVALS.pending()) == 1


def test_agent_reports_unknown_tools_and_bad_args():
    script = [LLMResponse("", [ToolCall("1", "issue_refund", {"amount": 5000})]),
              LLMResponse("", [ToolCall("2", "compute_deadlines", {"product": "debit"})]),
              LLMResponse("done")]
    fake = FakeLLM(script=script)
    res = run_agent({"dispute_id": "D1"}, "text", fake)
    assert res.stopped == "done"
    errs = [t["error"] for t in res.trajectory]
    assert "not available" in errs[0] and "bad arguments" in errs[1]


def test_agent_stops_at_max_steps():
    loop = [LLMResponse("", [ToolCall(str(i), "compute_deadlines", {"product": "debit", "received": f"2026-11-{i:02d}"})])
            for i in range(1, 20)]
    res = run_agent({"dispute_id": "D1"}, "t", FakeLLM(script=loop), max_steps=3)
    assert res.stopped == "max_steps" and len(res.trajectory) == 3


def test_pipeline_respects_constraints():
    d = json.loads(open(Path(__file__).resolve().parent.parent / "data" / "golden_disputes.jsonl").readline())
    out = process(d)
    assert constraints(out) == []
