"""Early-alert risk model: logistic regression on weekly LMS activity, with per-student reasons and a fairness check."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

FEATURES = ["logins", "submissions", "late_submissions", "avg_quiz", "tutor_turns"]
REASON_TEXT = {
    "logins": "few logins",
    "submissions": "few submissions",
    "late_submissions": "many late submissions",
    "avg_quiz": "low quiz average",
    "tutor_turns": "rarely uses the tutor",
}
FLAG_THRESHOLD = 0.5
# ESL status is never a model input; it is only used to check whether flags fall unevenly on ESL students.
FAIRNESS_ATTRIBUTE = "esl"


@dataclass(frozen=True)
class RiskModel:
    clf: LogisticRegression
    scaler: StandardScaler
    version: str
    auc: float
    fairness: dict[str, float]

    def score(self, rows: list[dict[str, float]]) -> list[tuple[float, list[str]]]:
        x = self.scaler.transform(_matrix(rows))
        probs = self.clf.predict_proba(x)[:, 1]
        contributions = x * self.clf.coef_[0]
        return [(float(p), _reasons(c)) for p, c in zip(probs, contributions, strict=True)]


def train(rows: list[dict[str, object]], version: str) -> RiskModel:
    """Fit on the first 80% of students, report AUC and flag-rate parity on the rest."""
    ids = sorted({str(r["student_id"]) for r in rows})
    test_ids = set(ids[int(len(ids) * 0.8) :])
    train_rows = [r for r in rows if r["student_id"] not in test_ids]
    test_rows = [r for r in rows if r["student_id"] in test_ids]
    scaler = StandardScaler().fit(_matrix(train_rows))
    clf = LogisticRegression(class_weight="balanced").fit(
        scaler.transform(_matrix(train_rows)), _labels(train_rows)
    )
    probs = clf.predict_proba(scaler.transform(_matrix(test_rows)))[:, 1]
    auc = float(roc_auc_score(_labels(test_rows), probs))
    return RiskModel(clf, scaler, version, round(auc, 3), _flag_rates(test_rows, probs))


def _flag_rates(rows: list[dict[str, object]], probs: np.ndarray) -> dict[str, float]:
    flags = probs >= FLAG_THRESHOLD
    group = np.array([bool(r[FAIRNESS_ATTRIBUTE]) for r in rows])

    def rate(mask: np.ndarray) -> float:
        return round(float(flags[mask].mean()), 3) if mask.any() else 0.0

    esl, other = rate(group), rate(~group)
    return {
        "flag_rate_esl": esl,
        "flag_rate_non_esl": other,
        "parity_ratio": round(min(esl, other) / max(esl, other), 3) if max(esl, other) else 1.0,
    }


def _matrix(rows: list[dict[str, object]] | list[dict[str, float]]) -> np.ndarray:
    return np.array([[float(r[f]) for f in FEATURES] for r in rows])  # type: ignore[arg-type]


def _labels(rows: list[dict[str, object]]) -> np.ndarray:
    return np.array([int(bool(r["withdrew"])) for r in rows])


def _reasons(contribution: np.ndarray, top: int = 2) -> list[str]:
    order = np.argsort(contribution)[::-1]
    return [REASON_TEXT[FEATURES[i]] for i in order[:top] if contribution[i] > 0]
