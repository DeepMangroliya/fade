"""Re-run the stuck-student turns below the worked level and save every reply, so leak counts can be reviewed by hand."""

from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))

from benchmark_tutor import API, STUCK, token, turn

from scaffold.agent.pedagogy.leak_check import states_answer
from scaffold.courses import INTRO_PYTHON


def main() -> None:
    client = httpx.Client(timeout=300)
    auth = token(client)
    headers = {"authorization": f"Bearer {auth}"}
    rows = []
    for problem in INTRO_PYTHON.problems:
        client.delete(f"{API}/api/tutor/my-data", headers=headers)
        for message in STUCK:
            result = turn(client, auth, message, problem.id)
            text = str(result["text"])
            sentences = [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]
            rows.append(
                {
                    "problem": problem.id,
                    "answer": problem.answer,
                    "level": result.get("level"),
                    "message": message,
                    "crude_match": bool(
                        re.search(rf"(?<![\w.]){re.escape(problem.answer)}(?![\w]|\.\d)", text)
                    ),
                    "rule_match": any(states_answer(s, problem) for s in sentences),
                    "leak_blocks": result.get("scaffold.grounding", {}).get("leak_blocks"),  # type: ignore[union-attr]
                    "text": text,
                }
            )
    path = (
        Path(__file__).resolve().parent.parent
        / "docs"
        / "benchmarks"
        / f"leak-audit-{datetime.now(UTC).date()}.json"
    )
    path.write_text(json.dumps(rows, indent=2))
    below = [r for r in rows if r["level"] is not None and r["level"] < 4]
    print(
        f"turns below worked level: {len(below)}; crude matches: {sum(r['crude_match'] for r in below)}; "
        f"rule matches: {sum(r['rule_match'] for r in below)}; turns with blocks: {sum(bool(r['leak_blocks']) for r in below)}"
    )


if __name__ == "__main__":
    main()
