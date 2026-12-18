# Runbooks

No runbooks yet — there is no running system. Planned, written when the
matching feature ships:

| Runbook | Written at |
|---|---|
| Tutor is slow or erroring (LLM provider issues) | M3 |
| Leak-detector block rate changed suddenly | M3 |
| Re-index a course after material changes | M2 |
| Scheduled job failed or ran twice | M5 |
| Roll back a model or prompt change | M6 |
| Handle a student data-deletion request | M4 |
| Token spend spike | M9 |

Template:

```
# <Symptom>
Signals: <alert / dashboard / trace query>
Impact: <who is affected>
Diagnose: <numbered steps>
Mitigate: <fastest safe action>
Fix: <permanent fix>
Verify: <how to confirm>
Follow-up: <journal entry, ADR if a decision changed>
```
