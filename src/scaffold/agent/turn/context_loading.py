"""Load everything a tutor turn needs at once: the reads are independent, so they run concurrently."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from scaffold.agent.memory.mastery import decayed, due_for_review
from scaffold.agent.retrieval.hybrid_search import HybridSearch, RetrievalResult
from scaffold.data_access.firestore.knowledge_cards import KnowledgeCardStore
from scaffold.data_access.firestore.learning_records import LearningRecords
from scaffold.shared.observability import Timings
from scaffold.shared.packs import CoursePack, Problem
from scaffold.shared.records import (
    ChatMessage,
    KnowledgeCard,
    MasteryState,
    ProblemAttempts,
    SessionSummary,
    utcnow,
)
from scaffold.shared.scope import Scope


@dataclass
class TurnContext:
    history: list[ChatMessage]
    summary: SessionSummary | None
    mastery: list[MasteryState]
    attempts: ProblemAttempts | None
    cards: list[KnowledgeCard]
    retrieval: RetrievalResult

    def memory_text(self, pack: CoursePack) -> str:
        now = utcnow()
        lines = [f"Last session: {self.summary.text}"] if self.summary and self.summary.text else []
        weak = [s for s in self.mastery if s.attempts and decayed(s, now) < 0.5]
        if weak:
            names = ", ".join(_name(pack, s.concept_id) for s in weak)
            lines.append(f"Still building confidence with: {names}.")
        review = due_for_review(self.mastery, now)
        if review:
            lines.append(f"Due for review: {', '.join(_name(pack, c) for c in review)}.")
        return "\n".join(lines)

    def history_text(self) -> str:
        return "\n".join(f"{m.role.upper()}: {m.text[:400]}" for m in self.history[-6:])


class ContextLoader:
    def __init__(self, learning: LearningRecords, cards: KnowledgeCardStore, search: HybridSearch) -> None:
        self._learning = learning
        self._cards = cards
        self._search = search

    async def load(
        self,
        scope: Scope,
        session_id: str,
        pack: CoursePack,
        query: str,
        problem: Problem | None,
        timings: Timings,
    ) -> TurnContext:
        concept_ids = [problem.concept_id] if problem else []
        with timings.step("context.load"):
            history, summary, mastery, attempts, cards, retrieval = await asyncio.gather(
                self._learning.recent_messages(scope, session_id),
                self._learning.latest_summary(scope),
                self._learning.all_mastery(scope, pack.id),
                self._learning.attempts(scope, problem.id) if problem else _none(),
                self._cards.approved_for(pack.id, concept_ids) if concept_ids else _empty(),
                self._search.search(pack.id, query, timings),
            )
        return TurnContext(history, summary, mastery, attempts, cards, retrieval)


async def _none() -> None:
    return None


async def _empty() -> list[KnowledgeCard]:
    return []


def _name(pack: CoursePack, concept_id: str) -> str:
    concept = pack.concept(concept_id)
    return concept.name if concept else concept_id
