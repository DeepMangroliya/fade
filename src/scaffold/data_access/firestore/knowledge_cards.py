"""Knowledge cards per course with an append-only history of every decision."""

from __future__ import annotations

from google.cloud import firestore

from scaffold.shared.records import CardEvent, CardStatus, KnowledgeCard


class KnowledgeCardStore:
    def __init__(self, db: firestore.AsyncClient) -> None:
        self._db = db

    def _cards(self, course_id: str) -> firestore.AsyncCollectionReference:
        return self._db.collection("courses").document(course_id).collection("cards")

    async def get(self, course_id: str, card_id: str) -> KnowledgeCard | None:
        doc = await self._cards(course_id).document(card_id).get()
        return KnowledgeCard.model_validate(doc.to_dict()) if doc.exists else None

    async def by_status(self, course_id: str, status: CardStatus | None = None) -> list[KnowledgeCard]:
        query: firestore.AsyncQuery | firestore.AsyncCollectionReference = self._cards(course_id)
        if status is not None:
            query = query.where(filter=firestore.FieldFilter("status", "==", status.value))
        return [KnowledgeCard.model_validate(d.to_dict()) async for d in query.stream()]

    async def approved_for(self, course_id: str, concept_ids: list[str]) -> list[KnowledgeCard]:
        if not concept_ids:
            return []
        query = (
            self._cards(course_id)
            .where(filter=firestore.FieldFilter("status", "==", CardStatus.APPROVED.value))
            .where(filter=firestore.FieldFilter("concept_id", "in", concept_ids[:10]))
        )
        return [KnowledgeCard.model_validate(d.to_dict()) async for d in query.stream()]

    async def save(self, card: KnowledgeCard, event: CardEvent) -> None:
        """Write the card and its history event together."""
        ref = self._cards(card.course_id).document(card.id)
        batch = self._db.batch()
        batch.set(ref, card.model_dump())
        batch.set(ref.collection("events").document(), event.model_dump())
        await batch.commit()

    async def history(self, course_id: str, card_id: str) -> list[CardEvent]:
        query = self._cards(course_id).document(card_id).collection("events").order_by("at")
        return [CardEvent.model_validate(d.to_dict()) async for d in query.stream()]

    async def record_outcome(self, course_id: str, card_id: str, *, shown: int, solved_after: int) -> None:
        await (
            self._cards(course_id)
            .document(card_id)
            .update({"shown": firestore.Increment(shown), "solved_after": firestore.Increment(solved_after)})
        )
