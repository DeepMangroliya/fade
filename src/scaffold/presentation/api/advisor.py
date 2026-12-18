"""Advisor routes: risk model, flagged students, data questions and outreach approval."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from scaffold.presentation.a2ui import views
from scaffold.presentation.auth.tokens import require
from scaffold.presentation.resources import AppResources, get_resources
from scaffold.shared.exceptions import BackendError, NotAllowedError, NotFoundError, SqlPolicyError
from scaffold.shared.scope import Role, Scope

router = APIRouter(prefix="/api/advisor")
advisor = require(Role.ADVISOR)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Decision(BaseModel):
    approve: bool
    message: str | None = Field(default=None, max_length=2000)


@router.post("/model")
async def retrain(_: Scope = Depends(advisor), r: AppResources = Depends(get_resources)) -> dict[str, object]:
    return await r.agent.advisor.retrain()


@router.get("/flagged")
async def flagged(
    scope: Scope = Depends(advisor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    return {
        "students": await r.agent.advisor.flagged(scope),
        "model": r.agent.advisor.model.version if r.agent.advisor.model else None,
    }


@router.post("/ask")
async def ask(
    body: Question, scope: Scope = Depends(advisor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    try:
        answer = await r.agent.advisor.ask(scope, body.question)
    except (SqlPolicyError, BackendError) as exc:
        raise HTTPException(422, str(exc)) from exc
    table = [{"id": "root", "component": "Table", "columns": answer.columns, "rows": answer.rows}]
    return {**asdict(answer), "a2ui": views.surface("data-answer", table)}


@router.post("/outreach/{student_id}")
async def draft(
    student_id: str, scope: Scope = Depends(advisor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    try:
        return (await r.agent.advisor.draft(scope, student_id)).model_dump(mode="json")
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/outreach")
async def drafts(
    scope: Scope = Depends(advisor), r: AppResources = Depends(get_resources)
) -> list[dict[str, object]]:
    return [d.model_dump(mode="json") for d in await r.agent.advisor.drafts(scope)]


@router.post("/outreach/drafts/{draft_id}")
async def decide(
    draft_id: str, body: Decision, scope: Scope = Depends(advisor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    try:
        return (await r.agent.advisor.decide(scope, draft_id, body.approve, body.message)).model_dump(
            mode="json"
        )
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    except NotAllowedError as exc:
        raise HTTPException(409, str(exc)) from exc
