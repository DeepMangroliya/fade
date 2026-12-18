# ADR-0014 — Local open models and Google emulators for development and demo

- **Date:** 2026-12-18 · **Status:** Accepted
- **Context:** No cloud accounts or paid model keys are available. The project must still use the production stack's client libraries.
- **Options:** (1) Swap in SQLite or DuckDB and a mock model locally. (2) Real Google client libraries against emulators, plus open models through Ollama. (3) Wait for cloud accounts.
- **Decision:** Option 2: Firestore, BigQuery and Cloud Storage emulators, redis-stack for vectors, Phoenix for traces, and Ollama serving `qwen2.5:3b` (chat) and `nomic-embed-text` (embeddings). The model provider is a setting, so a hosted model can replace the local one for a real deployment.
- **Rationale:** The code that runs locally is the code that would run in the cloud; only endpoints change. Measured: the 3B model generated 10.5–11.2 tokens/s against 4.4 for the 7B on the 16 GB laptop (J-012).
- **Negative:** A 3B model follows teaching instructions less reliably and miscomputes answers (J-013), so more of the logic must live in code. The emulators lack BQML and accurate byte estimates.
- **Revisit when:** Cloud credentials exist. Then rerun every benchmark in [10](../10-testing-and-evaluation.md) on the real services before quoting them.
