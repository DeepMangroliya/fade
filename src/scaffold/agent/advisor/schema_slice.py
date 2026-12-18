"""Pick the few warehouse tables a data question needs and render them for the SQL prompt.

The model sees only that slice, so the prompt stays small as the warehouse grows and the model is not tempted by unrelated tables.
"""

from __future__ import annotations

import asyncio
import itertools
from dataclasses import dataclass

from scaffold.agent.retrieval.hybrid_search import rank_fusion_scores
from scaffold.data_access.bigquery.catalog import TABLE_DOCS, TableDoc, schema_cards
from scaffold.data_access.embeddings.client import Embedder
from scaffold.data_access.vectors.schema_index import SchemaIndex, ScoredCard
from scaffold.shared.observability import Timings

CANDIDATES = 24
RRF_K = 60
# Keyword matches on exact column names ("late_days") matter more here than on slides.
KEYWORD_WEIGHT = 0.5
MAX_SEEDS = 3
MAX_TABLES = 4
# A table joins the slice as a seed only if it scores at least this share of the best table.
SEED_SHARE = 0.45


@dataclass(frozen=True)
class SchemaSlice:
    tables: tuple[str, ...]
    text: str
    # Fused retrieval score per table, for the UI and the evaluation.
    table_scores: dict[str, float]


class SchemaSlicer:
    def __init__(self, index: SchemaIndex, embedder: Embedder) -> None:
        self._index = index
        self._embedder = embedder

    async def prepare(self) -> None:
        """Index the catalog's cards when they differ from what is stored."""
        cards = schema_cards()
        if await self._index.card_ids() == {c.card_id for c in cards}:
            return
        vectors = await self._embedder.documents([c.text for c in cards])
        await self._index.replace(cards, vectors)

    async def select(self, question: str, timings: Timings | None = None) -> SchemaSlice:
        timings = timings or Timings()
        with timings.step("schema.search"):
            by_vector, by_keywords = await asyncio.gather(
                self._vector_cards(question), self._index.by_keywords(question, CANDIDATES)
            )
        scores = table_scores(by_vector, by_keywords)
        tables = expand_with_bridges(seed_tables(scores))
        return SchemaSlice(tables, render_slice(tables), {t: round(scores.get(t, 0.0), 4) for t in tables})

    async def _vector_cards(self, question: str) -> list[ScoredCard]:
        return await self._index.by_vector(await self._embedder.query(question), CANDIDATES)


def table_scores(by_vector: list[ScoredCard], by_keywords: list[ScoredCard]) -> dict[str, float]:
    """Fuse the two card rankings, then credit each table with the sum of its cards' scores."""
    cards = {s.card.card_id: s.card for s in [*by_vector, *by_keywords]}
    fused = rank_fusion_scores(
        [[s.card.card_id for s in by_vector], [s.card.card_id for s in by_keywords]],
        RRF_K,
        [1.0, KEYWORD_WEIGHT],
    )
    totals: dict[str, float] = {}
    for card_id, score in fused.items():
        table = cards[card_id].table_name
        totals[table] = totals.get(table, 0.0) + score
    return totals


def seed_tables(scores: dict[str, float]) -> list[str]:
    ranked = sorted(scores, key=lambda t: scores[t], reverse=True)
    if not ranked:
        return []
    floor = scores[ranked[0]] * SEED_SHARE
    return [t for t in ranked[:MAX_SEEDS] if scores[t] >= floor]


def expand_with_bridges(seeds: list[str]) -> tuple[str, ...]:
    """Add a linking table when two chosen tables cannot join directly, so the model never invents a join."""
    tables = list(seeds)
    for a, b in itertools.combinations(seeds, 2):
        if len(tables) >= MAX_TABLES or _joinable(a, b):
            continue
        bridge = next(
            (t for t in TABLE_DOCS if t not in tables and _joinable(a, t) and _joinable(t, b)), None
        )
        if bridge and TABLE_DOCS[bridge].advisor_visible:
            tables.append(bridge)
    return tuple(tables)


def _joinable(a: str, b: str) -> bool:
    return bool(join_columns(TABLE_DOCS[a], TABLE_DOCS[b]))


def join_columns(a: TableDoc, b: TableDoc) -> list[str]:
    """Columns that link two tables: a declared join either way, or a shared student or course id."""
    declared = [c for c, target in a.joins.items() if target.startswith(f"{b.name}.")]
    declared += [c for c, target in b.joins.items() if target.startswith(f"{a.name}.")]
    shared = {"student_id", "course_id"} & {c.name for c in a.columns} & {c.name for c in b.columns}
    return sorted(set(declared) | shared)


def render_slice(tables: tuple[str, ...]) -> str:
    """The slice as the model reads it: each table with typed, described columns, then the joins."""
    blocks = []
    for name in tables:
        doc = TABLE_DOCS[name]
        columns = "\n".join(f"  {c.name} {c.type}  -- {c.description}" for c in doc.columns)
        blocks.append(f"TABLE {name}  -- {doc.description}\n{columns}")
    joins = [
        f"{a}.{col} = {b}.{col}"
        for a, b in itertools.combinations(tables, 2)
        for col in join_columns(TABLE_DOCS[a], TABLE_DOCS[b])
    ]
    if joins:
        blocks.append("JOINS:\n" + "\n".join(f"  {j}" for j in joins))
    return "\n\n".join(blocks)
