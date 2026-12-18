"""The hint ladder: how much help a student gets is decided here, in code, never by the model."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import IntEnum

from scaffold.shared.records import ProblemAttempts


class HintLevel(IntEnum):
    CLARIFY = 0  # ask what they tried and what they expect
    NUDGE = 1  # name the concept and ask a guiding question
    POINT = 2  # point at the slide and the step that matters
    ANALOGY = 3  # work a different, similar example
    WORKED = 4  # the full worked solution


@dataclass(frozen=True)
class HelpDecision:
    level: HintLevel
    # Why the level was chosen, shown to the student so the policy is never a mystery.
    reason: str
    assessment_mode: bool


# Phrases that ask for the answer without showing any work; they never count as an attempt.
_GIVE_UP = re.compile(
    r"\b(just tell|give me the answer|what'?s the answer|idk|i don'?t know|no idea|solve it)\b", re.I
)
_CODE_OR_VALUE = re.compile(r"`|\bdef\b|\bprint\b|=|\d|\[|\(|'[^']*'|\"[^\"]*\"")
MIN_REASONING_WORDS = 8


def is_genuine_attempt(message: str) -> bool:
    """An attempt shows work: code, a candidate value, or a sentence of reasoning."""
    if _GIVE_UP.search(message):
        return False
    return bool(_CODE_OR_VALUE.search(message)) or len(message.split()) >= MIN_REASONING_WORDS


def decide_help(
    attempts: ProblemAttempts | None, thresholds: tuple[int, int, int, int], assessment_mode: bool
) -> HelpDecision:
    """Pick the hint level from genuine attempts; during an assessment, concept help only."""
    if assessment_mode:
        return HelpDecision(
            HintLevel.NUDGE,
            "An assessment on this topic is open, so I can explain ideas but not solve it.",
            True,
        )
    if attempts is None:
        return HelpDecision(HintLevel.NUDGE, "General question: explaining the idea.", False)
    tried = attempts.genuine_attempts
    level = HintLevel(sum(tried >= t for t in thresholds))
    if level == HintLevel.CLARIFY:
        return HelpDecision(level, "Show me what you tried first, and I can give more specific help.", False)
    if level == HintLevel.WORKED:
        return HelpDecision(
            level, f"You've made {tried} real attempts, so here's the full worked solution.", False
        )
    needed = thresholds[level] - tried
    return HelpDecision(
        level, f"Hint {int(level)} of 4. {needed} more attempt(s) unlocks the next hint.", False
    )
