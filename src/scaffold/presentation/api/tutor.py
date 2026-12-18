"""Tutor routes: the streaming chat turn, the practice list, and forgetting a student's data."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from scaffold.agent.memory.mastery import decayed
from scaffold.agent.turn.tutor_turn import TutorRequest
from scaffold.presentation.a2ui import views
from scaffold.presentation.auth.tokens import require
from scaffold.presentation.resources import AppResources, get_resources
from scaffold.presentation.streaming.tutor_stream import tutor_sse
from scaffold.shared.records import utcnow
from scaffold.shared.scope import Role, Scope

router = APIRouter(prefix="/api/tutor")
student = require(Role.STUDENT)


class TurnBody(BaseModel):
    thread_id: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=4000)
    problem_id: str | None = None
    mode: Literal["ask", "answer"] = "ask"


@router.post("/turn")
async def turn(
    body: TurnBody, scope: Scope = Depends(student), r: AppResources = Depends(get_resources)
) -> StreamingResponse:
    request = TutorRequest(scope, body.thread_id, body.message, body.problem_id, body.mode)
    events = r.agent.tutor.run(request)
    return StreamingResponse(
        tutor_sse(events, body.thread_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/practice")
async def practice(
    scope: Scope = Depends(student), r: AppResources = Depends(get_resources)
) -> dict[str, object]:
    pack = r.agent.pack
    mastery = {m.concept_id: decayed(m, utcnow()) for m in await r.data.learning.all_mastery(scope, pack.id)}
    items = []
    for problem in pack.problems:
        concept = pack.concept(problem.concept_id)
        name = concept.name if concept else problem.concept_id
        level = round(mastery.get(problem.concept_id, 0.2), 3)
        items.append(
            {
                "problem_id": problem.id,
                "concept": name,
                "mastery": level,
                "a2ui": views.surface(f"problem-{problem.id}", views.problem_view(problem, name, level)),
            }
        )
    return {"course": pack.title, "problems": items}


@router.delete("/my-data")
async def forget(scope: Scope = Depends(student), r: AppResources = Depends(get_resources)) -> dict[str, int]:
    return {"deleted": await r.data.learning.forget(scope)}
