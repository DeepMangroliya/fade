"""Which card status changes are allowed; a card reaches students only through an instructor's approval."""

from __future__ import annotations

from scaffold.shared.exceptions import InvalidTransitionError
from scaffold.shared.records import CardStatus, KnowledgeCard

ALLOWED = {
    CardStatus.CANDIDATE: {CardStatus.APPROVED, CardStatus.REJECTED},
    CardStatus.APPROVED: {CardStatus.RETIRED},
    CardStatus.REJECTED: set(),
    CardStatus.RETIRED: {CardStatus.APPROVED},
}
# Cards shown at least this often with a solve rate under the floor are suggested for retirement.
MIN_SHOWN_FOR_VERDICT = 10
SOLVE_RATE_FLOOR = 0.3


def transition(card: KnowledgeCard, to: CardStatus, actor: str, body: str | None = None) -> KnowledgeCard:
    if to not in ALLOWED[card.status]:
        raise InvalidTransitionError(f"a {card.status.value} card cannot become {to.value}")
    changes: dict[str, object] = {"status": to, "decided_by": actor}
    if body is not None and body.strip() and body != card.body:
        changes |= {"body": body.strip(), "version": card.version + 1}
    return card.model_copy(update=changes)


def needs_retirement(card: KnowledgeCard) -> bool:
    return card.shown >= MIN_SHOWN_FOR_VERDICT and card.solved_after / card.shown < SOLVE_RATE_FLOOR
