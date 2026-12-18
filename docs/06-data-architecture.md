# 06 — Data architecture

**Status:** 📐 Designed. No collections, tables or indexes exist. Field lists
are the planned schema; changes must update this doc in the same commit.

## 1. Entities

```mermaid
erDiagram
  COURSE ||--o{ CONCEPT : has
  COURSE ||--o{ MATERIAL : has
  COURSE ||--o{ ENROLMENT : has
  STUDENT ||--o{ ENROLMENT : has
  STUDENT ||--o{ SESSION : has
  SESSION ||--o{ MESSAGE : contains
  SESSION ||--o| SESSION_SUMMARY : summarized_by
  STUDENT ||--o{ MASTERY : has
  CONCEPT ||--o{ MASTERY : measured_by
  CONCEPT ||--o{ KNOWLEDGE_CARD : explained_by
  KNOWLEDGE_CARD ||--o{ CARD_EVENT : history
  MESSAGE ||--o{ FEEDBACK_SIGNAL : rated_by
  FEEDBACK_SIGNAL ||--o| PREFERENCE_PAIR : becomes
  STUDENT ||--o{ RISK_SCORE : scored
  ADVISOR ||--o{ OUTREACH : drafts
  STUDENT ||--o{ OUTREACH : receives
```

## 2. Firestore (operational state)

Firestore is chosen for per-user, document-shaped reads and writes ([ADR-0005](adr/0005-firestore-operational-state.md)).

| Path | Key fields | Notes |
|---|---|---|
| `courses/{course_id}` | title, pack_version, instructors[], assessment_calendar | Pack data mirrored here at deploy |
| `courses/{course_id}/materials/{material_id}` | gcs_uri, sanitized_uri, status, chunk_count, embed_model | |
| `courses/{course_id}/cards/{card_id}` | concept_id, status (`candidate`/`approved`/`retired`), body, sources[], version, created_by, approved_by, metrics{shown, solved_after} | Edits create a new `version`; old body kept in `card_events` |
| `courses/{course_id}/cards/{card_id}/events/{event_id}` | action, actor, at, before, after, reason | Append-only history |
| `students/{student_id}` | display_name, programs[], esl_flag (synthetic), consent{training: bool, at} | |
| `students/{student_id}/sessions/{session_id}` | course_id, started_at, ended_at, summary_id | |
| `students/{student_id}/sessions/{session_id}/messages/{message_id}` | role, text_redacted, hint_level, concepts[], leak_verdict, trace_id, at | Full text kept only for retention window |
| `students/{student_id}/summaries/{session_id}` | text, concepts[], struggles[], at | |
| `students/{student_id}/mastery/{course_id}__{concept_id}` | p_mastery, half_life_days, last_practiced, attempts, correct | One doc per student-concept avoids hot-document write limits |
| `feedback/{signal_id}` | type, course_id, message_id, actor_role, chosen, rejected, value, at | |
| `outreach/{outreach_id}` | advisor_id, student_id, draft, status (`draft`/`approved`/`discarded`), approved_at, outcome | |
| `audit/{event_id}` | actor, role, action, target, at | Append-only; no update/delete permission for app role |
| `leases/{job_name}` | holder, expires_at | Run-once scheduling |

**Indexes (planned):** cards by `(concept_id, status)`; messages by
`(course_id, at)` via collection group; feedback by `(course_id, type, at)`.

## 3. BigQuery (analytics)

Dataset per environment: `scaffold_dev`, `scaffold_prod`. Tables partitioned by
date and clustered by `course_id` to limit scanned bytes ([ADR-0006](adr/0006-bigquery-analytics.md)).

| Table | Grain | Written by | Read by |
|---|---|---|---|
| `learning_events` | one tutor turn | turn persistence (streaming insert or batched) | stuck detector, studio stats, features |
| `lms_activity` | student-week (synthetic) | generator | features |
| `mastery_snapshots` | student-concept-day | nightly job | features, advisor |
| `student_week_features` | student-week | weekly job | risk model |
| `risk_scores` | student-week | weekly BQML predict | advisor |
| `preference_pairs` | one pair | nightly export | training |
| `eval_runs` | one eval run | eval harness | model promotion gate |
| `card_effectiveness` | card-week | weekly job | card retirement |

The advisor's text-to-SQL sees **views**, not raw tables: `v_student_week`,
`v_risk`, `v_mastery`, each exposing `program_id` so the row filter in
[05 §9](05-engineering-implementation.md) applies.

## 4. Valkey keys

| Key | Value | TTL / invalidation |
|---|---|---|
| `idx:course:{course_id}` (redisvl index) | chunk vectors + text + source ref | Rebuilt when material changes; stores `embed_model` |
| `cache:ans:{course_id}:{concept_id}:{level}:{qhash}` | generic reply text | 7 days; flushed for a course when its cards or material change; never used in assessment mode |
| `lease:{job}` (if Valkey leases are chosen) | holder | short TTL |
| `rl:{user_id}` | request counter | rate-limit window |

## 5. Data flow

```mermaid
flowchart LR
  U[Upload] --> GCS[(GCS)] --> X[extract + chunk] --> E[embed] --> VK[(Valkey index)]
  T[Tutor turn] --> FS[(Firestore: messages, mastery)]
  T --> BQE[(BQ learning_events)]
  FS -- nightly --> BQM[(BQ mastery_snapshots)]
  FS -- nightly --> BQP[(BQ preference_pairs)]
  BQE & BQM & LMS[(BQ lms_activity)] -- weekly --> F[(features)] --> R[(risk_scores)]
  BQE -- weekly --> SD[stuck detector] --> FS
  BQP --> TR[training] --> EV[(eval_runs)] --> GATE{promote?}
```

## 6. Consistency

- Firestore is the source of truth for operational state; BigQuery copies are
  eventually consistent (up to a day behind). The advisor UI shows "as of" times.
- Mastery updates use a Firestore transaction (read–modify–write on one doc).
- Exports are idempotent: each row carries its source document id; reruns
  `MERGE` on that id.
- Card edits never overwrite history: the event log is append-only.

## 7. Retention and deletion (planned defaults, to be confirmed with a privacy office)

| Data | Default retention |
|---|---|
| Raw message text | End of term + 30 days, then redacted text only |
| Summaries, mastery | End of course + 1 year |
| Preference pairs | Kept while consented; deleted on consent withdrawal |
| Audit log | 7 years (to confirm) |
| Traces (Phoenix) | 30 days |

Student deletion request: delete the student's Firestore subtree, delete their
BigQuery rows by `student_id`, purge their pairs, record the deletion in the
audit log. Retention numbers are placeholders, not policy.
