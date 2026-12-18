import pytest

from scaffold.agent.advisor.sql_policy import MAX_ROWS, enforce
from scaffold.shared.exceptions import SqlPolicyError


def _run(sql: str) -> str:
    return enforce(sql, "scaffold", "proj", ["cs-diploma"])


def test_program_filter_is_injected_and_tables_are_qualified() -> None:
    sql = _run("SELECT student_id, AVG(avg_quiz) FROM lms_activity GROUP BY student_id")
    assert "`proj`.`scaffold`.`lms_activity`" in sql or "proj.scaffold.lms_activity" in sql
    assert "program_id IN ('cs-diploma')" in sql and f"LIMIT {MAX_ROWS}" in sql


def test_joined_tables_are_filtered_too() -> None:
    sql = _run("SELECT a.student_id FROM lms_activity a JOIN risk_scores r ON a.student_id = r.student_id")
    assert sql.count("program_id IN ('cs-diploma')") == 2


@pytest.mark.parametrize(
    "bad",
    [
        "DELETE FROM lms_activity WHERE TRUE",
        "SELECT 1; DROP TABLE lms_activity",
        "SELECT * FROM students_private",
        "UPDATE risk_scores SET score = 0",
        "not sql at all ((",
    ],
)
def test_anything_but_one_allowed_select_is_refused(bad: str) -> None:
    with pytest.raises(SqlPolicyError):
        _run(bad)


def test_advisor_without_programs_is_refused() -> None:
    with pytest.raises(SqlPolicyError):
        enforce("SELECT * FROM lms_activity", "scaffold", "proj", [])
