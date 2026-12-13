"""Typed contracts. Every model output that code depends on is validated against one of these."""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

ReasonCode = Literal["10.3", "10.4", "11.3", "12.5", "12.6", "13.1", "13.2", "13.3", "13.6", "13.7"]
PREFIX = {"fraud": "10", "authorization": "11", "processing_error": "12", "consumer_dispute": "13"}


class Category(str, Enum):
    fraud = "fraud"
    authorization = "authorization"
    processing_error = "processing_error"
    consumer_dispute = "consumer_dispute"


class Triage(BaseModel):
    """The structured result of reading one dispute message."""

    pass  # TODO(w03): the Triage schema (fields, constraints, cross-field validation)


class PolicyAnswer(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list, description="policy file names the answer relies on")
    grounded: bool = True


class Approval(BaseModel):
    id: str
    dispute_id: str
    action: str
    payload: dict
    status: Literal["pending", "approved", "rejected"] = "pending"
    requested_by: str = "agent"
    decided_by: Optional[str] = None
