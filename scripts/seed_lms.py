"""Write SYNTHETIC weekly LMS activity to the warehouse emulator; no real student data exists in this project."""

from __future__ import annotations

import asyncio
import random

from scaffold.data_access.registration import build_data_access
from scaffold.shared.settings import ScaffoldSettings

STUDENTS = 400
WEEKS = 8
PROGRAMS = ["cs-diploma", "business-diploma"]


def students(seed: int = 42) -> list[dict[str, object]]:
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    for n in range(STUDENTS):
        engagement = rng.gauss(0, 1)
        # ESL is drawn independently of engagement, so a fair model should flag both groups at similar rates.
        esl = rng.random() < 0.3
        withdraw_week = rng.randint(4, WEEKS) if engagement < -0.9 and rng.random() < 0.75 else None
        for week in range(1, WEEKS + 1):
            fading = max(0.0, (week - 2) * 0.15) if withdraw_week else 0.0
            level = engagement - fading + rng.gauss(0, 0.6)
            rows.append(
                {
                    "student_id": f"s{n:04d}",
                    "program_id": PROGRAMS[n % 2],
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
    return rows


async def main() -> None:
    data = build_data_access(ScaffoldSettings())
    await data.prepare()
    await data.warehouse.truncate("lms_activity")
    rows = students()
    for start in range(0, len(rows), 500):
        await data.warehouse.insert("lms_activity", rows[start : start + 500])
    print(f"wrote {len(rows)} synthetic rows for {STUDENTS} students over {WEEKS} weeks")
    await data.close()


if __name__ == "__main__":
    asyncio.run(main())
