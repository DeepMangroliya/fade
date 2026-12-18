"""Draft a supportive check-in message for an advisor to edit and approve; nothing is ever sent automatically."""

from __future__ import annotations

import uuid

from pydantic_ai import Agent

from scaffold.shared.records import OutreachDraft
from scaffold.shared.scope import Scope

INSTRUCTIONS = """Write a short, warm check-in message (4 sentences max) from a college academic advisor to a student.
Mention the observed patterns gently as things you noticed, never as a judgement or a prediction.
Offer one concrete resource (tutoring, office hours, or a meeting). Do not mention risk scores or models."""


async def draft_outreach(
    agent: Agent[None, str], scope: Scope, student_id: str, program_id: str, reasons: list[str]
) -> OutreachDraft:
    noticed = ", ".join(reasons) or "a change in course activity"
    result = await agent.run(f"{INSTRUCTIONS}\n\nAdvisor: {scope.display_name}\nNoticed: {noticed}")
    return OutreachDraft(
        id=uuid.uuid4().hex[:12],
        advisor_id=scope.user_id,
        student_id=student_id,
        program_id=program_id,
        message=result.output.strip(),
        reasons=reasons,
    )
