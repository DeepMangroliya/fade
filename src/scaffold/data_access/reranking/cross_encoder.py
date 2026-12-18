"""Rerank retrieval candidates with a small cross-encoder that reads query and passage together."""

from __future__ import annotations

import asyncio

from fastembed.rerank.cross_encoder import TextCrossEncoder


class Reranker:
    """Loads the ONNX model once at startup; scoring runs in a worker thread to keep the event loop free."""

    def __init__(self, model: str) -> None:
        self._model = TextCrossEncoder(model_name=model)

    async def scores(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        return await asyncio.to_thread(lambda: [float(s) for s in self._model.rerank(query, passages)])
