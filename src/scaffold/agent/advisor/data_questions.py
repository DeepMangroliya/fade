"""Answer an advisor's plain-English data question: the model writes SQL, the policy and a dry run check it, then it runs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from pydantic_ai import Agent

from scaffold.agent.advisor.sql_policy import enforce
from scaffold.data_access.bigquery.client import Warehouse
from scaffold.shared.exceptions import SqlPolicyError
from scaffold.shared.scope import Scope

SCHEMA_HINT = """Tables (BigQuery):
lms_activity(student_id STRING, program_id STRING, week INT64, logins INT64, submissions INT64,
             late_submissions INT64, avg_quiz FLOAT64, tutor_turns INT64, esl BOOL, withdrew BOOL)
risk_scores(student_id STRING, program_id STRING, week INT64, score FLOAT64, reasons STRING, model_version STRING)
learning_events(student_id STRING, program_id STRING, course_id STRING, concept_id STRING, problem_id STRING,
                hint_level INT64, outcome STRING, card_ids STRING, at TIMESTAMP)
Write ONE BigQuery SELECT that answers the question. Use bare table names. Reply with only the SQL."""
_FENCE = re.compile(r"```(?:sql)?\s*(.*?)```", re.S | re.I)


@dataclass(frozen=True)
class DataAnswer:
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    bytes_scanned: int


class DataQuestions:
    def __init__(self, agent: Agent[None, str], warehouse: Warehouse) -> None:
        self._agent = agent
        self._warehouse = warehouse

    async def ask(self, scope: Scope, question: str) -> DataAnswer:
        result = await self._agent.run(f"{SCHEMA_HINT}\n\nQUESTION: {question}")
        raw = _FENCE.search(result.output)
        sql = enforce(
            (raw.group(1) if raw else result.output).strip().rstrip(";"),
            self._warehouse.dataset,
            self._warehouse.project,
            sorted(scope.program_ids),
        )
        scanned = await self._warehouse.estimated_bytes(sql)
        if scanned > self._warehouse.max_bytes:
            raise SqlPolicyError(
                f"query would scan {scanned:,} bytes, over the {self._warehouse.max_bytes:,} cap"
            )
        rows = await self._warehouse.query(sql)
        columns = list(rows[0].keys()) if rows else []
        return DataAnswer(sql, columns, [[_plain(r[c]) for c in columns] for r in rows], scanned)


def _plain(value: Any) -> Any:
    return (
        round(value, 3)
        if isinstance(value, float)
        else value
        if isinstance(value, int | str | bool) or value is None
        else str(value)
    )
