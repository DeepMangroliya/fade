"""A small Bradley-Terry reward model over teaching features, trained on instructor preferences.

This is preference learning, not full RLHF: the tutor model's weights never change; the reward model ranks candidates.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import LogisticRegression

from scaffold.shared.records import PairSource, PreferencePair

FEATURES = ["ends_with_question", "citations", "has_code", "words_over_80", "states_result", "praise_words"]
_PRAISE = re.compile(r"\b(great|excellent|perfect|you'?re (right|correct)|well done)\b", re.I)
_RESULT = re.compile(r"\b(the answer is|the output (is|will be)|it (prints|returns))\b", re.I)
# A candidate model must beat the current one on held-out instructor pairs by this much to ship.
GATE_MARGIN = 0.02


def features(reply: str) -> np.ndarray:
    words = len(reply.split())
    return np.array(
        [
            float(reply.rstrip().endswith("?")),
            float(len(re.findall(r"\[S\d+\]", reply))),
            float("```" in reply),
            max(0.0, (words - 80) / 80),
            float(bool(_RESULT.search(reply))),
            float(len(_PRAISE.findall(reply))),
        ]
    )


@dataclass(frozen=True)
class RewardModel:
    weights: np.ndarray
    version: str

    def score(self, reply: str) -> float:
        return float(features(reply) @ self.weights)

    def explain(self) -> dict[str, float]:
        return {name: round(float(w), 3) for name, w in zip(FEATURES, self.weights, strict=True)}


def train(pairs: list[PreferencePair], version: str) -> RewardModel:
    """Fit P(chosen > rejected) = sigmoid(w · (f(chosen) - f(rejected))), symmetrised so no intercept is needed."""
    diffs = np.array([features(p.chosen) - features(p.rejected) for p in pairs])
    x = np.vstack([diffs, -diffs])
    y = np.array([1] * len(pairs) + [0] * len(pairs))
    clf = LogisticRegression(fit_intercept=False, C=1.0).fit(x, y)
    return RewardModel(clf.coef_[0], version)


def pair_accuracy(model: RewardModel, pairs: list[PreferencePair]) -> float:
    if not pairs:
        return 0.0
    return sum(model.score(p.chosen) > model.score(p.rejected) for p in pairs) / len(pairs)


@dataclass(frozen=True)
class GateResult:
    candidate_accuracy: float
    baseline_accuracy: float
    held_out: int
    passed: bool
    reason: str


def evaluate_gate(
    candidate: RewardModel, baseline: RewardModel | None, held_out: list[PreferencePair]
) -> GateResult:
    """Judge only on real instructor pairs: synthetic bootstrap pairs never count as evidence."""
    real = [p for p in held_out if p.source != PairSource.SYNTHETIC]
    cand = pair_accuracy(candidate, real)
    base = pair_accuracy(baseline, real) if baseline else 0.5
    if len(real) < 5:
        return GateResult(cand, base, len(real), False, "fewer than 5 real instructor judgements held out")
    passed = cand >= base + GATE_MARGIN
    reason = "beats the current model" if passed else f"needs {base + GATE_MARGIN:.2f}, got {cand:.2f}"
    return GateResult(cand, base, len(real), passed, reason)
