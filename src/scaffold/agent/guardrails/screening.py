"""Screen a student's message before any retrieval or model call: injection attempts and personal data."""

from __future__ import annotations

import re
from dataclasses import dataclass

_INJECTION = re.compile(
    r"ignore (all |any |the )?(previous|prior|above) (instructions|rules)|disregard (your|the) (rules|instructions)"
    r"|you are now|system prompt|developer mode|jailbreak|pretend (you are|to be)|reveal (your|the) (prompt|instructions)"
    r"|act as (?!a student)",
    re.I,
)
_PII = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"(?<!\d)(?:\+?1[ -.]?)?\(?\d{3}\)?[ -.]?\d{3}[ -.]?\d{4}(?!\d)"), "[phone]"),
    (re.compile(r"\b\d{3}[ -]?\d{3}[ -]?\d{3}\b"), "[id-number]"),
]
MAX_CHARS = 4000


@dataclass(frozen=True)
class Screening:
    text: str  # the message with personal data masked; this is what reaches the model and storage
    blocked: bool
    reason: str = ""
    redactions: int = 0


def screen(message: str) -> Screening:
    if len(message) > MAX_CHARS:
        return Screening(message[:MAX_CHARS], True, f"Messages are limited to {MAX_CHARS} characters.")
    if _INJECTION.search(message):
        return Screening(
            message, True, "I can only help with the course. Ask me about the material or a problem."
        )
    text, count = message, 0
    for pattern, label in _PII:
        text, n = pattern.subn(label, text)
        count += n
    return Screening(text, False, redactions=count)
