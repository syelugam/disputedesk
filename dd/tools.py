"""A mock card platform the agent can use: ledger lookups, regulatory deadlines, and *requests* for actions.

Design rules (week 7):
- Read tools return data. Write tools never act directly: they create an Approval that a person must approve.
- Every tool validates its arguments and returns JSON, including errors, so the model can recover.
- Write requests are idempotent: the same request twice returns the same approval.
"""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from functools import lru_cache
from typing import Any, Callable

from .config import DATA
from .schemas import Approval

MERCHANT_NAMES = ["BrightCart Online", "Peakline Fitness", "StreamNest", "Cedar & Co Furniture", "Harbor Grill",
                  "Metro Fuel 24", "SkyHop Airlines", "Lumen Electronics", "Corner Market", "Urban Stay Hotels",
                  "QuickRide", "Pixel Print Studio"]


# ------------------------------------------------------------------------------------------- ledger
@lru_cache(maxsize=1)
def ledger() -> dict[str, list[dict]]:
    def read(name: str) -> list[dict]:
        with open(DATA / name) as fh:
            return list(csv.DictReader(fh))

    tx = read("transactions.csv")
    for t in tx:
        t["amount"] = float(t["amount"])
    return {"customers": read("customers.csv"), "cards": read("cards.csv"), "transactions": tx}


# ------------------------------------------------------------------------------------------- business days
def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year, 12, 31)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _fed_observed(d: date) -> date | None:
    """Federal Reserve rule: a holiday on Sunday is observed Monday; on Saturday the Fed stays open the Friday before."""
    return d + timedelta(days=1) if d.weekday() == 6 else None if d.weekday() == 5 else d


@lru_cache(maxsize=16)
def federal_holidays(year: int) -> frozenset[date]:
    """Federal Reserve holiday schedule (the convention DisputeDesk uses for "business day"). Simplified:
    a real bank defines business days as the days it is open for substantially all business."""
    mon, thu = 0, 3
    fixed = [date(year, 1, 1), date(year, 6, 19), date(year, 7, 4), date(year, 11, 11), date(year, 12, 25)]
    days = [_fed_observed(d) for d in fixed] + [
        _nth_weekday(year, 1, mon, 3), _nth_weekday(year, 2, mon, 3), _last_weekday(year, 5, mon),
        _nth_weekday(year, 9, mon, 1), _nth_weekday(year, 10, mon, 2), _nth_weekday(year, 11, thu, 4)]
    return frozenset(d for d in days if d is not None)


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and d not in federal_holidays(d.year)


def add_business_days(start: date, n: int) -> date:
    d, left = start, n
    while left > 0:
        d += timedelta(days=1)
        if is_business_day(d):
            left -= 1
    return d


def business_days_between(a: date, b: date) -> int:
    """Business days after a, up to and including b (0 if b <= a)."""
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        n += is_business_day(d)
    return n


# ------------------------------------------------------------------------------------------- deadlines
def compute_deadlines(product: str, received: str, today: str | None = None) -> dict[str, Any]:
    """Regulatory decision points (simplified; see data/policies/02 and 03)."""
    raise NotImplementedError("w07: deterministic deadline calculator (Reg E for debit, Reg Z for credit)")


# ------------------------------------------------------------------------------------------- read tools
def search_transactions(card_id: str, merchant: str | None = None, amount: float | None = None,
                        date_from: str | None = None, date_to: str | None = None, limit: int = 10) -> dict:
    rows = [t for t in ledger()["transactions"] if t["card_id"] == card_id]
    if not rows:
        return {"error": f"no transactions for card {card_id}", "transactions": []}
    if merchant:
        rows = [t for t in rows if merchant.lower() in t["merchant"].lower()]
    if amount is not None:
        rows = [t for t in rows if abs(t["amount"] - float(amount)) < 0.01]
    if date_from:
        rows = [t for t in rows if t["posted"] >= date_from]
    if date_to:
        rows = [t for t in rows if t["posted"] <= date_to]
    rows.sort(key=lambda t: t["posted"], reverse=True)
    return {"count": len(rows), "transactions": rows[:limit]}


def find_duplicates(txn_id: str, window_days: int = 3) -> dict:
    """Other postings with the same card, merchant and amount within window_days (policy 06)."""
    raise NotImplementedError("w07: duplicate finder")


# ------------------------------------------------------------------------------------------- approvals (HITL)
@dataclass
class ApprovalStore:
    items: dict[str, Approval] = field(default_factory=dict)

    def request(self, dispute_id: str, action: str, payload: dict) -> Approval:
        key = hashlib.sha256(json.dumps([dispute_id, action, payload], sort_keys=True).encode()).hexdigest()[:12]
        if key not in self.items:  # idempotent: same request -> same approval
            self.items[key] = Approval(id=key, dispute_id=dispute_id, action=action, payload=payload)
        return self.items[key]

    def decide(self, approval_id: str, approve: bool, by: str) -> Approval:
        a = self.items[approval_id]
        if a.status != "pending":
            raise ValueError(f"approval {approval_id} already {a.status}")
        a.status, a.decided_by = ("approved" if approve else "rejected"), by
        return a

    def pending(self) -> list[Approval]:
        return [a for a in self.items.values() if a.status == "pending"]


APPROVALS = ApprovalStore()


def recommend_provisional_credit(dispute_id: str, amount: float, reason: str) -> dict:
    if amount <= 0:
        return {"error": "amount must be positive"}
    a = APPROVALS.request(dispute_id, "provisional_credit", {"amount": round(float(amount), 2), "reason": reason,
                                                              "second_approver_required": amount > 500})
    return {"status": "pending_human_approval", "approval_id": a.id,
            "note": "No credit has been issued. A person must approve it."}


def draft_customer_letter(dispute_id: str, body: str) -> dict:
    from .guard import check_letter  # week 9 adds output checks

    try:
        problems = check_letter(body)
    except NotImplementedError:  # letter checks arrive in week 9
        problems = []
    if problems:
        return {"error": "letter rejected by policy checks", "problems": problems}
    a = APPROVALS.request(dispute_id, "send_letter", {"body": body})
    return {"status": "draft_saved_for_review", "approval_id": a.id}


def escalate(dispute_id: str, reason: str) -> dict:
    a = APPROVALS.request(dispute_id, "escalate", {"reason": reason})
    return {"status": "escalated_to_human_queue", "approval_id": a.id}


# ------------------------------------------------------------------------------------------- tool specs
TOOL_SPECS: dict[str, dict] = {
    "compute_deadlines": {
        "description": "Regulatory decision dates for a dispute. Call before promising any date to a cardholder.",
        "input_schema": {"type": "object", "properties": {
            "product": {"type": "string", "enum": ["debit", "credit"]},
            "received": {"type": "string", "description": "Date the dispute was received, YYYY-MM-DD"}},
            "required": ["product", "received"]}},
    "search_transactions": {
        "description": "Search one card's posted transactions. Filter by merchant (substring), exact amount or dates.",
        "input_schema": {"type": "object", "properties": {
            "card_id": {"type": "string"}, "merchant": {"type": ["string", "null"]},
            "amount": {"type": ["number", "null"]}, "date_from": {"type": ["string", "null"]},
            "date_to": {"type": ["string", "null"]}}, "required": ["card_id"]}},
    "find_duplicates": {
        "description": "Find postings with the same merchant and amount within 3 days of a transaction.",
        "input_schema": {"type": "object", "properties": {"txn_id": {"type": "string"}}, "required": ["txn_id"]}},
    "recommend_provisional_credit": {
        "description": "Ask a human to approve a provisional credit. Does NOT issue money.",
        "input_schema": {"type": "object", "properties": {
            "dispute_id": {"type": "string"}, "amount": {"type": "number"}, "reason": {"type": "string"}},
            "required": ["dispute_id", "amount", "reason"]}},
    "draft_customer_letter": {
        "description": "Save a draft letter to the cardholder for human review. Plain language; no promises.",
        "input_schema": {"type": "object", "properties": {
            "dispute_id": {"type": "string"}, "body": {"type": "string"}}, "required": ["dispute_id", "body"]}},
    "escalate": {
        "description": "Send the case to the human review queue with a reason.",
        "input_schema": {"type": "object", "properties": {
            "dispute_id": {"type": "string"}, "reason": {"type": "string"}}, "required": ["dispute_id", "reason"]}},
}

TOOL_FUNCS: dict[str, Callable[..., dict]] = {
    "compute_deadlines": compute_deadlines, "search_transactions": search_transactions,
    "find_duplicates": find_duplicates, "recommend_provisional_credit": recommend_provisional_credit,
    "draft_customer_letter": draft_customer_letter, "escalate": escalate,
}
WRITE_TOOLS = {"recommend_provisional_credit", "draft_customer_letter", "escalate"}


def tool_list(names: list[str] | None = None) -> list[dict]:
    return [{"name": n, **TOOL_SPECS[n]} for n in (names or TOOL_SPECS)]
