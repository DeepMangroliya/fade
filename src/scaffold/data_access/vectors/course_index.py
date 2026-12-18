"""The course-material index in Redis/Valkey: one HNSW vector field and one BM25 text field per chunk."""

from __future__ import annotations

from typing import Any

import numpy as np
from redis.asyncio import Redis
from redisvl.index import AsyncSearchIndex
from redisvl.query import FilterQuery, TextQuery, VectorQuery
from redisvl.query.filter import Tag

from scaffold.shared.evidence import Passage

INDEX_NAME = "course_chunks"
RETURN_FIELDS = [
    "chunk_id",
    "course_id",
    "document_id",
    "document_title",
    "document_version",
    "source_url",
    "page",
    "section",
    "text",
    "concept_ids",
]


def _schema(dimensions: int) -> dict[str, Any]:
    return {
        "index": {"name": INDEX_NAME, "prefix": "chunk", "storage_type": "hash"},
        "fields": [
            {"name": "chunk_id", "type": "tag"},
            {"name": "course_id", "type": "tag"},
            {"name": "document_id", "type": "tag"},
            {"name": "concept_ids", "type": "tag", "attrs": {"separator": ","}},
            {"name": "document_title", "type": "text"},
            {"name": "section", "type": "text", "attrs": {"weight": 2.0}},
            {"name": "text", "type": "text"},
            {"name": "page", "type": "numeric"},
            {"name": "document_version", "type": "tag"},
            {"name": "source_url", "type": "tag"},
            {
                "name": "embedding",
                "type": "vector",
                "attrs": {
                    "dims": dimensions,
                    "algorithm": "hnsw",
                    "distance_metric": "cosine",
                    "datatype": "float32",
                },
            },
        ],
    }


class CourseIndex:
    def __init__(self, redis_url: str, dimensions: int) -> None:
        self._redis = Redis.from_url(redis_url)
        self._index = AsyncSearchIndex.from_dict(_schema(dimensions), redis_client=self._redis)

    async def ensure(self) -> None:
        if not await self._index.exists():
            await self._index.create()

    async def replace_document(
        self, course_id: str, document_id: str, passages: list[Passage], vectors: list[np.ndarray]
    ) -> None:
        """Swap a document's chunks for a new version; old chunks of that document are removed first."""
        await self._index.drop_by_filter(
            (Tag("course_id") == course_id) & (Tag("document_id") == document_id)
        )
        records = [_to_record(p, v) for p, v in zip(passages, vectors, strict=True)]
        await self._index.load(records, id_field="chunk_id")

    async def by_vector(self, course_id: str, vector: np.ndarray, limit: int) -> list[Passage]:
        query = VectorQuery(
            vector=vector.astype(np.float32).tobytes(),
            vector_field_name="embedding",
            return_fields=RETURN_FIELDS,
            filter_expression=Tag("course_id") == course_id,
            num_results=limit,
        )
        rows = await self._index.query(query)
        return [_to_passage(r, 1.0 - float(r.get("vector_distance", 1.0))) for r in rows]

    async def by_keywords(self, course_id: str, text: str, limit: int) -> list[Passage]:
        query = TextQuery(
            text=text,
            text_field_name={"text": 1.0, "section": 2.0},
            filter_expression=Tag("course_id") == course_id,
            return_fields=RETURN_FIELDS,
            num_results=limit,
        )
        try:
            rows = await self._index.query(query)
        except Exception:
            # A query made only of stopwords or symbols has nothing to match; vector search still runs.
            return []
        return [_to_passage(r, float(r.get("score", 0.0))) for r in rows]

    async def chunks_for_concept(self, course_id: str, concept_id: str, limit: int) -> list[Passage]:
        query = FilterQuery(
            filter_expression=(Tag("course_id") == course_id) & (Tag("concept_ids") == concept_id),
            return_fields=RETURN_FIELDS,
            num_results=limit,
        )
        return [_to_passage(r, 0.0) for r in await self._index.query(query)]

    async def count(self, course_id: str) -> int:
        query = FilterQuery(
            filter_expression=Tag("course_id") == course_id, return_fields=["chunk_id"], num_results=10_000
        )
        return len(await self._index.query(query))


def _to_record(passage: Passage, vector: np.ndarray) -> dict[str, Any]:
    record = passage.model_dump(exclude={"score", "concept_ids"})
    record["concept_ids"] = ",".join(passage.concept_ids)
    record["embedding"] = vector.astype(np.float32).tobytes()
    return record


def _to_passage(row: dict[str, Any], score: float) -> Passage:
    concepts = str(row.get("concept_ids") or "")
    return Passage(
        chunk_id=row["chunk_id"],
        course_id=row["course_id"],
        document_id=row["document_id"],
        document_title=row["document_title"],
        document_version=row["document_version"],
        source_url=row["source_url"],
        page=int(float(row["page"])),
        section=row["section"],
        text=row["text"],
        concept_ids=[c for c in concepts.split(",") if c],
        score=score,
    )
