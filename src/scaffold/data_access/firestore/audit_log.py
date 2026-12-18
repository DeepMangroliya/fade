"""Append-only record of approvals, deletions and model promotions."""

from __future__ import annotations

from google.cloud import firestore

from scaffold.shared.records import AuditEvent


class AuditLog:
    def __init__(self, db: firestore.AsyncClient) -> None:
        self._db = db

    async def record(self, event: AuditEvent) -> None:
        await self._db.collection("audit").document().set(event.model_dump())

    async def recent(self, limit: int = 50) -> list[AuditEvent]:
        query = self._db.collection("audit").order_by("at", direction=firestore.Query.DESCENDING).limit(limit)
        return [AuditEvent.model_validate(d.to_dict()) async for d in query.stream()]
