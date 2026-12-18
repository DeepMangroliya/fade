# ADR-0005 — Firestore for operational state

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Per-student sessions, messages, summaries, mastery; per-course cards and review queue; audit log.
- **Options:** (1) Firestore. (2) Cloud SQL Postgres (+ pgvector). (3) MongoDB Atlas.
- **Decision:** Firestore.
- **Rationale:** Access is mostly by student or course key; serverless with no capacity planning; part of the fixed stack.
- **Negative:** No joins; composite indexes needed; per-document write limits. Postgres would have covered relational queries and vectors in one place.
- **Mitigations:** One mastery document per student-concept; analytics go to BigQuery.
- **Revisit when:** Relational queries across entities become common in the online path.
