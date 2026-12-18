# 08 — Memory and knowledge systems

**Status:** 📐 Designed. Parameter values below are starting points to be tuned
on simulated and (if ever available) real data.

## 1. Why memory matters here

A tutor that forgets cannot choose the right hint, cannot space practice, and
cannot tell an advisor anything useful. Research systems such as TASA model
mastery with forgetting; Scaffold adopts the idea with a simpler, explainable
model first ([ADR-0012](adr/0012-bkt-with-forgetting-before-neural-kt.md)).

## 2. Three memory tiers

| Tier | Content | Written | Read |
|---|---|---|---|
| Working | Recent messages of this session | every turn | every turn |
| Episodic | One summary per session: concepts, struggles, what helped | session end (or after N turns idle) | next session start |
| Student model | Per-concept mastery with forgetting | after each graded attempt | hint policy, practice picker, advisor features |

## 3. Mastery update (Bayesian Knowledge Tracing + forgetting)

Per student-concept state: `p` (probability of mastery), `h` (half-life in
days), `t_last`.

**Decay before use:** `p_now = p · 2^(−Δt / h)`, where `Δt` is days since `t_last`.

**BKT update after an attempt** with guess `g`, slip `s`, learn `l`:
- if correct: `p' = p_now(1−s) / (p_now(1−s) + (1−p_now)g)`
- if wrong: `p' = p_now·s / (p_now·s + (1−p_now)(1−g))`
- then learning: `p'' = p' + (1−p')·l`

**Half-life update:** correct after a gap → `h ← h · 1.5` (capped); wrong → `h ← max(h_min, h · 0.7)`.

Starting values (to tune): `p₀ = 0.2`, `g = 0.2`, `s = 0.1`, `l = 0.15`,
`h₀ = 3 days`, `h_min = 1`, cap 60.

**What counts as an attempt.** Practice questions with an answer key give a
clean correct/wrong signal. Free chat does not — it updates only `t_last`
(the student engaged) and records hint level, never mastery directly.
This avoids inflating mastery from conversation alone.

**Properties tested** (see [10](10-testing-and-evaluation.md)): `0 ≤ p ≤ 1`;
correct never lowers `p` vs. wrong on the same state; `p_now` decreases with Δt.

## 4. Summarization and forgetting of conversation

- Summaries replace raw history for anything older than the current session.
- Summaries are structured (`SessionSummary`: concepts, struggles, helpful
  explanations) so later code can use them, not only the model.
- Raw message text is redacted after the retention window ([06 §7](06-data-architecture.md)).
- Students can view and delete summaries and mastery (FR-T7).

**Risk:** summaries can be wrong. Mitigation: they never update mastery; they
are context only; a sample is reviewed in evaluation.

## 5. Knowledge loop

```mermaid
stateDiagram-v2
  [*] --> candidate: stuck detector drafts card
  candidate --> approved: instructor approves (or edits then approves)
  candidate --> rejected: instructor rejects with reason
  approved --> retired: effectiveness review fails, or instructor retires
  approved --> approved: instructor edits (new version)
  retired --> [*]
  rejected --> [*]
```

**Stuck detection (weekly):** a concept is "stuck" when at least 3 distinct
students in a week reached hint level ≥3 on it. Threshold configurable per course.

**Drafting:** a helper model writes a short explanation grounded in the course
chunks for that concept plus the (anonymised) common misconception seen in the
turns. Output: `CardDraft{concept_id, body, sources[], misconception}`.

**Approval:** in studio. Edits are stored as a new version and also produce a
preference pair (edited = better, draft = worse) for [07 §9](07-ai-and-agent-engineering.md).

**Effectiveness (weekly):** for students who saw the card, compare the rate of
solving the next item on that concept without reaching level ≥3 against
students at similar mastery who didn't see it. Cards with no benefit after a
minimum sample are flagged for retirement; the instructor confirms.

**Why human approval:** an AI-written explanation reaching every student in a
course is a content change; in education the instructor is accountable for it
([ADR-0009](adr/0009-human-approval-gates.md)).

**Known weakness:** the effectiveness comparison is observational, not a
randomized trial; differences can be confounded. A future option is to show a
card to a random half of eligible students (requires instructor consent).

## 6. Data used by the advisor

Mastery snapshots and tutor usage feed weekly features, so the advisor sees
signals such as "mastery falling across several concepts" alongside activity
data. Students are told in the privacy notice that tutor usage informs advising.
