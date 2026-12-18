"""Instructor routes: stuck concepts, knowledge cards, comparisons and the reward model."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from scaffold.presentation.auth.tokens import require
from scaffold.presentation.resources import AppResources, get_resources
from scaffold.shared.exceptions import InvalidTransitionError, NotFoundError
from scaffold.shared.records import CardStatus
from scaffold.shared.scope import Role, Scope

router = APIRouter(prefix="/api/studio")
instructor = require(Role.INSTRUCTOR)


class DraftBody(BaseModel):
    concept_id: str


class DecideBody(BaseModel):
    status: CardStatus
    body: str | None = None
    reason: str = ""


class ComparisonBody(BaseModel):
    prompt: str = Field(min_length=3, max_length=500)
    hint_level: int = Field(default=1, ge=0, le=4)


class RankBody(BaseModel):
    winner: Literal["a", "b"]


@router.get("/overview")
async def overview(
    _: Scope = Depends(instructor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    studio, pack = r.agent.studio, r.agent.pack
    cards = await studio.cards()
    return {
        "concepts": [{"id": c.id, "name": c.name} for c in pack.concepts],
        "stuck": [s.__dict__ for s in await studio.stuck()],
        "cards": [{**c.model_dump(mode="json"), "suggest_retire": retire} for c, retire in cards],
        "comparisons": [c.model_dump(mode="json") for c in await studio.pending_comparisons()],
    }


@router.post("/cards")
async def draft(
    body: DraftBody, scope: Scope = Depends(instructor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    return (await r.agent.studio.draft_card(scope, body.concept_id)).model_dump(mode="json")


@router.post("/cards/{card_id}")
async def decide(
    card_id: str,
    body: DecideBody,
    scope: Scope = Depends(instructor),
    r: AppResources = Depends(get_resources),
) -> dict[str, object]:
    try:
        card = await r.agent.studio.decide_card(scope, card_id, body.status, body.body, body.reason)
    except InvalidTransitionError as exc:
        raise HTTPException(409, str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    return card.model_dump(mode="json")


@router.post("/comparisons")
async def compare(
    body: ComparisonBody, _: Scope = Depends(instructor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    return (await r.agent.studio.new_comparison(body.prompt, body.hint_level)).model_dump(mode="json")


@router.post("/comparisons/{comparison_id}")
async def rank(
    comparison_id: str,
    body: RankBody,
    scope: Scope = Depends(instructor),
    r: AppResources = Depends(get_resources),
) -> dict[str, str]:
    try:
        await r.agent.studio.rank(scope, comparison_id, body.winner)
    except NotFoundError as exc:
        raise HTTPException(404, str(exc)) from exc
    return {"status": "recorded"}


@router.post("/reward-model")
async def train_reward(
    _: Scope = Depends(instructor), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    return await r.agent.studio.train_reward_model()
