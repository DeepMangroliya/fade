import pytest

from scaffold.agent.knowledge.lifecycle import needs_retirement, transition
from scaffold.shared.exceptions import InvalidTransitionError
from scaffold.shared.records import CardStatus, KnowledgeCard


def _card(**kw: object) -> KnowledgeCard:
    return KnowledgeCard(id="c", course_id="x", concept_id="loops", body="draft", draft_body="draft", **kw)  # type: ignore[arg-type]


def test_approval_with_an_edit_bumps_the_version() -> None:
    card = transition(_card(), CardStatus.APPROVED, "prof", body="better")
    assert (
        card.status == CardStatus.APPROVED
        and card.body == "better"
        and card.version == 2
        and card.decided_by == "prof"
    )


def test_rejected_cards_can_never_be_approved() -> None:
    rejected = transition(_card(), CardStatus.REJECTED, "prof")
    with pytest.raises(InvalidTransitionError):
        transition(rejected, CardStatus.APPROVED, "prof")


def test_candidates_cannot_skip_to_retired() -> None:
    with pytest.raises(InvalidTransitionError):
        transition(_card(), CardStatus.RETIRED, "prof")


def test_retirement_is_suggested_only_with_enough_evidence() -> None:
    assert needs_retirement(_card(shown=20, solved_after=2))
    assert not needs_retirement(_card(shown=4, solved_after=0))
