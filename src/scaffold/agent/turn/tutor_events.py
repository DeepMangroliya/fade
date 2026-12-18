"""What a tutor turn tells the caller, in order; the presentation layer turns these into AG-UI events."""

from __future__ import annotations

from dataclasses import dataclass, field

from scaffold.agent.pedagogy.hint_policy import HelpDecision
from scaffold.shared.evidence import Citation


@dataclass(frozen=True)
class Blocked:
    reason: str


@dataclass(frozen=True)
class PracticeGraded:
    problem_id: str
    correct: bool
    mastery: float
    concept_name: str


@dataclass(frozen=True)
class HelpChosen:
    decision: HelpDecision


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class Grounded:
    citations: list[Citation]
    unsupported_sentences: int
    fabricated_markers: int
    leak_blocks: int
    insufficient_evidence: bool


@dataclass(frozen=True)
class TurnDone:
    timings: dict[str, float] = field(default_factory=dict)
    input_tokens: int = 0
    output_tokens: int = 0


TutorEvent = Blocked | PracticeGraded | HelpChosen | TextDelta | Grounded | TurnDone
