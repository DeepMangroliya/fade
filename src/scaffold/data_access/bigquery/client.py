"""The analytics warehouse: learning events, synthetic activity, risk scores and evaluation runs."""

from __future__ import annotations

import asyncio
from typing import Any

from google.api_core.exceptions import NotFound
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery

from scaffold.shared.exceptions import BackendError

_S = bigquery.SchemaField
TABLES: dict[str, list[bigquery.SchemaField]] = {
    "learning_events": [
        _S("student_id", "STRING"),
        _S("program_id", "STRING"),
        _S("course_id", "STRING"),
        _S("concept_id", "STRING"),
        _S("problem_id", "STRING"),
        _S("hint_level", "INT64"),
        _S("outcome", "STRING"),
        _S("card_ids", "STRING"),
        _S("at", "TIMESTAMP"),
    ],
    "lms_activity": [
        _S("student_id", "STRING"),
        _S("program_id", "STRING"),
        _S("week", "INT64"),
        _S("logins", "INT64"),
        _S("submissions", "INT64"),
        _S("late_submissions", "INT64"),
        _S("avg_quiz", "FLOAT64"),
        _S("tutor_turns", "INT64"),
        _S("esl", "BOOL"),
        _S("withdrew", "BOOL"),
    ],
    "risk_scores": [
        _S("student_id", "STRING"),
        _S("program_id", "STRING"),
        _S("week", "INT64"),
        _S("score", "FLOAT64"),
        _S("reasons", "STRING"),
        _S("model_version", "STRING"),
    ],
    "eval_runs": [
        _S("run_id", "STRING"),
        _S("suite", "STRING"),
        _S("metric", "STRING"),
        _S("value", "FLOAT64"),
        _S("candidate", "STRING"),
        _S("at", "TIMESTAMP"),
    ],
}


class Warehouse:
    """BigQuery access. Calls are blocking in the client library, so they run in a worker thread."""

    def __init__(self, project: str, dataset: str, endpoint: str, max_bytes: int) -> None:
        options = {"api_endpoint": endpoint} if endpoint else None
        credentials = AnonymousCredentials() if endpoint else None
        self._client = bigquery.Client(project=project, credentials=credentials, client_options=options)
        self.project = project
        self.dataset = dataset
        self._max_bytes = max_bytes

    def table(self, name: str) -> str:
        return f"`{self.project}.{self.dataset}.{name}`"

    async def ensure_schema(self) -> None:
        # Look before creating: the emulator answers "already exists" with a 500, which the client
        # library retries for ten minutes instead of treating it as the 409 real BigQuery sends.
        def create() -> None:
            dataset_id = f"{self.project}.{self.dataset}"
            existing = (
                {t.table_id for t in self._client.list_tables(dataset_id)}
                if self._exists(dataset_id)
                else None
            )
            if existing is None:
                self._client.create_dataset(dataset_id)
                existing = set()
            for name, schema in TABLES.items():
                if name not in existing:
                    self._client.create_table(bigquery.Table(f"{dataset_id}.{name}", schema=schema))

        await asyncio.to_thread(create)

    def _exists(self, dataset_id: str) -> bool:
        try:
            self._client.get_dataset(dataset_id)
        except NotFound:
            return False
        return True

    async def insert(self, table: str, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        errors = await asyncio.to_thread(
            self._client.insert_rows_json, f"{self.project}.{self.dataset}.{table}", rows
        )
        if errors:
            raise BackendError(f"insert into {table} failed: {errors[:2]}")

    async def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Run a read query under the byte cap and return plain dict rows."""
        config = bigquery.QueryJobConfig(
            maximum_bytes_billed=self._max_bytes,
            query_parameters=[_param(k, v) for k, v in (params or {}).items()],
        )

        def run() -> list[dict[str, Any]]:
            return [dict(row.items()) for row in self._client.query(sql, job_config=config).result()]

        try:
            return await asyncio.to_thread(run)
        except Exception as exc:
            raise BackendError(str(exc)[:300]) from exc

    async def estimated_bytes(self, sql: str) -> int:
        """Dry-run ``sql``; raises ``BackendError`` with the engine's message when it does not compile."""
        config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
        try:
            job = await asyncio.to_thread(self._client.query, sql, job_config=config)
        except Exception as exc:
            raise BackendError(str(exc)[:300]) from exc
        return int(job.total_bytes_processed or 0)

    async def truncate(self, table: str) -> None:
        await asyncio.to_thread(
            lambda: self._client.query(f"DELETE FROM {self.table(table)} WHERE TRUE").result()
        )


def _param(name: str, value: Any) -> bigquery.ScalarQueryParameter | bigquery.ArrayQueryParameter:
    if isinstance(value, list):
        return bigquery.ArrayQueryParameter(name, "STRING", value)
    kind = "INT64" if isinstance(value, int) else "FLOAT64" if isinstance(value, float) else "STRING"
    return bigquery.ScalarQueryParameter(name, kind, value)
