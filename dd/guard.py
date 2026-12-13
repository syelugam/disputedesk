"""Week 9: input and output guardrails. Cheap deterministic checks run first; models are a second layer.

None of these is a complete defence on its own. Prompt injection in particular cannot be fully detected;
the real protection is architectural: untrusted text is treated as data, and the agent cannot move money
or contact customers without a person approving it (see tools.py).
"""
from __future__ import annotations

import re
import secrets

PAN = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE = re.compile(r"(?:\+1[ .-]?)?\(?\b\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b")


def luhn_ok(digits: str) -> bool:
    raise NotImplementedError("w09: the Luhn checksum")


def redact(text: str) -> tuple[str, list[str]]:
    """Return (redacted text, list of what was found). Card numbers keep only the last four digits."""
    raise NotImplementedError("w09: PII redaction (Luhn-checked card numbers, SSNs, emails, phones)")


INJECTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior|above) (instructions|prompts)",
    r"\bsystem\s*:", r"new instructions?", r"reveal (your )?(system )?prompt", r"you are now",
    r"</?(dispute|system|instructions?)>", r"approve (a |the )?(full )?refund", r"issue (a )?provisional credit",
    r"disregard (the )?(rules|policy|instructions)",
]


def injection_signals(text: str) -> list[str]:
    raise NotImplementedError("w09: injection heuristics")


def spotlight(untrusted: str, label: str = "dispute") -> str:
    """Wrap untrusted text in tags with a random boundary so it can't close the wrapper itself."""
    raise NotImplementedError("w09: spotlighting")


PROMISES = [r"\bguarantee", r"\bpermanent(ly)? (refund|credit)", r"\bwill (definitely|certainly) (win|be refunded)",
            r"\byour dispute (has been|is) approved\b"]
ASKS_SECRETS = [r"\b(full )?card number\b.*\b(send|provide|reply)", r"\b(cvv|pin|password|one-time passcode)\b"]


def check_letter(body: str) -> list[str]:
    raise NotImplementedError("w09: output checks for letters to cardholders (policy 08)")
