"""Records the agent layer reasons about and the data-access layer stores; no I/O here."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(UTC)


class MasteryState(BaseModel):
    """Per student-concept knowledge estimate with forgetting; see agent/memory/mastery.py."""

    concept_id: str
    p_mastery: float = 0.2
    half_life_days: float = 3.0
    last_practiced: datetime | None = None
    attempts: int = 0
    correct: int = 0


class ProblemAttempts(BaseModel):
    """How hard a student has tried one problem; drives the hint ladder."""

    problem_id: str
    genuine_attempts: int = 0
    help_requests: int = 0
    solved: bool = False
    last_level: int = 0


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    text: str
    at: datetime = Field(default_factory=utcnow)
    hint_level: int | None = None
    problem_id: str | None = None
    concept_ids: list[str] = []
    citations: list[str] = []
    card_ids: list[str] = []
    trace_id: str | None = None


class SessionSummary(BaseModel):
    """Structured digest of one finished session, used as context next time."""

    session_id: str
    concepts: list[str] = []
    struggles: list[str] = []
    helped: list[str] = []
    text: str = ""
    at: datetime = Field(default_factory=utcnow)


class CardStatus(StrEnum):
    CANDIDATE = "candidate"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETIRED = "retired"


class KnowledgeCard(BaseModel):
    """An explanation of one concept, proposed by the system and owned by the instructor."""

    id: str
    course_id: str
    concept_id: str
    status: CardStatus = CardStatus.CANDIDATE
    body: str
    draft_body: str
    misconception: str = ""
    source_chunk_ids: list[str] = []
    version: int = 1
    created_at: datetime = Field(default_factory=utcnow)
    decided_by: str | None = None
    shown: int = 0
    solved_after: int = 0


class CardEvent(BaseModel):
    card_id: str
    action: str
    actor: str
    at: datetime = Field(default_factory=utcnow)
    reason: str = ""
    before: str = ""
    after: str = ""


class PairSource(StrEnum):
    INSTRUCTOR_RANKING = "instructor_ranking"
    INSTRUCTOR_EDIT = "instructor_edit"
    SYNTHETIC = "synthetic"


class PreferencePair(BaseModel):
    """One judgement: ``chosen`` teaches better than ``rejected`` for ``prompt``."""

    id: str
    course_id: str
    prompt: str
    context: str = ""
    chosen: str
    rejected: str
    source: PairSource
    hint_level: int = 0
    actor: str = ""
    consented: bool = True
    at: datetime = Field(default_factory=utcnow)


class Comparison(BaseModel):
    """Two candidate replies waiting for an instructor's ranking."""

    id: str
    course_id: str
    prompt: str
    context: str
    hint_level: int
    reply_a: str
    reply_b: str
    decided: bool = False
    at: datetime = Field(default_factory=utcnow)


class OutreachStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    DISCARDED = "discarded"


class OutreachDraft(BaseModel):
    id: str
    advisor_id: str
    student_id: str
    program_id: str
    message: str
    reasons: list[str] = []
    status: OutreachStatus = OutreachStatus.DRAFT
    at: datetime = Field(default_factory=utcnow)
    decided_at: datetime | None = None


class AuditEvent(BaseModel):
    actor: str
    role: str
    action: str
    target: str
    detail: str = ""
    at: datetime = Field(default_factory=utcnow)
