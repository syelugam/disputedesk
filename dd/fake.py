"""A deterministic stand-in for a real model, so the project runs and tests pass offline and for free.

It is deliberately imperfect (keyword rules), which gives you a realistic baseline to beat with a real model.
Prompts carry a `<!-- task: name -->` marker; real models ignore it, the fake uses it to pick a behaviour.
You can also script exact responses for tests: FakeLLM(script=[LLMResponse(...), ...]).
"""
from __future__ import annotations

import json
import re
from typing import Iterator

from .llm import LLMResponse, ToolCall, Usage

RULES: list[tuple[str, str]] = [  # (regex, reason code) - first match wins
    (r"never arrived|not delivered|nothing was delivered|never happened|hasn'?t updated", "13.1"),
    (r"(cancel\w*).*(membership|subscription|renewal)|keeps billing|(membership|subscription).*(cancel\w*)", "13.2"),
    (r"cancel\w* (my )?(booking|order|reservation)|free cancellation|reservation .*cancel", "13.7"),
    (r"refund|credit receipt|returned", "13.6"),
    (r"broken|not what was advertised|stopped working|defective|not as described", "13.3"),
    (r"twice|duplicate|double charge|two charges|two times|with cash", "12.6"),
    (r"receipt shows|instead of the|wrong amount|signed for|agreed on", "12.5"),
    (r"declined", "11.3"),
    (r"stolen|lost my card|swipe|in person|in-store|copied", "10.3"),
    (r"did not make|not authori[sz]ed|don'?t recogni[sz]e|wasn'?t me|never shopped|stolen", "10.4"),
]
CATEGORY = {"10": "fraud", "11": "authorization", "12": "processing_error", "13": "consumer_dispute"}


def rule_code(text: str) -> tuple[str, float]:
    t = text.lower()
    hits = [code for pat, code in RULES if re.search(pat, t)]
    if not hits:
        return "10.4", 0.35
    conf = 0.92 if len(set(hits)) == 1 else 0.62  # several rules fired -> less sure
    return hits[0], conf


def _amount(text: str) -> float | None:
    m = re.search(r"\$\s?(\d+(?:\.\d{1,2})?)", text) or re.search(r"(\d+\.\d{2}) dollars", text)
    return float(m.group(1)) if m else None


def _merchant(text: str) -> str | None:
    from .tools import MERCHANT_NAMES  # late import: avoid a cycle

    for name in MERCHANT_NAMES:
        if name.lower() in text.lower():
            return name
    return None


def _last_user(messages: list[dict]) -> str:
    for m in reversed(messages):
        if m["role"] == "user" and isinstance(m["content"], str):
            return m["content"]
    return ""


class FakeLLM:
    model = "fake-rules-v1"

    def __init__(self, script: list[LLMResponse] | None = None):
        self.script = list(script or [])
        self.calls: list[dict] = []

    def _usage(self, prompt: str, out: str) -> Usage:
        return Usage(input_tokens=max(1, len(prompt) // 4), output_tokens=max(1, len(out) // 4))

    def chat(self, messages, *, system=None, tools=None, tool_choice=None, max_tokens=1024, temperature=0.0):
        self.calls.append({"messages": messages, "system": system, "tools": tools, "tool_choice": tool_choice})
        if self.script:
            return self.script.pop(0)
        system = system or ""
        user = _last_user(messages)
        prompt = system + json.dumps(messages)
        task = (re.search(r"<!-- task: ([\w-]+) -->", system) or re.search(r"<!-- task: ([\w-]+) -->", user))
        task = task.group(1) if task else ""

        if tool_choice == "record_triage":
            text = re.sub(r"<[^>]+>", " ", user)
            code, conf = rule_code(text)
            args = {"category": CATEGORY[code[:2]], "reason_code": code, "confidence": conf,
                    "merchant": _merchant(text), "amount": _amount(text), "txn_date": None,
                    "contacted_merchant": bool(re.search(r"emailed|contacted|won'?t reply|refuse|ignore", text.lower()))
                    if code.startswith("13") else None,
                    "customer_wants": "replace_card" if code.startswith("10") else "refund",
                    "summary": text.strip()[:200], "needs_human": conf < 0.7, "reasons": [f"keyword rule -> {code}"]}
            return LLMResponse("", [ToolCall("call_fake_1", "record_triage", args)], self._usage(prompt, str(args)),
                               self.model, "tool_use")

        if task == "classify_v0":
            code, _ = rule_code(user)
            out = CATEGORY[code[:2]]
            return LLMResponse(out, usage=self._usage(prompt, out), model=self.model, stop_reason="end_turn")

        if task == "policy_answer":
            ctx = re.findall(r'<doc id="(\d+)"[^>]*>(.*?)</doc>', user, flags=re.S)
            def stems(t: str) -> set[str]:
                return {w.rstrip("s") for w in re.findall(r"[a-z0-9$]+", t.lower()) if len(w) > 2}

            qwords = stems(re.sub(r"<[^>]+>", " ", user.split("Question:")[-1]))
            qwords -= {"the", "what", "how", "when", "for", "doe", "can", "have", "must", "which", "who", "our", "with"}
            best, best_score = None, 0.0
            for doc_id, body in ctx:
                for sent in re.split(r"(?<=[.!?])\s+|\n+", body):
                    score = len(qwords & stems(sent)) / (1 + len(qwords))
                    if score > best_score:
                        best, best_score = (doc_id, sent.strip(" -*|")), score
            if not best or best_score < 0.25:
                out = "I can't find this in the policy library, so I can't answer it."
            else:
                out = f"{best[1]} [{best[0]}]"
            return LLMResponse(out, usage=self._usage(prompt, out), model=self.model, stop_reason="end_turn")

        if task == "judge":
            out = json.dumps({"score": 1, "reason": "fake judge: cited answer present"} if "[" in user
                             else {"score": 0, "reason": "fake judge: no citation"})
            return LLMResponse(out, usage=self._usage(prompt, out), model=self.model, stop_reason="end_turn")

        if tools:  # agent mode: a simple, safe, deterministic policy
            return self._agent_step(messages, tools, prompt)

        out = "OK"
        return LLMResponse(out, usage=self._usage(prompt, out), model=self.model, stop_reason="end_turn")

    def _agent_step(self, messages, tools, prompt) -> LLMResponse:
        names = {t["name"] for t in tools}
        done = [m["name"] for m in messages if m["role"] == "tool"]
        brief = json.loads(re.search(r"<case>(.*?)</case>", _first_user(messages), re.S).group(1))
        plan = ["compute_deadlines", "search_transactions"]
        if brief["category"] == "processing_error" and "find_duplicates" in names:
            plan.append("find_duplicates")
        if brief.get("needs_human") or (brief.get("amount") or 0) > 500:
            plan.append("escalate")
        elif "recommend_provisional_credit" in names and brief["category"] != "consumer_dispute":
            plan.append("recommend_provisional_credit")
        plan.append("draft_customer_letter")
        for step in plan:
            if step not in done and step in names:
                args = _args_for(step, brief, messages)
                return LLMResponse("", [ToolCall(f"call_{len(done) + 1}", step, args)],
                                   self._usage(prompt, step), self.model, "tool_use")
        out = f"Triage complete for {brief['dispute_id']}: " + ", ".join(done) + "."
        return LLMResponse(out, usage=self._usage(prompt, out), model=self.model, stop_reason="end_turn")

    def stream(self, messages, *, system=None, max_tokens=1024, temperature=0.0) -> Iterator[str]:
        r = self.chat(messages, system=system, max_tokens=max_tokens, temperature=temperature)
        for word in r.text.split(" "):
            yield word + " "


def _first_user(messages: list[dict]) -> str:
    return next(m["content"] for m in messages if m["role"] == "user")


def _args_for(step: str, b: dict, messages: list[dict]) -> dict:
    if step == "compute_deadlines":
        return {"product": b["product"], "received": b["received"]}
    if step == "search_transactions":
        return {"card_id": b["card_id"], "merchant": b.get("merchant"), "amount": b.get("amount")}
    if step == "find_duplicates":
        found = [m for m in messages if m["role"] == "tool" and m["name"] == "search_transactions"]
        txns = json.loads(found[-1]["content"]).get("transactions", []) if found else []
        return {"txn_id": txns[0]["txn_id"] if txns else "unknown"}
    if step == "escalate":
        return {"dispute_id": b["dispute_id"], "reason": "needs human review (low confidence or amount over limit)"}
    if step == "recommend_provisional_credit":
        return {"dispute_id": b["dispute_id"], "amount": b.get("amount") or 0, "reason": "policy 04"}
    return {"dispute_id": b["dispute_id"], "body": "We have received your dispute and will update you by the date "
            "shown in your case. We have not reached a decision yet."}
