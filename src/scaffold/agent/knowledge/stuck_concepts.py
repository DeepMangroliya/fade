"""Find concepts where students keep needing high-level hints: the places a new explanation would help most."""

from __future__ import annotations

from dataclasses import dataclass

from scaffold.data_access.bigquery.client import Warehouse

# Events at hint level 2 or above mean the student needed more than a nudge.
HIGH_HINT_LEVEL = 2


@dataclass(frozen=True)
class StuckConcept:
    concept_id: str
    students: int
    high_hint_turns: int


async def stuck_concepts(warehouse: Warehouse, course_id: str, limit: int = 5) -> list[StuckConcept]:
    sql = f"""
        SELECT concept_id, COUNT(DISTINCT student_id) AS students, COUNT(*) AS turns
        FROM {warehouse.table("learning_events")}
        WHERE course_id = @course AND concept_id != '' AND hint_level >= {HIGH_HINT_LEVEL}
        GROUP BY concept_id ORDER BY turns DESC LIMIT {int(limit)}"""
    rows = await warehouse.query(sql, {"course": course_id})
    return [StuckConcept(r["concept_id"], int(r["students"]), int(r["turns"])) for r in rows]
