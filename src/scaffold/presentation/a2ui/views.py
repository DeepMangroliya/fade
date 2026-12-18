"""Server-built A2UI views: the UI is decided here from facts, never written by the model."""

from __future__ import annotations

from typing import Any

from scaffold.agent.pedagogy.hint_policy import HelpDecision
from scaffold.agent.turn.tutor_events import Grounded, PracticeGraded
from scaffold.presentation.a2ui.validation import VERSION, validate_messages
from scaffold.shared.packs import Problem

Component = dict[str, Any]
LEVEL_NAMES = ["Clarify", "Nudge", "Point", "Analogy", "Worked"]


def surface(surface_id: str, components: list[Component]) -> list[dict[str, Any]]:
    """Wrap components into a validated create-and-fill message pair for one surface."""
    messages = [
        {"version": VERSION, "createSurface": {"surfaceId": surface_id, "catalogId": "scaffold-ui@1"}},
        {
            "version": VERSION,
            "updateComponents": {
                "surfaceId": surface_id,
                "root": components[0]["id"],
                "components": components,
            },
        },
    ]
    validate_messages(messages)
    return messages


def help_level_view(decision: HelpDecision) -> list[Component]:
    tone = "warning" if decision.assessment_mode else "info"
    return [
        {"id": "root", "component": "Card", "child": "col", "tone": tone},
        {"id": "col", "component": "Column", "children": ["steps", "why"], "gap": "sm"},
        {
            "id": "steps",
            "component": "Steps",
            "total": 5,
            "current": int(decision.level),
            "labels": LEVEL_NAMES,
        },
        {"id": "why", "component": "Text", "text": decision.reason, "variant": "caption"},
    ]


def citations_view(grounded: Grounded) -> list[Component]:
    cites = [
        {
            "id": f"c{c.marker}",
            "component": "Citation",
            "index": c.marker,
            "title": c.document_title,
            "page": c.page,
            "snippet": c.snippet,
            "url": c.source_url,
            "supported": c.supported,
        }
        for c in grounded.citations
    ]
    return [{"id": "root", "component": "Column", "children": [c["id"] for c in cites], "gap": "sm"}, *cites]


def practice_result_view(result: PracticeGraded) -> list[Component]:
    text = "Correct!" if result.correct else "Not quite. Here's a hint."
    return [
        {
            "id": "root",
            "component": "Card",
            "child": "col",
            "tone": "success" if result.correct else "danger",
        },
        {"id": "col", "component": "Column", "children": ["verdict", "mastery"], "gap": "sm"},
        {"id": "verdict", "component": "Text", "text": text, "variant": "title"},
        {
            "id": "mastery",
            "component": "Progress",
            "value": result.mastery,
            "label": f"{result.concept_name} mastery",
        },
    ]


def problem_view(problem: Problem, concept_name: str, mastery: float) -> list[Component]:
    context = {"problem_id": problem.id}
    return [
        {"id": "root", "component": "Card", "child": "col"},
        {
            "id": "col",
            "component": "Column",
            "children": ["head", "prompt", "answer", "buttons"],
            "gap": "md",
        },
        {"id": "head", "component": "Row", "children": ["concept", "progress"], "align": "between"},
        {"id": "concept", "component": "Badge", "text": concept_name, "tone": "info"},
        {"id": "progress", "component": "Progress", "value": mastery, "label": "mastery"},
        {"id": "prompt", "component": "Text", "text": problem.prompt, "variant": "body"},
        {
            "id": "answer",
            "component": "TextField",
            "label": "Your answer",
            "placeholder": "Type your answer",
            "action": {"event": {"name": "practice.answer", "context": context}},
        },
        {"id": "buttons", "component": "Row", "children": ["hint"], "align": "end"},
        {
            "id": "hint",
            "component": "Button",
            "label": "I'm stuck",
            "variant": "secondary",
            "action": {"event": {"name": "practice.help", "context": context}},
        },
    ]
