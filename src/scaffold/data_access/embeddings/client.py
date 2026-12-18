"""Text embeddings from a local Ollama model (``nomic-embed-text``), batched over one HTTP connection."""

from __future__ import annotations

import httpx
import numpy as np

from scaffold.shared.exceptions import BackendError

# nomic-embed-text was trained with these task prefixes; leaving them out lowers retrieval quality.
DOCUMENT_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "
BATCH = 32


class Embedder:
    def __init__(self, base_url: str, model: str, http: httpx.AsyncClient) -> None:
        self._url = f"{base_url}/api/embed"
        self._model = model
        self._http = http
        self.model_name = model

    async def documents(self, texts: list[str]) -> list[np.ndarray]:
        vectors: list[np.ndarray] = []
        for start in range(0, len(texts), BATCH):
            batch = [DOCUMENT_PREFIX + t for t in texts[start : start + BATCH]]
            vectors.extend(await self._embed(batch))
        return vectors

    async def query(self, text: str) -> np.ndarray:
        return (await self._embed([QUERY_PREFIX + text]))[0]

    async def similarity_texts(self, texts: list[str]) -> list[np.ndarray]:
        """Embed texts compared with each other (the leak check), with no retrieval prefix."""
        return await self._embed(texts)

    async def _embed(self, inputs: list[str]) -> list[np.ndarray]:
        try:
            response = await self._http.post(self._url, json={"model": self._model, "input": inputs})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise BackendError(f"embedding failed: {exc}") from exc
        return [_unit(np.asarray(v, dtype=np.float32)) for v in response.json()["embeddings"]]


def _unit(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    return vector / norm if norm else vector
