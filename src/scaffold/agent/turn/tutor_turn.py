"""One tutor turn: screen, grade, load context, decide help, stream a checked reply, then persist in the background."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from typing import Any

from pydantic_ai import Agent

from scaffold.agent.guardrails.screening import screen
from scaffold.agent.memory import mastery as bkt
from scaffold.agent.pedagogy.grading import is_correct
from scaffold.agent.pedagogy.hint_policy import HelpDecision, HintLevel, decide_help, is_genuine_attempt
from scaffold.agent.prompts.tutor import INSUFFICIENT_EVIDENCE, turn_prompt
from scaffold.agent.retrieval.grounding import ground, source_block
from scaffold.agent.turn.context_loading import ContextLoader, TurnContext
from scaffold.agent.turn.reply_checker import ReplyChecker, TurnChecker
from scaffold.agent.turn.tutor_events import (
    Blocked,
    Grounded,
    HelpChosen,
    PracticeGraded,
    TextDelta,
    TurnDone,
    TutorEvent,
)
from scaffold.data_access.bigquery.client import Warehouse
from scaffold.data_access.firestore.learning_records import LearningRecords
from scaffold.shared.observability import Timings
from scaffold.shared.packs import CoursePack, Problem
from scaffold.shared.records import ChatMessage, ProblemAttempts, utcnow
from scaffold.shared.scope import Scope
from scaffold.shared.settings import PedagogyCfg, RetrievalCfg

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TutorRequest:
    scope: Scope
    session_id: str
    message: str
    problem_id: str | None = None
    # "answer" submits a practice answer for grading; "ask" is any other message.
    mode: str = "ask"


class TutorTurn:
    def __init__(
        self,
        *,
        pack: CoursePack,
        agent: Agent[None, str],
        loader: ContextLoader,
        checker: ReplyChecker,
        learning: LearningRecords,
        warehouse: Warehouse,
        pedagogy: PedagogyCfg,
        retrieval: RetrievalCfg,
    ) -> None:
        self._pack = pack
        self._agent = agent
        self._loader = loader
        self._checker = checker
        self._learning = learning
        self._warehouse = warehouse
        self._pedagogy = pedagogy
        self._retrieval = retrieval
        self._background: set[asyncio.Task[None]] = set()

    async def run(self, request: TutorRequest) -> AsyncIterator[TutorEvent]:
        started = time.perf_counter()
        timings = Timings()
        screened = screen(request.message)
        if screened.blocked:
            yield Blocked(screened.reason)
            yield TurnDone(timings.steps)
            return
        problem = self._pack.problem(request.problem_id) if request.problem_id else None
        wrong_answer = None
        if problem and request.mode == "answer":
            graded = await self._grade(request.scope, problem, screened.text)
            yield graded
            if graded.correct:
                self._remember(request, screened.text, "Correct! Nice work.", None, problem, "correct")
                yield TurnDone({**timings.steps, "total": _ms(started)})
                return
            wrong_answer = screened.text
        query = f"{problem.prompt}\n{screened.text}" if problem else screened.text
        context = await self._loader.load(
            request.scope, request.session_id, self._pack, query, problem, timings
        )
        decision = self._decide(request.scope, problem, context.attempts, screened.text, request.mode)
        yield HelpChosen(decision)
        if not context.retrieval.has_evidence and problem is None:
            yield TextDelta(INSUFFICIENT_EVIDENCE)
            yield Grounded([], 0, 0, 0, insufficient_evidence=True)
            self._remember(request, screened.text, INSUFFICIENT_EVIDENCE, decision, None, "no_evidence")
            yield TurnDone({**timings.steps, "total": _ms(started)})
            return
        reply_parts: list[str] = []
        prompt = self._prompt(screened.text, decision, context, problem, wrong_answer)
        usage = (0, 0)
        checker = self._checker.for_turn(problem, decision)
        async for event in self._stream(prompt, checker, timings, started):
            if isinstance(event, TextDelta):
                reply_parts.append(event.text)
                yield event
            elif isinstance(event, tuple):
                usage = event
        reply = "".join(reply_parts)
        report = ground(reply, context.retrieval.passages, self._retrieval.min_support)
        yield Grounded(
            report.citations,
            report.unsupported_sentences,
            report.fabricated_markers,
            checker.blocks,
            insufficient_evidence=False,
        )
        self._remember(
            request,
            screened.text,
            report.text,
            decision,
            problem,
            "helped",
            [c.chunk_id for c in report.citations],
            [c.id for c in context.cards],
        )
        timings.steps["total"] = _ms(started)
        yield TurnDone(timings.steps, *usage)

    async def _stream(
        self, prompt: str, checker: TurnChecker, timings: Timings, started: float
    ) -> AsyncIterator[TextDelta | tuple[int, int]]:
        first = True
        model_start = time.perf_counter()
        async with self._agent.run_stream(prompt) as result:
            async for delta in result.stream_text(delta=True):
                if first:
                    timings.mark("model.first_token", model_start)
                    first = False
                for safe in await checker.feed(delta):
                    timings.steps.setdefault("ttft", _ms(started))
                    yield TextDelta(safe)
            for safe in await checker.finish():
                timings.steps.setdefault("ttft", _ms(started))
                yield TextDelta(safe)
            timings.mark("model.total", model_start)
            usage = result.usage
        yield (usage.input_tokens or 0, usage.output_tokens or 0)

    def _decide(
        self, scope: Scope, problem: Problem | None, attempts: ProblemAttempts | None, message: str, mode: str
    ) -> HelpDecision:
        assessment = self._assessment_open(problem.concept_id if problem else None)
        if attempts is not None and mode == "ask" and is_genuine_attempt(message):
            attempts.genuine_attempts += 1
        decision = decide_help(attempts, self._pedagogy.attempts_for_level, assessment)
        if attempts is not None:
            attempts.help_requests += 1
            attempts.last_level = int(decision.level)
            self._spawn(self._learning.save_attempts(scope, attempts))
        return decision

    async def _grade(self, scope: Scope, problem: Problem, answer: str) -> PracticeGraded:
        correct = is_correct(problem, answer)
        now = utcnow()
        state = await self._learning.update_mastery(
            scope, self._pack.id, problem.concept_id, lambda s: bkt.update(s, correct, now)
        )
        attempts = await self._learning.attempts(scope, problem.id)
        attempts.genuine_attempts += 1
        attempts.solved = attempts.solved or correct
        await self._learning.save_attempts(scope, attempts)
        concept = self._pack.concept(problem.concept_id)
        return PracticeGraded(
            problem.id, correct, state.p_mastery, concept.name if concept else problem.concept_id
        )

    def _prompt(
        self,
        message: str,
        decision: HelpDecision,
        context: TurnContext,
        problem: Problem | None,
        wrong_answer: str | None,
    ) -> str:
        cards = "\n".join(f"- {c.body}" for c in context.cards)
        return turn_prompt(
            message=message,
            level=decision.level,
            assessment=decision.assessment_mode,
            sources=source_block(context.retrieval.passages),
            problem=_problem_text(problem, decision.level) if problem else None,
            history=context.history_text(),
            memory=context.memory_text(self._pack),
            cards=cards,
            wrong_answer=wrong_answer,
        )

    def _assessment_open(self, concept_id: str | None) -> bool:
        now = utcnow()
        return (
            any(
                w.opens <= now <= w.closes and (concept_id is None or concept_id in w.concept_ids)
                for w in self._pack.assessments
            )
            and concept_id is not None
        )

    def _remember(
        self,
        request: TutorRequest,
        message: str,
        reply: str,
        decision: HelpDecision | None,
        problem: Problem | None,
        outcome: str,
        citations: list[str] | None = None,
        cards: list[str] | None = None,
    ) -> None:
        """Persist after the reply is out: the student never waits on these writes."""
        level = int(decision.level) if decision else None
        concepts = [problem.concept_id] if problem else []
        messages = [
            ChatMessage(role="user", text=message, problem_id=request.problem_id, concept_ids=concepts),
            ChatMessage(
                role="assistant",
                text=reply,
                hint_level=level,
                problem_id=request.problem_id,
                concept_ids=concepts,
                citations=citations or [],
                card_ids=cards or [],
            ),
        ]
        self._spawn(
            self._learning.append_messages(request.scope, request.session_id, self._pack.id, messages)
        )
        event = {
            "student_id": request.scope.user_id,
            "program_id": min(request.scope.program_ids, default=""),
            "course_id": self._pack.id,
            "concept_id": concepts[0] if concepts else "",
            "problem_id": request.problem_id or "",
            "hint_level": level,
            "outcome": outcome,
            "card_ids": ",".join(cards or []),
            "at": utcnow().isoformat(),
        }
        self._spawn(self._warehouse.insert("learning_events", [event]))

    def _spawn(self, work: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(work)
        self._background.add(task)
        task.add_done_callback(self._finished)

    def _finished(self, task: asyncio.Task[None]) -> None:
        self._background.discard(task)
        if not task.cancelled() and task.exception():
            logger.error("background write failed: %s", task.exception())

    async def drain(self) -> None:
        """Wait for background writes; used at shutdown and in tests."""
        while self._background:
            await asyncio.gather(*list(self._background), return_exceptions=True)


def _problem_text(problem: Problem, level: HintLevel) -> str:
    """The problem as the model sees it; the official solution is included only once it may be shown."""
    if level != HintLevel.WORKED:
        return problem.prompt
    # Small models miscompute answers, so at this level they explain the pack's solution instead of solving.
    return f"{problem.prompt}\nOFFICIAL WORKED SOLUTION (explain this; never change its answer): {problem.worked_solution}"


def _ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)
