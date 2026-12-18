"""A student's sessions, messages, summaries, mastery and problem attempts; always scoped to that student."""

from __future__ import annotations

from collections.abc import Callable

from google.cloud import firestore

from scaffold.shared.records import ChatMessage, MasteryState, ProblemAttempts, SessionSummary
from scaffold.shared.scope import Scope

# Turns of recent history loaded each turn; older context comes from session summaries.
RECENT_MESSAGES = 8


class LearningRecords:
    """Reads and writes under ``students/{scope.user_id}``; a student can never address another's data."""

    def __init__(self, db: firestore.AsyncClient) -> None:
        self._db = db

    def _student(self, scope: Scope) -> firestore.AsyncDocumentReference:
        return self._db.collection("students").document(scope.user_id)

    def _session(self, scope: Scope, session_id: str) -> firestore.AsyncDocumentReference:
        return self._student(scope).collection("sessions").document(session_id)

    async def recent_messages(self, scope: Scope, session_id: str) -> list[ChatMessage]:
        query = (
            self._session(scope, session_id)
            .collection("messages")
            .order_by("at", direction=firestore.Query.DESCENDING)
            .limit(RECENT_MESSAGES)
        )
        docs = [ChatMessage.model_validate(d.to_dict()) async for d in query.stream()]
        return list(reversed(docs))

    async def append_messages(
        self, scope: Scope, session_id: str, course_id: str, messages: list[ChatMessage]
    ) -> None:
        batch = self._db.batch()
        session = self._session(scope, session_id)
        batch.set(session, {"course_id": course_id, "updated_at": messages[-1].at}, merge=True)
        for message in messages:
            batch.set(session.collection("messages").document(), message.model_dump())
        await batch.commit()

    async def latest_summary(self, scope: Scope) -> SessionSummary | None:
        query = (
            self._student(scope)
            .collection("summaries")
            .order_by("at", direction=firestore.Query.DESCENDING)
            .limit(1)
        )
        async for doc in query.stream():
            return SessionSummary.model_validate(doc.to_dict())
        return None

    async def save_summary(self, scope: Scope, summary: SessionSummary) -> None:
        await (
            self._student(scope)
            .collection("summaries")
            .document(summary.session_id)
            .set(summary.model_dump())
        )

    async def mastery(self, scope: Scope, course_id: str, concept_ids: list[str]) -> dict[str, MasteryState]:
        refs = [self._mastery_ref(scope, course_id, c) for c in concept_ids]
        states: dict[str, MasteryState] = {c: MasteryState(concept_id=c) for c in concept_ids}
        async for doc in self._db.get_all(refs):
            if doc.exists:
                state = MasteryState.model_validate(doc.to_dict())
                states[state.concept_id] = state
        return states

    async def update_mastery(
        self,
        scope: Scope,
        course_id: str,
        concept_id: str,
        change: Callable[[MasteryState], MasteryState],
    ) -> MasteryState:
        """Apply ``change`` in a transaction so two quick answers can't overwrite each other."""
        ref = self._mastery_ref(scope, course_id, concept_id)

        @firestore.async_transactional
        async def run(transaction: firestore.AsyncTransaction) -> MasteryState:
            doc = await ref.get(transaction=transaction)
            current = (
                MasteryState.model_validate(doc.to_dict())
                if doc.exists
                else MasteryState(concept_id=concept_id)
            )
            updated = change(current)
            transaction.set(ref, updated.model_dump())
            return updated

        return await run(self._db.transaction())

    async def all_mastery(self, scope: Scope, course_id: str) -> list[MasteryState]:
        prefix = f"{course_id}__"
        docs = self._student(scope).collection("mastery").stream()
        return [MasteryState.model_validate(d.to_dict()) async for d in docs if d.id.startswith(prefix)]

    async def attempts(self, scope: Scope, problem_id: str) -> ProblemAttempts:
        doc = await self._student(scope).collection("attempts").document(problem_id).get()
        return (
            ProblemAttempts.model_validate(doc.to_dict())
            if doc.exists
            else ProblemAttempts(problem_id=problem_id)
        )

    async def save_attempts(self, scope: Scope, attempts: ProblemAttempts) -> None:
        await (
            self._student(scope)
            .collection("attempts")
            .document(attempts.problem_id)
            .set(attempts.model_dump())
        )

    async def forget(self, scope: Scope) -> int:
        """Delete everything stored about the student; returns how many documents went."""
        deleted = 0
        for name in ("summaries", "mastery", "attempts"):
            async for doc in self._student(scope).collection(name).stream():
                await doc.reference.delete()
                deleted += 1
        async for session in self._student(scope).collection("sessions").stream():
            async for message in session.reference.collection("messages").stream():
                await message.reference.delete()
                deleted += 1
            await session.reference.delete()
            deleted += 1
        return deleted

    def _mastery_ref(self, scope: Scope, course_id: str, concept_id: str) -> firestore.AsyncDocumentReference:
        # One document per student-concept keeps writes off a single hot document.
        return self._student(scope).collection("mastery").document(f"{course_id}__{concept_id}")
