"""Ingest course material: store the original, extract, normalize, chunk, tag, embed and index."""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass

from scaffold.agent.ingestion.chunking import chunk_pages
from scaffold.agent.ingestion.concept_tagging import tag_concepts
from scaffold.agent.ingestion.extract import Page, extract_pages
from scaffold.agent.ingestion.normalize import needs_ligature_repair, normalize
from scaffold.data_access.embeddings.client import Embedder
from scaffold.data_access.storage.client import MaterialStore
from scaffold.data_access.vectors.course_index import CourseIndex
from scaffold.shared.evidence import Passage
from scaffold.shared.packs import CoursePack, SourceDocument

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestReport:
    document_id: str
    pages: int
    chunks: int
    ligatures_repaired: bool
    gcs_uri: str


class IngestionPipeline:
    def __init__(self, materials: MaterialStore, index: CourseIndex, embedder: Embedder) -> None:
        self._materials = materials
        self._index = index
        self._embedder = embedder

    async def ingest(
        self, pack: CoursePack, document: SourceDocument, data: bytes, filename: str
    ) -> IngestReport:
        uri = await self._materials.put(
            f"{pack.id}/{document.id}/{filename}", data, "application/octet-stream"
        )
        pages = extract_pages(data, filename)
        repair = needs_ligature_repair("\n".join(p.text for p in pages))
        cleaned = [Page(p.number, normalize(p.text, repair_ligatures=repair)) for p in pages]
        passages = self._passages(pack, document, cleaned)
        # The lecture title is prepended for embedding only, so short slides keep their topic.
        vectors = await self._embedder.documents(
            [f"{document.title}. {p.section}\n{p.text}" for p in passages]
        )
        await self._index.replace_document(pack.id, document.id, passages, vectors)
        logger.info("ingested %s: %d pages, %d chunks", document.id, len(pages), len(passages))
        return IngestReport(document.id, len(pages), len(passages), repair, uri)

    def _passages(self, pack: CoursePack, document: SourceDocument, pages: list[Page]) -> list[Passage]:
        passages = []
        for chunk in chunk_pages(pages):
            digest = hashlib.sha1(f"{document.id}:{chunk.page}:{chunk.text}".encode()).hexdigest()[:12]
            passages.append(
                Passage(
                    chunk_id=f"{pack.id}:{document.id}:{chunk.page}:{digest}",
                    course_id=pack.id,
                    document_id=document.id,
                    document_title=document.title,
                    document_version=document.version,
                    source_url=document.url,
                    page=chunk.page,
                    section=chunk.section,
                    text=chunk.text,
                    concept_ids=tag_concepts(f"{chunk.section}\n{chunk.text}", pack),
                )
            )
        return passages
