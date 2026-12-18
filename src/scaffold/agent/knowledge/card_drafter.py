"""Draft a candidate explanation card for a concept from its slides; it waits for an instructor before use."""

from __future__ import annotations

import uuid

from pydantic_ai import Agent

from scaffold.data_access.vectors.course_index import CourseIndex
from scaffold.shared.packs import CoursePack
from scaffold.shared.records import KnowledgeCard

DRAFT_INSTRUCTIONS = """You write short explanation cards for an introductory Python course.
Using only the slide text given, write 3-4 plain sentences that explain the concept to a struggling student,
then one line starting "Common mistake:" naming the misconception the slides warn about. No code longer than one line."""


class CardDrafter:
    def __init__(self, agent: Agent[None, str], index: CourseIndex) -> None:
        self._agent = agent
        self._index = index

    async def draft(self, pack: CoursePack, concept_id: str) -> KnowledgeCard:
        concept = pack.concept(concept_id)
        name = concept.name if concept else concept_id
        chunks = await self._index.chunks_for_concept(pack.id, concept_id, limit=4)
        slides = "\n\n".join(f"{c.document_title}, slide {c.page}:\n{c.text}" for c in chunks)
        result = await self._agent.run(f"{DRAFT_INSTRUCTIONS}\n\nCONCEPT: {name}\n\nSLIDES:\n{slides}")
        body, _, mistake = result.output.partition("Common mistake:")
        return KnowledgeCard(
            id=uuid.uuid4().hex[:12],
            course_id=pack.id,
            concept_id=concept_id,
            body=body.strip(),
            draft_body=body.strip(),
            misconception=mistake.strip(),
            source_chunk_ids=[c.chunk_id for c in chunks],
        )
