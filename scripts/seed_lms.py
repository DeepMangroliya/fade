"""Write SYNTHETIC college data (students, courses, attendance, assignments, activity) to the warehouse emulator.

No real student data exists in this project.
"""

from __future__ import annotations

import asyncio
import random

from scaffold.data_access.registration import build_data_access
from scaffold.shared.settings import ScaffoldSettings

STUDENTS = 400
WEEKS = 8
PROGRAMS = ["cs-diploma", "business-diploma"]


COURSES = {
    "cs-diploma": [
        ("intro_python", "Introduction to Programming with Python", 4, "hybrid"),
        ("web_dev", "Web Development Fundamentals", 3, "in-person"),
        ("comm_tech", "Communication for Technology", 3, "online"),
    ],
    "business-diploma": [
        ("acct_101", "Financial Accounting I", 4, "in-person"),
        ("mktg_101", "Principles of Marketing", 3, "hybrid"),
        ("comm_bus", "Business Communication", 3, "online"),
    ],
}
PROGRAM_ROWS = [
    {
        "program_id": "cs-diploma",
        "name": "Computer Systems Technician",
        "school": "School of Engineering Technology",
        "credential": "diploma",
        "length_terms": 4,
    },
    {
        "program_id": "business-diploma",
        "name": "Business Administration",
        "school": "Business School",
        "credential": "diploma",
        "length_terms": 4,
    },
]


def synthetic_tables(seed: int = 42) -> dict[str, list[dict[str, object]]]:
    """Every synthetic table, generated from one hidden engagement level per student so they agree."""
    rng = random.Random(seed)
    tables: dict[str, list[dict[str, object]]] = {
        "programs": PROGRAM_ROWS,
        "courses": [
            {"course_id": c, "program_id": p, "title": t, "credits": cr, "delivery": d}
            for p, rows in COURSES.items()
            for c, t, cr, d in rows
        ],
        "students": [],
        "enrollments": [],
        "attendance": [],
        "assignments": [],
        "lms_activity": [],
    }
    for n in range(STUDENTS):
        sid, program = f"s{n:04d}", PROGRAMS[n % 2]
        engagement = rng.gauss(0, 1)
        # ESL is drawn independently of engagement, so a fair model should flag both groups at similar rates.
        esl = rng.random() < 0.3
        withdraw_week = rng.randint(4, WEEKS) if engagement < -0.9 and rng.random() < 0.75 else None
        tables["students"].append(
            {
                "student_id": sid,
                "program_id": program,
                "cohort": "2026-fall",
                "start_term": "2026-fall",
                "international": rng.random() < 0.25,
                "full_time": rng.random() < 0.85,
                "first_generation": rng.random() < 0.35,
                "esl": esl,
            }
        )
        levels = []
        for week in range(1, WEEKS + 1):
            fading = max(0.0, (week - 2) * 0.15) if withdraw_week else 0.0
            level = engagement - fading + rng.gauss(0, 0.6)
            levels.append(level)
            tables["lms_activity"].append(
                {
                    "student_id": sid,
                    "program_id": program,
                    "week": week,
                    "logins": max(0, round(6 + 2.5 * level)),
                    "submissions": max(0, min(3, round(2 + level))),
                    "late_submissions": max(0, round(1 - level + rng.gauss(0, 0.5))),
                    "avg_quiz": round(min(100, max(0, 70 + 12 * level)), 1),
                    "tutor_turns": max(0, round(4 + 3 * level)),
                    "esl": esl,
                    "withdrew": withdraw_week is not None and week >= withdraw_week,
                }
            )
        for course_id, *_ in COURSES[program]:
            base = sum(levels) / len(levels)
            tables["enrollments"].append(
                {
                    "student_id": sid,
                    "program_id": program,
                    "course_id": course_id,
                    "term": "2026-fall",
                    "status": "dropped" if withdraw_week else "active",
                    "final_grade": None,
                }
            )
            for week, level in enumerate(levels, start=1):
                tables["attendance"].append(
                    {
                        "student_id": sid,
                        "program_id": program,
                        "course_id": course_id,
                        "week": week,
                        "sessions_attended": max(0, min(2, round(1.6 + 0.6 * level))),
                        "sessions_scheduled": 2,
                    }
                )
            for k, due in enumerate((2, 4, 6, 8), start=1):
                submitted = rng.random() < 0.55 + 0.2 * levels[due - 1] + 0.3
                tables["assignments"].append(
                    {
                        "student_id": sid,
                        "program_id": program,
                        "course_id": course_id,
                        "assignment_id": f"a{k}",
                        "due_week": due,
                        "submitted": submitted,
                        "late_days": max(0, round(1.5 - levels[due - 1] + rng.gauss(0, 1)))
                        if submitted
                        else 0,
                        "score": round(min(100, max(0, 72 + 10 * base + rng.gauss(0, 8))), 1)
                        if submitted
                        else None,
                    }
                )
    return tables


async def main() -> None:
    data = build_data_access(ScaffoldSettings())
    await data.prepare()
    for table, rows in synthetic_tables().items():
        await data.warehouse.truncate(table)
        for start in range(0, len(rows), 500):
            await data.warehouse.insert(table, rows[start : start + 500])
        print(f"{table}: {len(rows)} synthetic rows")
    await data.close()


if __name__ == "__main__":
    asyncio.run(main())
