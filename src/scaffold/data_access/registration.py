"""Build every data-access object once at startup."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from scaffold.data_access.bigquery.client import Warehouse
from scaffold.data_access.embeddings.client import Embedder
from scaffold.data_access.firestore.audit_log import AuditLog
from scaffold.data_access.firestore.client import build_firestore
from scaffold.data_access.firestore.feedback_store import FeedbackStore
from scaffold.data_access.firestore.knowledge_cards import KnowledgeCardStore
from scaffold.data_access.firestore.learning_records import LearningRecords
from scaffold.data_access.firestore.outreach_store import OutreachStore
from scaffold.data_access.reranking.cross_encoder import Reranker
from scaffold.data_access.storage.client import MaterialStore
from scaffold.data_access.vectors.course_index import CourseIndex
from scaffold.data_access.vectors.schema_index import SchemaIndex
from scaffold.shared.settings import ScaffoldSettings


@dataclass
class DataAccess:
    learning: LearningRecords
    cards: KnowledgeCardStore
    feedback: FeedbackStore
    outreach: OutreachStore
    audit: AuditLog
    warehouse: Warehouse
    materials: MaterialStore
    index: CourseIndex
    schema_index: SchemaIndex
    embedder: Embedder
    reranker: Reranker
    http: httpx.AsyncClient

    async def prepare(self) -> None:
        """Create the dataset, tables, bucket and vector index if they don't exist yet."""
        await self.warehouse.ensure_schema()
        await self.materials.ensure_bucket()
        await self.index.ensure()
        await self.schema_index.ensure()

    async def close(self) -> None:
        await self.http.aclose()


def build_data_access(settings: ScaffoldSettings) -> DataAccess:
    gcp = settings.gcp
    db = build_firestore(gcp.project, gcp.firestore_emulator)
    # One pooled connection set for every outbound HTTP call, reused across requests.
    http = httpx.AsyncClient(timeout=httpx.Timeout(settings.model.timeout_s, connect=5.0))
    return DataAccess(
        learning=LearningRecords(db),
        cards=KnowledgeCardStore(db),
        feedback=FeedbackStore(db),
        outreach=OutreachStore(db),
        audit=AuditLog(db),
        warehouse=Warehouse(gcp.project, gcp.dataset, gcp.bigquery_endpoint, gcp.max_query_bytes),
        materials=MaterialStore(gcp.project, gcp.bucket, gcp.storage_endpoint),
        index=CourseIndex(settings.retrieval.redis_url, settings.embedding.dimensions),
        schema_index=SchemaIndex(settings.retrieval.redis_url, settings.embedding.dimensions),
        embedder=Embedder(settings.embedding.ollama_url, settings.embedding.model, http),
        reranker=Reranker(settings.retrieval.reranker),
        http=http,
    )
