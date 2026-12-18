"""Check each outgoing sentence for a leaked practice answer before the student sees it."""

from __future__ import annotations

import numpy as np

from scaffold.agent.pedagogy.hint_policy import HelpDecision, HintLevel
from scaffold.agent.pedagogy.leak_check import SAFE_REPLACEMENT, states_answer, too_close_to_solution
from scaffold.agent.turn.sentence_stream import SentenceBuffer
from scaffold.data_access.embeddings.client import Embedder
from scaffold.shared.packs import Problem


class ReplyChecker:
    """Builds a fresh checker per turn; holds only the shared embedder and thresholds."""

    def __init__(self, embedder: Embedder, thresholds: tuple[float, float, float, float, float]) -> None:
        self._embedder = embedder
        self._thresholds = thresholds

    def for_turn(self, problem: Problem | None, decision: HelpDecision) -> TurnChecker:
        return TurnChecker(self._embedder, self._thresholds, problem, decision)


class TurnChecker:
    """Streams raw text when there is nothing to leak, sentence by sentence when there is, whole at high levels."""

    def __init__(
        self,
        embedder: Embedder,
        thresholds: tuple[float, float, float, float, float],
        problem: Problem | None,
        decision: HelpDecision,
    ) -> None:
        self._embedder = embedder
        self._thresholds = thresholds
        self._problem = problem
        self._level = decision.level
        self._passthrough = problem is None or (
            decision.level == HintLevel.WORKED and not decision.assessment_mode
        )
        # An analogy or assessment reply is released only once whole, since its later lines may complete the answer.
        self._hold_all = not self._passthrough and (
            decision.level == HintLevel.ANALOGY or decision.assessment_mode
        )
        self._buffer = SentenceBuffer()
        self._held: list[str] = []
        self._solution_vec: np.ndarray | None = None
        self.blocks = 0

    async def feed(self, delta: str) -> list[str]:
        if self._passthrough:
            return [delta]
        sentences = self._buffer.feed(delta)
        if self._hold_all:
            self._held.extend(sentences)
            return []
        return await self._checked(sentences)

    async def finish(self) -> list[str]:
        if self._passthrough:
            return []
        rest = self._buffer.flush()
        return await self._checked([*self._held, *([rest] if rest else [])])

    async def _checked(self, sentences: list[str]) -> list[str]:
        out = []
        for sentence in sentences:
            if await self._leaks(sentence):
                if self.blocks == 0:
                    out.append(SAFE_REPLACEMENT)
                self.blocks += 1
            else:
                out.append(sentence)
        return out

    async def _leaks(self, sentence: str) -> bool:
        assert self._problem is not None
        if len(sentence.split()) < 3:
            return states_answer(sentence, self._problem)
        if states_answer(sentence, self._problem):
            return True
        if self._solution_vec is None:
            self._solution_vec = (await self._embedder.similarity_texts([self._problem.worked_solution]))[0]
        vec = (await self._embedder.similarity_texts([sentence]))[0]
        return too_close_to_solution(vec, self._solution_vec, self._level, self._thresholds)
