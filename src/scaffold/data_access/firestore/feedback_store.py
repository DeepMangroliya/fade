"""Pending reply comparisons and the preference pairs instructors produce."""

from __future__ import annotations

from google.cloud import firestore

from scaffold.shared.records import Comparison, PreferencePair


class FeedbackStore:
    def __init__(self, db: firestore.AsyncClient) -> None:
        self._db = db

    async def add_comparison(self, comparison: Comparison) -> None:
        await self._db.collection("comparisons").document(comparison.id).set(comparison.model_dump())

    async def pending_comparisons(self, course_id: str) -> list[Comparison]:
        query = (
            self._db.collection("comparisons")
            .where(filter=firestore.FieldFilter("course_id", "==", course_id))
            .where(filter=firestore.FieldFilter("decided", "==", False))
        )
        return [Comparison.model_validate(d.to_dict()) async for d in query.stream()]

    async def get_comparison(self, comparison_id: str) -> Comparison | None:
        doc = await self._db.collection("comparisons").document(comparison_id).get()
        return Comparison.model_validate(doc.to_dict()) if doc.exists else None

    async def decide(self, comparison_id: str, pair: PreferencePair) -> None:
        batch = self._db.batch()
        batch.update(self._db.collection("comparisons").document(comparison_id), {"decided": True})
        batch.set(self._db.collection("preference_pairs").document(pair.id), pair.model_dump())
        await batch.commit()

    async def add_pair(self, pair: PreferencePair) -> None:
        await self._db.collection("preference_pairs").document(pair.id).set(pair.model_dump())

    async def pairs(self, course_id: str) -> list[PreferencePair]:
        query = self._db.collection("preference_pairs").where(
            filter=firestore.FieldFilter("course_id", "==", course_id)
        )
        return [PreferencePair.model_validate(d.to_dict()) async for d in query.stream()]
