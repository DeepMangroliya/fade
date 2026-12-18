"""Bayesian knowledge tracing with forgetting: an estimate of how well a student knows each concept."""

from __future__ import annotations

from datetime import datetime

from scaffold.shared.records import MasteryState

P_LEARN = 0.15  # chance of learning the concept on any practice step
P_SLIP = 0.10  # chance a student who knows it still answers wrong
P_GUESS = 0.20  # chance a student who doesn't know it answers right
BASELINE = 0.2  # where unpractised knowledge decays back to
HALF_LIFE_GROWTH = 1.5  # each correct answer makes the memory last this much longer


def decayed(state: MasteryState, now: datetime) -> float:
    """Mastery now, after forgetting since the last practice."""
    if state.last_practiced is None:
        return state.p_mastery
    days = max((now - state.last_practiced).total_seconds() / 86_400, 0.0)
    return float(BASELINE + (state.p_mastery - BASELINE) * 0.5 ** (days / state.half_life_days))


def update(state: MasteryState, correct: bool, now: datetime) -> MasteryState:
    """Apply one graded answer: decay, Bayesian update on the evidence, then the learning step."""
    prior = decayed(state, now)
    if correct:
        posterior = prior * (1 - P_SLIP) / (prior * (1 - P_SLIP) + (1 - prior) * P_GUESS)
    else:
        posterior = prior * P_SLIP / (prior * P_SLIP + (1 - prior) * (1 - P_GUESS))
    learned = posterior + (1 - posterior) * P_LEARN
    return state.model_copy(
        update={
            "p_mastery": round(learned, 4),
            "half_life_days": state.half_life_days * HALF_LIFE_GROWTH if correct else state.half_life_days,
            "last_practiced": now,
            "attempts": state.attempts + 1,
            "correct": state.correct + int(correct),
        }
    )


def due_for_review(states: list[MasteryState], now: datetime, limit: int = 3) -> list[str]:
    """Practised concepts that have decayed the most, to suggest for review."""
    practised = [s for s in states if s.last_practiced is not None]
    practised.sort(key=lambda s: decayed(s, now))
    return [s.concept_id for s in practised[:limit] if decayed(s, now) < 0.7]
