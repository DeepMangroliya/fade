# ADR-0006 — BigQuery for analytics, risk model and training data

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Advisor questions, weekly features, risk scoring, card effectiveness and training datasets all scan many students.
- **Options:** (1) BigQuery + BigQuery ML. (2) Postgres analytics. (3) Export to notebooks + scikit-learn.
- **Decision:** BigQuery.
- **Rationale:** Separates analytical scans from operational traffic; SQL target for advisor text-to-SQL; BigQuery ML trains and serves the risk baseline in place.
- **Negative:** Data up to a day behind Firestore; cost risk from careless scans.
- **Mitigations:** Partitioning and clustering; dry run + byte cap on every query; "as of" shown in UI.
- **Revisit when:** Never at this scale; reconsider only if moving off GCP.
