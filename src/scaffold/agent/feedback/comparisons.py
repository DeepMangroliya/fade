"""Make two candidate tutor replies for an instructor to rank; each ranking becomes a preference pair."""

from __future__ import annotations

import uuid

from pydantic_ai import Agent
from pydantic_ai.settings import ModelSettings

from scaffold.agent.pedagogy.hint_policy import HintLevel
from scaffold.agent.prompts.tutor import LEVEL_INSTRUCTIONS
from scaffold.agent.retrieval.grounding import source_block
from scaffold.agent.retrieval.hybrid_search import HybridSearch
from scaffold.shared.records import Comparison, PairSource, PreferencePair


class ComparisonMaker:
    def __init__(self, agent: Agent[None, str], search: HybridSearch) -> None:
        self._agent = agent
        self._search = search

    async def make(self, course_id: str, prompt: str, level: HintLevel) -> Comparison:
        passages = (await self._search.search(course_id, prompt)).passages
        context = f"{LEVEL_INSTRUCTIONS[level]}\n\nSOURCES:\n{source_block(passages)}"
        replies = []
        # Two temperatures give two genuinely different candidates from one small model.
        for temperature in (0.2, 1.0):
            result = await self._agent.run(
                f"{context}\n\nSTUDENT: {prompt}", model_settings=ModelSettings(temperature=temperature)
            )
            replies.append(result.output)
        return Comparison(
            id=uuid.uuid4().hex[:12],
            course_id=course_id,
            prompt=prompt,
            context=context,
            hint_level=int(level),
            reply_a=replies[0],
            reply_b=replies[1],
        )


def ranking_to_pair(comparison: Comparison, winner: str, actor: str) -> PreferencePair:
    chosen, rejected = (
        (comparison.reply_a, comparison.reply_b)
        if winner == "a"
        else (comparison.reply_b, comparison.reply_a)
    )
    return PreferencePair(
        id=uuid.uuid4().hex[:12],
        course_id=comparison.course_id,
        prompt=comparison.prompt,
        context=comparison.context,
        chosen=chosen,
        rejected=rejected,
        source=PairSource.INSTRUCTOR_RANKING,
        hint_level=comparison.hint_level,
        actor=actor,
    )


def edit_to_pair(course_id: str, concept: str, draft: str, edited: str, actor: str) -> PreferencePair:
    """An instructor's edit to a drafted card says the edited text is preferred over the draft."""
    return PreferencePair(
        id=uuid.uuid4().hex[:12],
        course_id=course_id,
        prompt=f"Explain {concept}",
        chosen=edited,
        rejected=draft,
        source=PairSource.INSTRUCTOR_EDIT,
        actor=actor,
    )
