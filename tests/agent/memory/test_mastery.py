from datetime import UTC, datetime, timedelta

from scaffold.agent.memory.mastery import decayed, due_for_review, update
from scaffold.shared.records import MasteryState

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def test_correct_answers_raise_mastery_and_wrong_answers_lower_it() -> None:
    start = MasteryState(concept_id="loops", p_mastery=0.5)
    assert update(start, True, NOW).p_mastery > 0.5 > update(start, False, NOW).p_mastery


def test_mastery_decays_toward_baseline_over_time() -> None:
    state = MasteryState(concept_id="loops", p_mastery=0.9, half_life_days=3, last_practiced=NOW)
    assert decayed(state, NOW + timedelta(days=3)) < 0.9
    assert abs(decayed(state, NOW + timedelta(days=300)) - 0.2) < 0.01


def test_correct_answers_slow_forgetting() -> None:
    state = update(MasteryState(concept_id="loops"), True, NOW)
    assert state.half_life_days > 3


def test_review_suggests_the_most_decayed_practised_concepts() -> None:
    old = MasteryState(concept_id="old", p_mastery=0.9, last_practiced=NOW - timedelta(days=20))
    fresh = MasteryState(concept_id="fresh", p_mastery=0.9, last_practiced=NOW)
    assert due_for_review([fresh, old], NOW) == ["old"]
