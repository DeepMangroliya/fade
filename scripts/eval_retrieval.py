"""Measure retrieval on the golden questions: vector, keyword, fused, and fused + reranked."""

from __future__ import annotations

import asyncio
import json
import statistics
import time
from datetime import UTC, datetime

from scaffold.agent.retrieval.hybrid_search import HybridSearch, reciprocal_rank_fusion
from scaffold.courses.intro_python.golden_questions import GOLDEN_QUESTIONS
from scaffold.data_access.registration import build_data_access
from scaffold.shared.evidence import Passage
from scaffold.shared.settings import ScaffoldSettings

K = 5


def hit(p: Passage, expected: set[tuple[str, int]]) -> bool:
    return (p.document_id, p.page) in expected


def metrics(ranked: list[Passage], expected: set[tuple[str, int]]) -> tuple[float, float, float]:
    top = ranked[:K]
    hits = [hit(p, expected) for p in top]
    found = {(p.document_id, p.page) for p in top} & expected
    recall = len(found) / len(expected)
    precision = sum(hits) / K
    rr = next((1 / i for i, h in enumerate(hits, 1) if h), 0.0)
    return recall, precision, rr


async def main() -> None:
    settings = ScaffoldSettings()
    data = build_data_access(settings)
    search = HybridSearch(data.index, data.embedder, data.reranker, settings.retrieval)
    cfg = settings.retrieval
    results: dict[str, list[tuple[float, float, float]]] = {
        m: [] for m in ("vector", "keyword", "fused", "fused+rerank", "production")
    }
    latency: list[float] = []
    for question, expected in GOLDEN_QUESTIONS:
        vector = await data.index.by_vector(
            "intro_python", await data.embedder.query(question), cfg.candidates
        )
        keyword = await data.index.by_keywords("intro_python", question, cfg.candidates)
        fused = reciprocal_rank_fusion([vector, keyword], cfg.rrf_k, weights=[1.0, 1.0])
        start = time.perf_counter()
        production = (await search.search("intro_python", question)).passages
        latency.append((time.perf_counter() - start) * 1000)
        scores = await data.reranker.scores(question, [f"{p.section}\n{p.text}" for p in fused[:20]])
        reranked = [p for _, p in sorted(zip(scores, fused[:20], strict=True), key=lambda t: -t[0])]
        for name, ranked in (
            ("vector", vector),
            ("keyword", keyword),
            ("fused", fused),
            ("fused+rerank", reranked),
            ("production", production),
        ):
            results[name].append(metrics(ranked, expected))
            if name == "production" and not any(hit(p, expected) for p in ranked[:K]):
                print("MISS:", question, "->", [(p.document_id, p.page) for p in ranked[:K]])
    summary = {
        name: {
            f"recall@{K}": round(statistics.mean(r for r, _, _ in rows), 3),
            f"precision@{K}": round(statistics.mean(p for _, p, _ in rows), 3),
            "mrr": round(statistics.mean(rr for _, _, rr in rows), 3),
        }
        for name, rows in results.items()
    }
    summary["latency_ms"] = {
        "p50": round(statistics.median(latency), 1),
        "p95": round(sorted(latency)[int(0.95 * (len(latency) - 1))], 1),
    }
    print(json.dumps(summary, indent=2))
    stamp = datetime.now(UTC).isoformat()
    await data.warehouse.insert(
        "eval_runs",
        [
            {
                "run_id": stamp,
                "suite": "retrieval",
                "metric": f"{name}.{metric}",
                "value": value,
                "candidate": "baseline",
                "at": stamp,
            }
            for name, values in summary.items()
            if name != "latency_ms"
            for metric, value in values.items()
        ],
    )
    await data.close()


if __name__ == "__main__":
    asyncio.run(main())
