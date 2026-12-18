# ADR-0015 — Weighted hybrid retrieval, reranker off by default

- **Date:** 2026-12-18 · **Status:** Accepted
- **Context:** The design called for vector + BM25 search, fused by reciprocal rank, then a cross-encoder reranker.
- **Evidence:** On 27 golden questions over the MIT slides (J-011), equal-weight fusion and every reranker tried scored below vector search alone on recall@5. The MiniLM reranker added about 740 ms at p50.
- **Decision:** Keep both searches, run them in parallel, fuse with BM25 weighted 0.1 (`retrieval.keyword_weight`), and leave reranking off (`retrieval.rerank=false`). Result: recall@5 0.914, MRR 0.890, p50 35 ms.
- **Rationale:** BM25 still helps exact-term questions (function names, operators) without drowning the vector ranking; the measured numbers decide.
- **Revisit when:** The corpus changes shape (long prose readings, many courses), or a reranker trained on code and slides is available. Rerun `scripts/eval_retrieval.py` first.
