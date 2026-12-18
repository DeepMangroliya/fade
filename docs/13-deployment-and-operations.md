# 13 — Deployment and operations

**Status:** 📐 Designed. There is no repository, `pyproject.toml`, Dockerfile,
CI pipeline or cloud project yet, so nothing here can be reproduced today. The
commands are the planned interface; this doc is rewritten against the real
files at milestone 1.

## 1. Local development (planned)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp env.example .env           # fill in local values; never commit .env
gcloud emulators firestore start --host-port=localhost:8081
docker run -p 6379:6379 valkey/valkey   # vector search needs a search-capable image (see Q-02)
uvicorn scaffold.presentation.bootstrap.main:app --reload --port 8080
```
BigQuery has no local emulator; local runs use a personal dev dataset.
Phoenix runs locally (`phoenix serve`) for traces.

## 2. Configuration

All settings in `shared/settings/` as pydantic-settings models, overridable by
environment variables (`SCAFFOLD_` prefix). Defaults point at production
values; invalid values fail at startup. Secrets come from Secret Manager in
the cloud and `.env` locally.

## 3. Environments

| Env | Purpose | Data |
|---|---|---|
| local | Development | Emulators + synthetic data |
| dev (GCP project) | Integration tests, demos | Synthetic only |
| prod (GCP project) | Only if a pilot happens | Real data, after privacy review |

Separate GCP projects per environment so IAM and data never mix.

## 4. Build and deploy (planned)

1. GitHub Actions on pull request: the gates in [10 §1](10-testing-and-evaluation.md).
2. On merge to `main`: build image → push to Artifact Registry → deploy to
   Cloud Run dev with a new revision.
3. Promotion to prod: manual approval; traffic split (10% → 100%) on the new
   revision.
4. Infrastructure as code (Terraform) for Firestore, BigQuery datasets,
   Memorystore, buckets, service accounts — 🗓️ planned.

## 5. Monitoring and tracing

- **Traces:** Phoenix (every turn, tool call and model call).
- **Logs:** structured JSON to Cloud Logging with trace id; no raw student text in logs.
- **Metrics / alerts (planned):** error rate, p95 latency, token spend per
  course per day, leak-detector block rate (sudden change = model or prompt
  regression), job failures.

## 6. Rollback, backup, recovery

- **Rollback:** route traffic back to the previous Cloud Run revision; model or
  prompt changes are config flags, so they roll back without a deploy.
- **Backup:** Firestore scheduled exports to GCS; BigQuery time travel (7 days)
  plus table snapshots for training datasets; vector index rebuildable from GCS.
- **Recovery targets:** to be set when there is a pilot.

## 7. Runbooks

Templates and planned runbooks are listed in [runbooks/README.md](runbooks/README.md).
