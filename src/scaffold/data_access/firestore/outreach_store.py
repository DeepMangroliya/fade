"""Advisor outreach drafts; only the advisor who drafted one can see or decide it."""

from __future__ import annotations

from google.cloud import firestore

from scaffold.shared.records import OutreachDraft
from scaffold.shared.scope import Scope


class OutreachStore:
    def __init__(self, db: firestore.AsyncClient) -> None:
        self._db = db

    async def save(self, draft: OutreachDraft) -> None:
        await self._db.collection("outreach").document(draft.id).set(draft.model_dump())

    async def get(self, scope: Scope, draft_id: str) -> OutreachDraft | None:
        doc = await self._db.collection("outreach").document(draft_id).get()
        if not doc.exists:
            return None
        draft = OutreachDraft.model_validate(doc.to_dict())
        return draft if draft.advisor_id == scope.user_id else None

    async def list_for(self, scope: Scope) -> list[OutreachDraft]:
        query = self._db.collection("outreach").where(
            filter=firestore.FieldFilter("advisor_id", "==", scope.user_id)
        )
        return [OutreachDraft.model_validate(d.to_dict()) async for d in query.stream()]
