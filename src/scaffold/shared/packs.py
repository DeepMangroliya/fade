"""The course-pack contract: what a course must declare. Packs import only this module."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class Concept(BaseModel):
    id: str
    name: str
    keywords: list[str]


class Problem(BaseModel):
    """A practice item with a deterministic answer key."""

    id: str
    concept_id: str
    prompt: str
    answer: str
    # Accepted alternative spellings of the answer.
    accepted: list[str] = []
    worked_solution: str
    hints: list[str] = []


class AssessmentWindow(BaseModel):
    """While open, the tutor gives concept-only help on these concepts."""

    name: str
    concept_ids: list[str]
    opens: datetime
    closes: datetime


class SourceDocument(BaseModel):
    """Course material the pack points to, with its licence for attribution."""

    id: str
    title: str
    url: str
    licence: str
    version: str


class CoursePack(BaseModel):
    id: str
    title: str
    concepts: list[Concept]
    problems: list[Problem]
    assessments: list[AssessmentWindow] = []
    documents: list[SourceDocument] = []

    def concept(self, concept_id: str) -> Concept | None:
        return next((c for c in self.concepts if c.id == concept_id), None)

    def problem(self, problem_id: str) -> Problem | None:
        return next((p for p in self.problems if p.id == problem_id), None)
