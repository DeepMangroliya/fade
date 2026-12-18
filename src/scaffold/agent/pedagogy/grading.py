"""Check a practice answer against the pack's answer key, without a model."""

from __future__ import annotations

import re

from scaffold.shared.packs import Problem

_STRIP = re.compile(r"[\s'\"`.]+")


def normalize_answer(text: str) -> str:
    return _STRIP.sub("", text.strip().lower())


def is_correct(problem: Problem, attempt: str) -> bool:
    given = normalize_answer(attempt)
    return given in {normalize_answer(a) for a in [problem.answer, *problem.accepted]}
