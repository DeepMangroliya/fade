"""Retrieved passages and the citations built from them; carried unchanged from retrieval to the UI."""

from __future__ import annotations

from pydantic import BaseModel


class Passage(BaseModel):
    """One chunk of course material with the provenance needed to cite it."""

    chunk_id: str
    course_id: str
    document_id: str
    document_title: str
    document_version: str
    source_url: str
    page: int
    section: str
    text: str
    concept_ids: list[str] = []
    score: float = 0.0


class Citation(BaseModel):
    """A source marker in a reply. ``marker`` is the [S#] number shown to the student."""

    marker: int
    chunk_id: str
    document_title: str
    page: int
    section: str
    snippet: str
    source_url: str
    supported: bool
