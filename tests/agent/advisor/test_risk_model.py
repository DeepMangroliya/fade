import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

from seed_lms import students

from scaffold.agent.advisor.risk_model import train


def test_risk_model_separates_withdrawals_and_explains_scores() -> None:
    rows = students(seed=1)
    model = train(rows, "t")  # type: ignore[arg-type]
    assert model.auc > 0.75
    disengaged = {"logins": 0, "submissions": 0, "late_submissions": 3, "avg_quiz": 40, "tutor_turns": 0}
    score, reasons = model.score([disengaged])[0]
    assert score > 0.5 and reasons


def test_flag_rates_are_reported_for_the_fairness_check() -> None:
    model = train(students(seed=2), "t")  # type: ignore[arg-type]
    assert set(model.fairness) == {"flag_rate_esl", "flag_rate_non_esl", "parity_ratio"}
