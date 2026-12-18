"""The instructor's studio: stuck concepts, card drafting and approval, rankings, and the gated reward model."""

from __future__ import annotations

import uuid
from dataclasses import asdict

from scaffold.agent.feedback.comparisons import ComparisonMaker, edit_to_pair, ranking_to_pair
from scaffold.agent.feedback.reward_model import GateResult, RewardModel, evaluate_gate, train
from scaffold.agent.feedback.synthetic_pairs import synthetic_pairs
from scaffold.agent.knowledge.card_drafter import CardDrafter
from scaffold.agent.knowledge.lifecycle import needs_retirement, transition
from scaffold.agent.knowledge.stuck_concepts import StuckConcept, stuck_concepts
from scaffold.agent.pedagogy.hint_policy import HintLevel
from scaffold.data_access.bigquery.client import Warehouse
from scaffold.data_access.firestore.audit_log import AuditLog
from scaffold.data_access.firestore.feedback_store import FeedbackStore
from scaffold.data_access.firestore.knowledge_cards import KnowledgeCardStore
from scaffold.shared.exceptions import NotFoundError
from scaffold.shared.packs import CoursePack
from scaffold.shared.records import (
    AuditEvent,
    CardEvent,
    CardStatus,
    Comparison,
    KnowledgeCard,
    PairSource,
    utcnow,
)
from scaffold.shared.scope import Scope

SYNTHETIC_BOOTSTRAP = 40


class Studio:
    def __init__(
        self,
        *,
        pack: CoursePack,
        cards: KnowledgeCardStore,
        feedback: FeedbackStore,
        audit: AuditLog,
        warehouse: Warehouse,
        drafter: CardDrafter,
        comparisons: ComparisonMaker,
    ) -> None:
        self._pack = pack
        self._cards = cards
        self._feedback = feedback
        self._audit = audit
        self._warehouse = warehouse
        self._drafter = drafter
        self._comparisons = comparisons
        self.reward_model: RewardModel | None = None

    async def stuck(self) -> list[StuckConcept]:
        return await stuck_concepts(self._warehouse, self._pack.id)

    async def draft_card(self, scope: Scope, concept_id: str) -> KnowledgeCard:
        card = await self._drafter.draft(self._pack, concept_id)
        await self._cards.save(
            card, CardEvent(card_id=card.id, action="drafted", actor="scaffold", after=card.body)
        )
        return card

    async def cards(self) -> list[tuple[KnowledgeCard, bool]]:
        return [(c, needs_retirement(c)) for c in await self._cards.by_status(self._pack.id)]

    async def decide_card(
        self, scope: Scope, card_id: str, to: CardStatus, body: str | None, reason: str
    ) -> KnowledgeCard:
        card = await self._cards.get(self._pack.id, card_id)
        if card is None:
            raise NotFoundError(f"card {card_id}")
        updated = transition(card, to, scope.user_id, body)
        event = CardEvent(
            card_id=card.id,
            action=to.value,
            actor=scope.user_id,
            reason=reason,
            before=card.body,
            after=updated.body,
        )
        await self._cards.save(updated, event)
        if updated.body != card.draft_body and to == CardStatus.APPROVED:
            concept = self._pack.concept(card.concept_id)
            await self._feedback.add_pair(
                edit_to_pair(
                    self._pack.id,
                    concept.name if concept else card.concept_id,
                    card.draft_body,
                    updated.body,
                    scope.user_id,
                )
            )
        await self._audit.record(
            AuditEvent(
                actor=scope.user_id,
                role=scope.role.value,
                action=f"card.{to.value}",
                target=card.id,
                detail=reason,
            )
        )
        return updated

    async def new_comparison(self, prompt: str, level: int) -> Comparison:
        comparison = await self._comparisons.make(self._pack.id, prompt, HintLevel(level))
        await self._feedback.add_comparison(comparison)
        return comparison

    async def pending_comparisons(self) -> list[Comparison]:
        return await self._feedback.pending_comparisons(self._pack.id)

    async def rank(self, scope: Scope, comparison_id: str, winner: str) -> None:
        comparison = await self._feedback.get_comparison(comparison_id)
        if comparison is None or comparison.decided:
            raise NotFoundError(f"open comparison {comparison_id}")
        await self._feedback.decide(comparison_id, ranking_to_pair(comparison, winner, scope.user_id))

    async def train_reward_model(self) -> dict[str, object]:
        """Train on synthetic bootstrap plus every other real pair; hold out every third real pair for the gate."""
        real = [p for p in await self._feedback.pairs(self._pack.id) if p.source != PairSource.SYNTHETIC]
        held_out = real[::3]
        training = synthetic_pairs(self._pack.id, SYNTHETIC_BOOTSTRAP) + [
            p for p in real if p not in held_out
        ]
        candidate = train(training, version=uuid.uuid4().hex[:8])
        gate: GateResult = evaluate_gate(candidate, self.reward_model, held_out)
        if gate.passed or self.reward_model is None:
            self.reward_model = candidate
        await self._record_gate(candidate, gate)
        return {
            "version": candidate.version,
            "weights": candidate.explain(),
            "promoted": self.reward_model is candidate,
            "real_pairs": len(real),
            "synthetic_pairs": SYNTHETIC_BOOTSTRAP,
            **asdict(gate),
        }

    async def _record_gate(self, candidate: RewardModel, gate: GateResult) -> None:
        stamp = utcnow().isoformat()
        rows = [
            {
                "run_id": f"rm-{candidate.version}",
                "suite": "reward_model",
                "metric": name,
                "value": float(value),
                "candidate": candidate.version,
                "at": stamp,
            }
            for name, value in (
                ("pair_accuracy", gate.candidate_accuracy),
                ("baseline_accuracy", gate.baseline_accuracy),
                ("held_out", gate.held_out),
                ("passed", gate.passed),
            )
        ]
        await self._warehouse.insert("eval_runs", rows)
