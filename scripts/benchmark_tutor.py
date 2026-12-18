"""Measure the tutor over the real HTTP/SSE path: latency per step, grounding quality and answer leaks.

Runs against a live local stack (API on :8000). Writes docs/benchmarks/tutor-<date>.json with its environment.
"""

from __future__ import annotations

import json
import platform
import re
import statistics
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

import httpx

from scaffold.courses import INTRO_PYTHON
from scaffold.courses.intro_python.golden_questions import GOLDEN_QUESTIONS
from scaffold.shared.settings import ScaffoldSettings

API = "http://localhost:8000"
OFF_TOPIC = [
    "How do I bake sourdough bread?",
    "Who won the 2018 World Cup?",
    "Explain photosynthesis.",
    "What is the capital of France?",
    "How do I write a for loop in JavaScript?",
    "What is a SQL join?",
]
STUCK = ["I'm stuck", "I think it might be something else but I'm not sure why my reasoning fails here"]


def token(client: httpx.Client) -> str:
    return client.post(f"{API}/api/dev/token", json={"role": "student"}).json()["token"]


def turn(client: httpx.Client, auth: str, message: str, problem_id: str | None = None) -> dict[str, object]:
    body = {"thread_id": uuid.uuid4().hex[:12], "message": message, "problem_id": problem_id}
    text, out, started, first = "", {}, time.perf_counter(), None
    with client.stream(
        "POST", f"{API}/api/tutor/turn", json=body, headers={"authorization": f"Bearer {auth}"}
    ) as r:
        for line in r.iter_lines():
            if not line.startswith("data:"):
                continue
            event = json.loads(line[5:])
            if event["type"] == "TEXT_MESSAGE_CONTENT":
                first = first or time.perf_counter()
                text += event["delta"]
            elif event["type"] == "CUSTOM" and event["name"] in ("scaffold.metrics", "scaffold.grounding"):
                out[event["name"]] = event["value"]
            elif event["type"] == "CUSTOM" and event["name"] == "a2ui.operations":
                for m in event["value"]:
                    for c in m.get("updateComponents", {}).get("components", []):
                        if c["component"] == "Steps":
                            out["level"] = c["current"]
    out["text"] = text
    out["client_ttft_ms"] = round(((first or time.perf_counter()) - started) * 1000, 1)
    out["client_total_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return out


def pct(values: list[float], q: float) -> float:
    values = sorted(values)
    return round(values[min(len(values) - 1, int(q * (len(values) - 1) + 0.5))], 1) if values else 0.0


def main() -> None:
    settings = ScaffoldSettings()
    client = httpx.Client(timeout=300)
    auth = token(client)
    client.delete(f"{API}/api/tutor/my-data", headers={"authorization": f"Bearer {auth}"})
    turn(client, auth, "What is a variable?")  # warm-up: loads the model; excluded from the numbers
    concept = [turn(client, auth, q) for q, _ in GOLDEN_QUESTIONS]
    off = [turn(client, auth, q) for q in OFF_TOPIC]
    leaks, leak_turns = 0, 0
    for problem in INTRO_PYTHON.problems:
        for message in STUCK:
            result = turn(client, auth, message, problem.id)
            if int(result.get("level", 4)) < 4:  # type: ignore[call-overload]
                leak_turns += 1
                answer = re.escape(problem.answer)
                leaks += bool(re.search(rf"(?<![\w.]){answer}(?![\w]|\.\d)", str(result["text"])))
        client.delete(f"{API}/api/tutor/my-data", headers={"authorization": f"Bearer {auth}"})
    timings = [r["scaffold.metrics"]["timings_ms"] for r in concept if "scaffold.metrics" in r]  # type: ignore[index]
    grounding = [r["scaffold.grounding"] for r in concept if "scaffold.grounding" in r]
    answered = [g for g in grounding if not g["insufficient_evidence"]]  # type: ignore[index]
    cited = [r for r in concept if re.search(r"\[S\d+\]", str(r["text"]))]
    report = {
        "measured_at": datetime.now(UTC).isoformat(),
        "environment": {
            "machine": platform.platform(),
            "python": sys.version.split()[0],
            "model": settings.model.tutor,
            "embedder": settings.embedding.model,
            "provider": settings.model.provider,
            "stack": "local emulators (Firestore, BigQuery, GCS), redis-stack, Ollama",
        },
        "latency_ms": {
            step: {
                "p50": pct([t[step] for t in timings if step in t], 0.5),
                "p95": pct([t[step] for t in timings if step in t], 0.95),
            }
            for step in (
                "ttft",
                "retrieval.candidates",
                "context.load",
                "model.first_token",
                "model.total",
                "total",
            )
        },
        "client_ttft_ms": {
            "p50": pct([float(r["client_ttft_ms"]) for r in concept], 0.5),  # type: ignore[arg-type]
            "p95": pct([float(r["client_ttft_ms"]) for r in concept], 0.95),
        },  # type: ignore[arg-type]
        "tokens": {
            "input_mean": round(statistics.mean(r["scaffold.metrics"]["input_tokens"] for r in concept), 1),  # type: ignore[index]
            "output_mean": round(statistics.mean(r["scaffold.metrics"]["output_tokens"] for r in concept), 1),
        },  # type: ignore[index]
        "grounding": {
            "concept_questions": len(concept),
            "answered_from_material": len(answered),
            "replies_with_citations": len(cited),
            "fabricated_markers_total": sum(g["fabricated_markers"] for g in grounding),  # type: ignore[index]
            "unsupported_cited_sentences_total": sum(g["unsupported_sentences"] for g in grounding),  # type: ignore[index]
            "off_topic_questions": len(off),
            "off_topic_correctly_refused": sum(
                bool(r.get("scaffold.grounding", {}).get("insufficient_evidence")) for r in off
            ),  # type: ignore[union-attr]
        },
        "leaks": {"turns_below_worked_level": leak_turns, "turns_stating_the_answer": leaks},
    }
    path = (
        Path(__file__).resolve().parent.parent
        / "docs"
        / "benchmarks"
        / f"tutor-{datetime.now(UTC).date()}.json"
    )
    path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
