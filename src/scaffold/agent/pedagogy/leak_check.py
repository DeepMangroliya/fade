"""Stop a reply from giving away a practice answer before the hint ladder allows it."""

from __future__ import annotations

import re

import numpy as np

from scaffold.agent.pedagogy.grading import normalize_answer
from scaffold.agent.pedagogy.hint_policy import HintLevel
from scaffold.shared.packs import Problem

# Answers this short ("3", "odd") are matched as values, not substrings, so "13" never matches "3".
SHORT_ANSWER_CHARS = 3
_CODE_SPAN = re.compile(r"`[^`]*`")
_FENCED = re.compile(r"```[^\n]*\n(.*?)(?:```|$)", re.S)
_COMMENT = re.compile(r"#(.*)")


def _prose(sentence: str) -> str:
    """The text a reader takes as statements: prose, plus comments inside code blocks ("# prints 3")."""
    comments = [c for block in _FENCED.findall(sentence) for c in _COMMENT.findall(block)]
    without_blocks = _FENCED.sub(" ", sentence)
    return " ".join([_CODE_SPAN.sub(" ", without_blocks), *comments])


def states_answer(sentence: str, problem: Problem) -> bool:
    """Whether the sentence gives the answer key, judged conservatively below the worked level.

    A short answer counts when it appears as a bare value in prose or as a code span holding only that
    value. A small model finds endless verbs for stating a result ("making it 4", "remains 5"), so the
    rule ignores verbs; it also catches harmless mentions, which only hold back one sentence.
    """
    for answer in [problem.answer, *problem.accepted]:
        value = answer.strip().strip("'\"")
        key = normalize_answer(answer)
        if not key:
            continue
        if re.search(rf"[`'\"]{re.escape(value)}[`'\"]", sentence):
            return True
        if len(key) <= SHORT_ANSWER_CHARS:
            prose = _prose(sentence)
            if re.search(rf"(?<![\w.]){re.escape(value)}(?!\w|\.\d)", prose):
                return True
        elif key in normalize_answer(sentence):
            return True
    return False


def too_close_to_solution(
    sentence_vec: np.ndarray,
    solution_vec: np.ndarray,
    level: HintLevel,
    thresholds: tuple[float, float, float, float, float],
) -> bool:
    """Whether the sentence paraphrases the worked solution more closely than this level allows."""
    return float(sentence_vec @ solution_vec) >= thresholds[level]


SAFE_REPLACEMENT = "(I was about to give away part of the answer, so let me hold that back.) "
