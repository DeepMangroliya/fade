"""Scaffold configuration: one pydantic-settings model, overridable by ``SCAFFOLD_*`` environment variables.

Defaults point at the local stack (emulators + Ollama); production overrides them in the environment.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelCfg(BaseModel):
    """Which language models answer, and where they run."""

    provider: Literal["ollama", "anthropic"] = "ollama"
    # The 3B model: on a 16 GB laptop the 7B generated 4.4 tokens/s against 10.5-11.2 for the 3B (docs/10).
    tutor: str = "qwen2.5:3b"
    helper: str = "qwen2.5:3b"
    ollama_url: str = "http://localhost:11434/v1"
    # Output tokens per reply; tutoring replies are short by design.
    max_tokens: int = 700
    timeout_s: float = 120.0


class EmbeddingCfg(BaseModel):
    """Text embeddings for retrieval and the leak check."""

    ollama_url: str = "http://localhost:11434"
    model: str = "nomic-embed-text"
    dimensions: int = 768


class GcpCfg(BaseModel):
    """Google Cloud targets; locally these point at emulators."""

    project: str = "scaffold-local"
    dataset: str = "scaffold"
    bucket: str = "scaffold-materials"
    # Set only for emulators; empty means the real Google endpoint.
    bigquery_endpoint: str = "http://localhost:9050"
    storage_endpoint: str = "http://localhost:4443"
    firestore_emulator: str = "localhost:8081"
    # Bytes a single advisor query may scan; protects against runaway cost.
    max_query_bytes: int = 200_000_000


class RetrievalCfg(BaseModel):
    """Hybrid search and grounding thresholds."""

    redis_url: str = "redis://localhost:6379"
    candidates: int = 20  # from each of vector and keyword search
    top_k: int = 5  # passages given to the model
    rrf_k: int = 60  # reciprocal-rank-fusion constant from the original RRF paper
    # Keyword (BM25) list weight in the fusion; set from the retrieval evaluation, see docs/10.
    keyword_weight: float = 0.1
    # Cross-encoder reranking; off because it lowered recall on the slide corpus (docs/10).
    rerank: bool = False
    reranker: str = "Xenova/ms-marco-MiniLM-L-6-v2"
    # Below this best cosine similarity the material is treated as not covering the question.
    min_similarity: float = 0.64
    # A cited sentence must share this much content with its passage to count as supported.
    min_support: float = 0.18


class PedagogyCfg(BaseModel):
    """Hint-ladder thresholds; tuned on evaluation runs."""

    attempts_for_level: tuple[int, int, int, int] = (1, 2, 3, 4)
    leak_similarity: tuple[float, float, float, float, float] = (0.80, 0.82, 0.86, 0.90, 1.01)


class AuthCfg(BaseModel):
    """JWT verification. The local issuer exists only when ``env`` is ``local``."""

    secret: str = Field(default="local-dev-secret-change-me-in-any-real-deployment", repr=False)
    issuer: str = "scaffold-local"
    audience: str = "scaffold"


class TracingCfg(BaseModel):
    """OpenTelemetry export to Phoenix."""

    enabled: bool = True
    endpoint: str = "http://localhost:6006/v1/traces"


class ScaffoldSettings(BaseSettings):
    """All settings. Invalid values fail at startup, not on the first request."""

    model_config = SettingsConfigDict(env_prefix="SCAFFOLD_", env_nested_delimiter="__", env_file=".env")

    env: Literal["local", "dev", "prod"] = "local"
    course_pack: str = "intro_python"
    model: ModelCfg = ModelCfg()
    embedding: EmbeddingCfg = EmbeddingCfg()
    gcp: GcpCfg = GcpCfg()
    retrieval: RetrievalCfg = RetrievalCfg()
    pedagogy: PedagogyCfg = PedagogyCfg()
    auth: AuthCfg = AuthCfg()
    tracing: TracingCfg = TracingCfg()
    cors_origins: list[str] = ["http://localhost:5173"]
