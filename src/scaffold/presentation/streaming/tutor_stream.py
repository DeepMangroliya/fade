"""Turn tutor events into AG-UI server-sent events; views travel as A2UI messages inside CUSTOM events."""

from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator

from ag_ui.core import (
    BaseEvent,
    CustomEvent,
    EventType,
    RunErrorEvent,
    RunFinishedEvent,
    RunStartedEvent,
    TextMessageContentEvent,
    TextMessageEndEvent,
    TextMessageStartEvent,
)
from ag_ui.encoder import EventEncoder

from scaffold.agent.turn.tutor_events import (
    Blocked,
    Grounded,
    HelpChosen,
    PracticeGraded,
    TextDelta,
    TurnDone,
    TutorEvent,
)
from scaffold.presentation.a2ui import views

logger = logging.getLogger(__name__)
A2UI_EVENT = "a2ui.operations"
# Proxies buffer small SSE writes; padding the first event flushes them so the student sees progress at once.
FLUSH_PADDING = ":" + " " * 2048 + "\n\n"


def _a2ui(surface_id: str, components: list[dict]) -> CustomEvent:  # type: ignore[type-arg]
    return CustomEvent(type=EventType.CUSTOM, name=A2UI_EVENT, value=views.surface(surface_id, components))


async def tutor_sse(events: AsyncIterator[TutorEvent], thread_id: str) -> AsyncIterator[str]:
    encoder = EventEncoder()
    run_id = uuid.uuid4().hex
    message_id = uuid.uuid4().hex
    started = False
    yield FLUSH_PADDING
    yield encoder.encode(RunStartedEvent(type=EventType.RUN_STARTED, thread_id=thread_id, run_id=run_id))
    try:
        async for event in events:
            for out in _translate(event, message_id, started):
                if isinstance(out, TextMessageStartEvent):
                    started = True
                yield encoder.encode(out)
    except Exception as exc:
        logger.exception("tutor turn failed")
        yield encoder.encode(
            RunErrorEvent(type=EventType.RUN_ERROR, message=f"The tutor hit an error: {exc}")
        )
        return
    if started:
        yield encoder.encode(TextMessageEndEvent(type=EventType.TEXT_MESSAGE_END, message_id=message_id))
    yield encoder.encode(RunFinishedEvent(type=EventType.RUN_FINISHED, thread_id=thread_id, run_id=run_id))


def _translate(event: TutorEvent, message_id: str, started: bool) -> list[BaseEvent]:
    def text(delta: str) -> list[BaseEvent]:
        out: list[BaseEvent] = []
        if not started:
            out.append(
                TextMessageStartEvent(
                    type=EventType.TEXT_MESSAGE_START, message_id=message_id, role="assistant"
                )
            )
        out.append(
            TextMessageContentEvent(type=EventType.TEXT_MESSAGE_CONTENT, message_id=message_id, delta=delta)
        )
        return out

    match event:
        case TextDelta(text=delta) if delta:
            return text(delta)
        case Blocked(reason=reason):
            return text(reason)
        case HelpChosen(decision=decision):
            return [_a2ui("help-level", views.help_level_view(decision))]
        case PracticeGraded():
            return [_a2ui("practice-result", views.practice_result_view(event))]
        case Grounded():
            out: list[BaseEvent] = [
                CustomEvent(
                    type=EventType.CUSTOM,
                    name="scaffold.grounding",
                    value={
                        "unsupported_sentences": event.unsupported_sentences,
                        "fabricated_markers": event.fabricated_markers,
                        "leak_blocks": event.leak_blocks,
                        "insufficient_evidence": event.insufficient_evidence,
                    },
                )
            ]
            if event.citations:
                out.append(_a2ui("citations", views.citations_view(event)))
            return out
        case TurnDone():
            return [
                CustomEvent(
                    type=EventType.CUSTOM,
                    name="scaffold.metrics",
                    value={
                        "timings_ms": event.timings,
                        "input_tokens": event.input_tokens,
                        "output_tokens": event.output_tokens,
                    },
                )
            ]
    return []
