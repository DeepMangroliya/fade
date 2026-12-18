"""Stop a reply from giving away a practice answer before the hint ladder allows it."""

from __future__ import annotations

import re

import numpy as np

from scaffold.agent.pedagogy.grading import normalize_answer
from scaffold.agent.pedagogy.hint_policy import HintLevel
from scaffold.shared.packs import Problem

# Answers this short ("3", "odd") appear in innocent sentences; only a stated result counts for them.
SHORT_ANSWER_CHARS = 3
_STATED = (
    r"(?:\bis\b|\bequals\b|=|\bprints?\b|\breturns?\b|\banswer\b|\bgives\b|\boutputs?\b|\bthen\b"
    r"|\bbe\b|\bbecomes?\b|\breach(?:es)?\b|\bfinal\b|\bresult\b)"
)


def states_answer(sentence: str, problem: Problem) -> bool:
    """Whether the sentence spells out the answer key."""
    for answer in [problem.answer, *problem.accepted]:
        key = normalize_answer(answer)
        if not key:
            continue
        if len(key) <= SHORT_ANSWER_CHARS:
            # Up to two words may sit between the verb and the value: "gives you 'def'".
            pattern = rf"{_STATED}(?:\s+\w+){{0,2}}\s*[`'\"]?{re.escape(answer.strip())}[`'\"]?(?!\w|\.\d)"
            if re.search(pattern, sentence, re.I):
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
