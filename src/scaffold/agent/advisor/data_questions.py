"""Answer an advisor's plain-English data question: find the tables, write SQL, check it, run it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from pydantic_ai import Agent

from scaffold.agent.advisor.schema_slice import SchemaSlicer
from scaffold.agent.advisor.sql_policy import enforce
from scaffold.data_access.bigquery.client import Warehouse
from scaffold.shared.exceptions import BackendError, SqlPolicyError
from scaffold.shared.observability import Timings
from scaffold.shared.scope import Scope

INSTRUCTIONS = """Write ONE BigQuery SELECT that answers the advisor's question, using only the tables below.
Use bare table names and only the listed columns and joins. Reply with only the SQL."""
# One retry with the engine's or the policy's error lets a small model fix a wrong column or join.
ATTEMPTS = 2
_FENCE = re.compile(r"```(?:sql)?\s*(.*?)```", re.S | re.I)


@dataclass(frozen=True)
class DataAnswer:
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    bytes_scanned: int
    # The schema slice the model was shown, with each table's retrieval score.
    tables: list[str]
    table_scores: dict[str, float]
    timings: dict[str, float]


class DataQuestions:
    def __init__(self, agent: Agent[None, str], warehouse: Warehouse, slicer: SchemaSlicer) -> None:
        self._agent = agent
        self._warehouse = warehouse
        self._slicer = slicer

    async def ask(self, scope: Scope, question: str) -> DataAnswer:
        timings = Timings()
        schema = await self._slicer.select(question, timings)
        error = ""
        for _ in range(ATTEMPTS):
            with timings.step("sql.write"):
                sql = await self._write_sql(question, schema.text, error)
            try:
                safe, scanned = await self._check(scope, sql)
                break
            except (SqlPolicyError, BackendError) as exc:
                error = f"Your previous query was:\n{sql}\nIt failed: {exc}. Fix it."
        else:
            raise SqlPolicyError(error.split("It failed: ", 1)[-1])
        with timings.step("sql.run"):
            rows = await self._warehouse.query(safe)
        columns = list(rows[0].keys()) if rows else []
        values = [[_plain(r[c]) for c in columns] for r in rows]
        return DataAnswer(
            safe, columns, values, scanned, list(schema.tables), schema.table_scores, timings.steps
        )

    async def _write_sql(self, question: str, schema_text: str, error: str) -> str:
        prompt = f"{INSTRUCTIONS}\n\n{schema_text}\n\nQUESTION: {question}"
        result = await self._agent.run(f"{prompt}\n\n{error}" if error else prompt)
        raw = _FENCE.search(result.output)
        return (raw.group(1) if raw else result.output).strip().rstrip(";")

    async def _check(self, scope: Scope, sql: str) -> tuple[str, int]:
        """Apply the policy, then dry-run under the byte cap; returns the rewritten query and bytes."""
        safe = enforce(sql, self._warehouse.dataset, self._warehouse.project, sorted(scope.program_ids))
        scanned = await self._warehouse.estimated_bytes(safe)
        if scanned > self._warehouse.max_bytes:
            raise SqlPolicyError(
                f"query would scan {scanned:,} bytes, over the {self._warehouse.max_bytes:,} cap"
            )
        return safe, scanned


def _plain(value: Any) -> Any:
    return (
        round(value, 3)
        if isinstance(value, float)
        else value
        if isinstance(value, int | str | bool) or value is None
        else str(value)
    )
