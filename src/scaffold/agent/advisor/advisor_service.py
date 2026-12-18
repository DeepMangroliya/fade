"""The advisor's tools: train and apply the risk model, list flagged students, answer data questions, draft outreach."""

from __future__ import annotations

import uuid

from pydantic_ai import Agent

from scaffold.agent.advisor.data_questions import DataAnswer, DataQuestions
from scaffold.agent.advisor.outreach import draft_outreach
from scaffold.agent.advisor.risk_model import FEATURES, FLAG_THRESHOLD, RiskModel, train
from scaffold.data_access.bigquery.client import Warehouse
from scaffold.data_access.firestore.audit_log import AuditLog
from scaffold.data_access.firestore.outreach_store import OutreachStore
from scaffold.shared.exceptions import NotAllowedError, NotFoundError
from scaffold.shared.records import AuditEvent, OutreachDraft, OutreachStatus, utcnow
from scaffold.shared.scope import Scope


class Advisor:
    def __init__(
        self,
        *,
        agent: Agent[None, str],
        warehouse: Warehouse,
        questions: DataQuestions,
        outreach: OutreachStore,
        audit: AuditLog,
    ) -> None:
        self._agent = agent
        self._warehouse = warehouse
        self._outreach = outreach
        self._audit = audit
        self._questions = questions
        self.model: RiskModel | None = None

    async def retrain(self) -> dict[str, object]:
        """Train on all weeks, then score each student's latest week into risk_scores."""
        rows = await self._warehouse.query(f"SELECT * FROM {self._warehouse.table('lms_activity')}")
        self.model = train(rows, version=uuid.uuid4().hex[:8])
        latest: dict[str, dict[str, object]] = {}
        for row in rows:
            if row["student_id"] not in latest or int(row["week"]) > int(
                latest[str(row["student_id"])]["week"]
            ):  # type: ignore[call-overload]
                latest[str(row["student_id"])] = row
        current = [r for r in latest.values() if not r["withdrew"]]
        scored = self.model.score(current)  # type: ignore[arg-type]
        await self._warehouse.truncate("risk_scores")
        await self._warehouse.insert(
            "risk_scores",
            [
                {
                    "student_id": r["student_id"],
                    "program_id": r["program_id"],
                    "week": r["week"],
                    "score": round(s, 4),
                    "reasons": "; ".join(reasons),
                    "model_version": self.model.version,
                }
                for r, (s, reasons) in zip(current, scored, strict=True)
            ],
        )
        return {
            "version": self.model.version,
            "auc": self.model.auc,
            "fairness": self.model.fairness,
            "students_scored": len(current),
            "features": FEATURES,
            "rows": len(rows),
        }

    async def flagged(self, scope: Scope, limit: int = 25) -> list[dict[str, object]]:
        sql = f"""SELECT student_id, program_id, week, score, reasons FROM {self._warehouse.table("risk_scores")}
                  WHERE program_id IN UNNEST(@programs) AND score >= {FLAG_THRESHOLD}
                  ORDER BY score DESC LIMIT {int(limit)}"""
        return await self._warehouse.query(sql, {"programs": sorted(scope.program_ids)})

    async def ask(self, scope: Scope, question: str) -> DataAnswer:
        answer = await self._questions.ask(scope, question)
        await self._audit.record(
            AuditEvent(
                actor=scope.user_id,
                role=scope.role.value,
                action="data.query",
                target="warehouse",
                detail=answer.sql[:500],
            )
        )
        return answer

    async def draft(self, scope: Scope, student_id: str) -> OutreachDraft:
        rows = [r for r in await self.flagged(scope, limit=500) if r["student_id"] == student_id]
        if not rows:
            raise NotFoundError(f"flagged student {student_id} in your programs")
        reasons = [x for x in str(rows[0]["reasons"]).split("; ") if x]
        draft = await draft_outreach(self._agent, scope, student_id, str(rows[0]["program_id"]), reasons)
        await self._outreach.save(draft)
        return draft

    async def drafts(self, scope: Scope) -> list[OutreachDraft]:
        return await self._outreach.list_for(scope)

    async def decide(self, scope: Scope, draft_id: str, approve: bool, message: str | None) -> OutreachDraft:
        draft = await self._outreach.get(scope, draft_id)
        if draft is None:
            raise NotFoundError(f"draft {draft_id}")
        if draft.status != OutreachStatus.DRAFT:
            raise NotAllowedError("this draft was already decided")
        status = OutreachStatus.APPROVED if approve else OutreachStatus.DISCARDED
        updated = draft.model_copy(
            update={"status": status, "message": message or draft.message, "decided_at": utcnow()}
        )
        await self._outreach.save(updated)
        await self._audit.record(
            AuditEvent(
                actor=scope.user_id,
                role=scope.role.value,
                action=f"outreach.{status.value}",
                target=draft.student_id,
            )
        )
        return updated
