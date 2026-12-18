# ADR-0011 — Synthetic student data

- **Date:** 2026-12-17 · **Status:** Accepted (design)
- **Context:** Advisor features and risk model need learning-activity data; real records are private and unavailable.
- **Options:** (1) Public education datasets (e.g. open learning-analytics datasets). (2) Synthetic generator with planted patterns. (3) Wait for real data.
- **Decision:** Option 2, with option 1 considered later for validation.
- **Rationale:** Full control of schema and ground truth; no privacy risk; matches the planned BigQuery tables.
- **Negative:** Models will look better than on real data; patterns reflect the author's assumptions.
- **Rule:** Every result from synthetic data is labelled synthetic.
- **Revisit when:** A consented pilot or a suitable public dataset is available.
