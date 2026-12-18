"""Hybrid retrieval: vector and BM25 search in parallel, fused by reciprocal rank, then cross-encoder reranked."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from scaffold.data_access.embeddings.client import Embedder
from scaffold.data_access.reranking.cross_encoder import Reranker
from scaffold.data_access.vectors.course_index import CourseIndex
from scaffold.shared.evidence import Passage
from scaffold.shared.observability import Timings
from scaffold.shared.settings import RetrievalCfg


@dataclass
class RetrievalResult:
    passages: list[Passage]
    # True when at least one passage cleared the evidence threshold.
    has_evidence: bool
    timings: Timings = field(default_factory=Timings)


class HybridSearch:
    def __init__(self, index: CourseIndex, embedder: Embedder, reranker: Reranker, cfg: RetrievalCfg) -> None:
        self._index = index
        self._embedder = embedder
        self._reranker = reranker
        self._cfg = cfg

    async def search(self, course_id: str, query: str, timings: Timings | None = None) -> RetrievalResult:
        timings = timings or Timings()
        with timings.step("retrieval.candidates"):
            by_vector, by_keywords = await asyncio.gather(
                self._vector_candidates(course_id, query),
                self._index.by_keywords(course_id, query, self._cfg.candidates),
            )
        fused = reciprocal_rank_fusion(
            [by_vector, by_keywords], self._cfg.rrf_k, weights=[1.0, self._cfg.keyword_weight]
        )[: self._cfg.candidates]
        ranked = await self._rerank(query, fused, timings) if self._cfg.rerank else fused
        top = ranked[: self._cfg.top_k]
        # Evidence is judged on the best vector similarity, a score with a stable meaning across queries.
        best_similarity = max((p.score for p in by_vector[:1]), default=0.0)
        has_evidence = best_similarity >= self._cfg.min_similarity
        return RetrievalResult(top, has_evidence=has_evidence, timings=timings)

    async def _rerank(self, query: str, passages: list[Passage], timings: Timings) -> list[Passage]:
        with timings.step("retrieval.rerank", candidates=len(passages)):
            scores = await self._reranker.scores(query, [f"{p.section}\n{p.text}" for p in passages])
        rescored = (p.model_copy(update={"score": s}) for p, s in zip(passages, scores, strict=True))
        return sorted(rescored, key=lambda p: p.score, reverse=True)

    async def _vector_candidates(self, course_id: str, query: str) -> list[Passage]:
        vector = await self._embedder.query(query)
        return await self._index.by_vector(course_id, vector, self._cfg.candidates)


def rank_fusion_scores(
    rankings: list[list[str]], k: int, weights: list[float] | None = None
) -> dict[str, float]:
    """Score ids by the sum of weight / (k + rank) over the ranked lists they appear in."""
    scores: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights or [1.0] * len(rankings), strict=True):
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + weight / (k + rank)
    return scores


def reciprocal_rank_fusion(
    rankings: list[list[Passage]], k: int, weights: list[float] | None = None
) -> list[Passage]:
    """Merge passage rankings by reciprocal rank, best first, with the fused score on each passage."""
    passages = {p.chunk_id: p for ranking in rankings for p in ranking}
    scores = rank_fusion_scores([[p.chunk_id for p in r] for r in rankings], k, weights)
    order = sorted(scores, key=lambda cid: scores[cid], reverse=True)
    return [passages[cid].model_copy(update={"score": scores[cid]}) for cid in order]
