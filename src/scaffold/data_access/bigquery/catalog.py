"""The warehouse catalog: every table, its columns in plain words, and how tables join.

It is the single source for the BigQuery table definitions and for the schema cards the advisor searches.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from scaffold.data_access.vectors.schema_index import SchemaCard


@dataclass(frozen=True)
class ColumnDoc:
    name: str
    type: str
    description: str


@dataclass(frozen=True)
class TableDoc:
    name: str
    description: str
    columns: tuple[ColumnDoc, ...]
    # Columns that join to another table, as {"student_id": "students.student_id"}.
    joins: dict[str, str] = field(default_factory=dict)
    # Internal tables (evaluation runs) are never offered to advisors' questions.
    advisor_visible: bool = True

    def column(self, name: str) -> ColumnDoc | None:
        return next((c for c in self.columns if c.name == name), None)


def _c(name: str, type_: str, description: str) -> ColumnDoc:
    return ColumnDoc(name, type_, description)


_STUDENT = _c("student_id", "STRING", "student identifier, like s0042")
_PROGRAM = _c("program_id", "STRING", "program the student is enrolled in, like cs-diploma")
_COURSE = _c("course_id", "STRING", "course code, like intro_python")
_TO_STUDENT = {"student_id": "students.student_id"}

CATALOG: tuple[TableDoc, ...] = (
    TableDoc(
        "programs",
        "College programs (diplomas and certificates) with their school and length.",
        (
            _PROGRAM,
            _c("name", "STRING", "program name shown to students"),
            _c("school", "STRING", "school that runs the program, like School of Engineering Technology"),
            _c("credential", "STRING", "diploma, advanced diploma or certificate"),
            _c("length_terms", "INT64", "number of terms to graduate"),
        ),
    ),
    TableDoc(
        "students",
        "One row per student: program, cohort, start term and background used for equity reporting.",
        (
            _STUDENT,
            _PROGRAM,
            _c("cohort", "STRING", "intake cohort, like 2026-fall"),
            _c("start_term", "STRING", "first term of study"),
            _c("international", "BOOL", "true for international students"),
            _c("full_time", "BOOL", "true for full-time, false for part-time"),
            _c("first_generation", "BOOL", "first in family to attend college"),
            _c("esl", "BOOL", "English is a second language; for fairness reports only, never a risk input"),
        ),
        {"program_id": "programs.program_id"},
    ),
    TableDoc(
        "courses",
        "Courses offered by each program, with credits and delivery mode.",
        (
            _COURSE,
            _PROGRAM,
            _c("title", "STRING", "course title"),
            _c("credits", "INT64", "credit weight"),
            _c("delivery", "STRING", "in-person, online or hybrid"),
        ),
        {"program_id": "programs.program_id"},
    ),
    TableDoc(
        "enrollments",
        "Which students take which courses each term, their status and final grade.",
        (
            _STUDENT,
            _PROGRAM,
            _COURSE,
            _c("term", "STRING", "term, like 2026-fall"),
            _c("status", "STRING", "active, dropped or completed"),
            _c("final_grade", "FLOAT64", "final percentage grade; null while the course is running"),
        ),
        {**_TO_STUDENT, "course_id": "courses.course_id"},
    ),
    TableDoc(
        "attendance",
        "Weekly class attendance per student and course.",
        (
            _STUDENT,
            _PROGRAM,
            _COURSE,
            _c("week", "INT64", "week of term, 1 to 8"),
            _c("sessions_attended", "INT64", "classes attended that week"),
            _c("sessions_scheduled", "INT64", "classes scheduled that week"),
        ),
        {**_TO_STUDENT, "course_id": "courses.course_id"},
    ),
    TableDoc(
        "assignments",
        "Assignment submissions: whether each was handed in, how late, and the score.",
        (
            _STUDENT,
            _PROGRAM,
            _COURSE,
            _c("assignment_id", "STRING", "assignment identifier, like a3"),
            _c("due_week", "INT64", "week the assignment was due"),
            _c("submitted", "BOOL", "true when handed in"),
            _c("late_days", "INT64", "days late; 0 when on time"),
            _c("score", "FLOAT64", "percentage score; null when not submitted"),
        ),
        {**_TO_STUDENT, "course_id": "courses.course_id"},
    ),
    TableDoc(
        "lms_activity",
        "Weekly learning-platform activity per student: logins, submissions, quiz average, tutor use, withdrawal.",
        (
            _STUDENT,
            _PROGRAM,
            _c("week", "INT64", "week of term, 1 to 8"),
            _c("logins", "INT64", "learning-platform logins that week"),
            _c("submissions", "INT64", "work submitted that week"),
            _c("late_submissions", "INT64", "late submissions that week"),
            _c("avg_quiz", "FLOAT64", "average quiz score that week, 0 to 100"),
            _c("tutor_turns", "INT64", "messages sent to the AI tutor that week"),
            _c("esl", "BOOL", "English is a second language; for fairness reports only"),
            _c("withdrew", "BOOL", "true from the week the student withdrew"),
        ),
        _TO_STUDENT,
    ),
    TableDoc(
        "risk_scores",
        "Early-alert risk score per student and week from the risk model, with the reasons behind it.",
        (
            _STUDENT,
            _PROGRAM,
            _c("week", "INT64", "week the score was computed"),
            _c("score", "FLOAT64", "probability of withdrawing, 0 to 1; 0.5 or more is flagged"),
            _c("reasons", "STRING", "plain-language reasons, separated by semicolons"),
            _c("model_version", "STRING", "risk model version that produced the score"),
        ),
        _TO_STUDENT,
    ),
    TableDoc(
        "learning_events",
        "Every tutor interaction: concept, practice problem, hint level reached and outcome.",
        (
            _STUDENT,
            _PROGRAM,
            _COURSE,
            _c("concept_id", "STRING", "course concept, like recursion"),
            _c("problem_id", "STRING", "practice problem identifier; empty for general questions"),
            _c(
                "hint_level",
                "INT64",
                "help given: 0 your thinking, 1 small hint, 2 bigger hint, 3 example, 4 solution",
            ),
            _c("outcome", "STRING", "correct, helped, chat or no_evidence"),
            _c("card_ids", "STRING", "instructor explanation cards used, comma separated"),
            _c("at", "TIMESTAMP", "when it happened"),
        ),
        _TO_STUDENT,
    ),
    TableDoc(
        "eval_runs",
        "Internal evaluation results for model releases.",
        (
            _c("run_id", "STRING", "run identifier"),
            _c("suite", "STRING", "evaluation suite"),
            _c("metric", "STRING", "metric name"),
            _c("value", "FLOAT64", "metric value"),
            _c("candidate", "STRING", "model or prompt version evaluated"),
            _c("at", "TIMESTAMP", "when it ran"),
        ),
        advisor_visible=False,
    ),
)

TABLE_DOCS = {t.name: t for t in CATALOG}
ADVISOR_TABLES = frozenset(t.name for t in CATALOG if t.advisor_visible)


def schema_cards() -> list[SchemaCard]:
    """One searchable card per advisor-visible table and per column, worded the way advisors ask."""
    cards: list[SchemaCard] = []
    for table in CATALOG:
        if not table.advisor_visible:
            continue
        columns = ", ".join(c.name for c in table.columns)
        cards.append(
            SchemaCard(
                table.name, table.name, "", f"table {table.name}: {table.description} Columns: {columns}"
            )
        )
        cards.extend(
            SchemaCard(
                f"{table.name}.{c.name}", table.name, c.name, f"{table.name}.{c.name}: {c.description}"
            )
            for c in table.columns
        )
    return cards
