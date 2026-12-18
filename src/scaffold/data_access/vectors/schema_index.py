"""The warehouse schema index in Redis/Valkey: one card per table and per column, searchable by vector and BM25."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from redis.asyncio import Redis
from redisvl.index import AsyncSearchIndex
from redisvl.query import FilterQuery, TextQuery, VectorQuery

INDEX_NAME = "schema_cards"
_FIELDS = ["card_id", "table_name", "column_name", "text"]


@dataclass(frozen=True)
class SchemaCard:
    card_id: str
    table_name: str
    # Empty for a table card.
    column_name: str
    text: str


@dataclass(frozen=True)
class ScoredCard:
    card: SchemaCard
    score: float


def _schema(dimensions: int) -> dict[str, Any]:
    return {
        "index": {"name": INDEX_NAME, "prefix": "schema", "storage_type": "hash"},
        "fields": [
            {"name": "card_id", "type": "tag"},
            {"name": "table_name", "type": "tag"},
            {"name": "column_name", "type": "tag"},
            {"name": "text", "type": "text"},
            {
                "name": "embedding",
                "type": "vector",
                "attrs": {
                    "dims": dimensions,
                    "algorithm": "flat",
                    "distance_metric": "cosine",
                    "datatype": "float32",
                },
            },
        ],
    }


class SchemaIndex:
    def __init__(self, redis_url: str, dimensions: int) -> None:
        self._index = AsyncSearchIndex.from_dict(_schema(dimensions), redis_client=Redis.from_url(redis_url))

    async def ensure(self) -> None:
        if not await self._index.exists():
            await self._index.create()

    async def card_ids(self) -> set[str]:
        rows = await self._index.query(FilterQuery(return_fields=["card_id"], num_results=10_000))
        return {r["card_id"] for r in rows}

    async def replace(self, cards: list[SchemaCard], vectors: list[np.ndarray]) -> None:
        """Replace every card, so a renamed or removed column never lingers in search."""
        await self._index.clear()
        records = [
            {
                "card_id": c.card_id,
                "table_name": c.table_name,
                "column_name": c.column_name,
                "text": c.text,
                "embedding": v.astype(np.float32).tobytes(),
            }
            for c, v in zip(cards, vectors, strict=True)
        ]
        await self._index.load(records, id_field="card_id")

    async def by_vector(self, vector: np.ndarray, limit: int) -> list[ScoredCard]:
        query = VectorQuery(
            vector=vector.astype(np.float32).tobytes(),
            vector_field_name="embedding",
            return_fields=_FIELDS,
            num_results=limit,
        )
        return [
            _scored(r, 1.0 - float(r.get("vector_distance", 1.0))) for r in await self._index.query(query)
        ]

    async def by_keywords(self, text: str, limit: int) -> list[ScoredCard]:
        query = TextQuery(text=text, text_field_name="text", return_fields=_FIELDS, num_results=limit)
        try:
            rows = await self._index.query(query)
        except Exception:
            # A question made only of stopwords has nothing to match; vector search still runs.
            return []
        return [_scored(r, float(r.get("score", 0.0))) for r in rows]


def _scored(row: dict[str, Any], score: float) -> ScoredCard:
    card = SchemaCard(row["card_id"], row["table_name"], str(row.get("column_name") or ""), row["text"])
    return ScoredCard(card, score)
