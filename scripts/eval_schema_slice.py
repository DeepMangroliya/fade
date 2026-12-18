"""Measure schema search: for each golden advisor question, did the slice include every table the answer needs?"""

from __future__ import annotations

import asyncio
import statistics
import time

from scaffold.agent.advisor.schema_slice import SchemaSlicer
from scaffold.data_access.registration import build_data_access
from scaffold.shared.settings import ScaffoldSettings

# Question -> tables a correct query needs. Written by hand before running the search.
GOLDEN: list[tuple[str, set[str]]] = [
    ("Which students have the highest risk score this week?", {"risk_scores"}),
    ("How many students missed more than two assignments?", {"assignments"}),
    ("Average attendance rate by course", {"attendance"}),
    ("Which courses are delivered online?", {"courses"}),
    ("List international students who withdrew", {"students", "lms_activity"}),
    ("How many first-generation students are flagged at risk?", {"students", "risk_scores"}),
    ("Average assignment score for each course title", {"assignments", "courses"}),
    ("Students with low quiz averages and few logins in week 6", {"lms_activity"}),
    ("Which concepts needed the most hints in the tutor?", {"learning_events"}),
    ("How many students dropped a course this term?", {"enrollments"}),
    (
        "Compare late days on assignments between part-time and full-time students",
        {"assignments", "students"},
    ),
    ("Attendance in week 5 for students with a risk score above 0.7", {"attendance", "risk_scores"}),
    ("How many students are in each program and school?", {"students", "programs"}),
    ("Who used the AI tutor the most last week?", {"lms_activity"}),
]


async def main() -> None:
    settings = ScaffoldSettings()
    data = build_data_access(settings)
    await data.prepare()
    slicer = SchemaSlicer(data.schema_index, data.embedder)
    await slicer.prepare()
    full, recalls, sizes, latencies = 0, [], [], []
    for question, needed in GOLDEN:
        started = time.perf_counter()
        chosen = set((await slicer.select(question)).tables)
        latencies.append((time.perf_counter() - started) * 1000)
        recall = len(needed & chosen) / len(needed)
        recalls.append(recall)
        sizes.append(len(chosen))
        full += recall == 1.0
        mark = "ok  " if recall == 1.0 else "MISS"
        print(f"{mark} {question}\n     needed {sorted(needed)} chose {sorted(chosen)}")
    print(
        f"\nquestions {len(GOLDEN)} | all tables found {full}/{len(GOLDEN)} | mean table recall "
        f"{statistics.mean(recalls):.3f} | mean slice size {statistics.mean(sizes):.2f} of 9 tables | "
        f"p50 {statistics.median(latencies):.0f} ms"
    )
    await data.close()


if __name__ == "__main__":
    asyncio.run(main())
