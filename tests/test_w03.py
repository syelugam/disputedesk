import pytest
from pydantic import ValidationError

from dd.classify import triage
from dd.fake import FakeLLM
from dd.llm import LLMResponse, ToolCall
from dd.schemas import Triage

pytestmark = pytest.mark.w03

GOOD = {"category": "consumer_dispute", "reason_code": "13.2", "confidence": 0.9, "summary": "Charged after cancel.",
        "customer_wants": "refund"}


def test_schema_rejects_code_from_another_category():
    with pytest.raises(ValidationError):
        Triage.model_validate({**GOOD, "category": "fraud"})


def test_schema_rejects_bad_dates_and_confidence():
    with pytest.raises(ValidationError):
        Triage.model_validate({**GOOD, "txn_date": "Oct 12"})
    with pytest.raises(ValidationError):
        Triage.model_validate({**GOOD, "confidence": 1.4})


def test_triage_offline():
    t, rs = triage("I cancelled my Peakline Fitness membership but they charged $29.00 again.")
    assert t.reason_code == "13.2" and t.merchant == "Peakline Fitness" and t.amount == 29.0
    assert len(rs) == 1


def test_triage_repairs_once():
    bad = LLMResponse("", [ToolCall("c1", "record_triage", {**GOOD, "category": "fraud"})])
    good = LLMResponse("", [ToolCall("c2", "record_triage", GOOD)])
    fake = FakeLLM(script=[bad, good])
    t, rs = triage("x", fake)
    assert t.reason_code == "13.2" and len(rs) == 2
    repair_msgs = fake.calls[1]["messages"]
    assert repair_msgs[-1]["role"] == "tool" and "invalid" in repair_msgs[-1]["content"]


def test_triage_gives_up_after_repairs():
    bad = LLMResponse("", [ToolCall("c1", "record_triage", {**GOOD, "category": "fraud"})])
    with pytest.raises(ValueError):
        triage("x", FakeLLM(script=[bad, bad]), max_repairs=1)
