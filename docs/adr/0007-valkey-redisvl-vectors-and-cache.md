# ADR-0007 — Valkey with redisvl for vectors and cache

- **Date:** 2026-12-17 · **Status:** Proposed — pending Q-02
- **Context:** Need vector search over course chunks and a cache, at small scale, fast.
- **Options:** (1) Valkey/Redis + redisvl. (2) Vertex AI Vector Search. (3) pgvector.
- **Decision (proposed):** Option 1.
- **Rationale:** One store for vectors, cache, rate limits; low latency; fixed stack.
- **Open issue:** The managed Valkey offering must support the search features redisvl needs; if not, fall back to a search-capable Redis deployment or Vertex Vector Search.
- **Negative:** Memory cost grows with corpus; semantic caching risks serving one student's level of help to another.
- **Mitigations:** Cache key includes hint level; cache off in assessment mode; index stores embedding model name.
- **Revisit when:** Corpus outgrows memory budget, or Q-02 answers "no".
