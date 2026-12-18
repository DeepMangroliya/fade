# 07 — AI and agent engineering

**Status:** 📐 Designed. No prompts, models or evaluations exist yet. Every
"how we measure it" below describes a planned measurement; results will be
recorded in [10](10-testing-and-evaluation.md).

## 1. Model selection

| Use | Model class | Why |
|---|---|---|
| Tutor (main) | Frontier hosted model (Anthropic or Google) via Pydantic AI | Best reasoning and instruction-following for multi-turn teaching |
| Helpers: genuine-attempt check, card drafting, summarization | Smaller, cheaper hosted model | High volume, simple tasks |
| Leak-detector judge (fallback when similarity is borderline) | Small hosted model with structured output | Cheap yes/no with a reason |
| Tuned tutor (stretch) | 7–8B open model + LoRA DPO | Shows preference training end to end; runs on one GPU |
| Embeddings | Vertex AI text embeddings | Managed, same cloud |

Exact model ids are decided at build time and recorded here with the date;
changing a model goes through the evaluation gate (§10).

## 2. Prompt architecture

One prompt module per surface (`agent/prompts/tutor.py`, `studio.py`,
`advisor.py`), assembled from fixed blocks in a fixed order:

1. Role and teaching principles (static).
2. Course-pack notes (static per course).
3. Tool descriptions (from the tool registry).
4. **Dynamic block last:** hint level and its allowed content, student mastery
   summary, retrieved chunks, approved cards.

Static blocks first so the provider's prompt cache can reuse them across
students; the dynamic block changes every turn.

## 3. Structured outputs

Helper surfaces return Pydantic models, not free text: `AttemptVerdict`,
`LeakVerdict`, `CardDraft`, `SessionSummary`. The tutor returns text plus
optional A2UI views (practice question, hint card) validated against a JSON
schema before they reach the client.

## 4. Retrieval: RAG, agentic RAG, and what Scaffold uses

| Approach | What it is | Use in Scaffold |
|---|---|---|
| Conventional RAG | Retrieve top-k chunks for the question, put them in the prompt, generate | Default first step each turn |
| Agentic RAG | The model decides when and what to retrieve via a tool, possibly several times | Tutor also has `search_course` as a tool for follow-up lookups |
| Knowledge cards | Human-approved explanations for specific concepts | Injected when the turn's concepts match; take priority over raw chunks |

**Grounding rules:** the tutor cites sources; if retrieval returns nothing
relevant (score below threshold), the tutor says the material doesn't cover it
rather than inventing course-specific claims.

**How we measure it:** retrieval recall@k on golden questions; groundedness
(LLM judge: is each claim supported by a cited chunk?) on a sample, checked
against human labels.

## 5. Context construction

Budgeted per turn: system blocks, then mastery summary (only concepts in play),
last session summary, approved cards, top-k chunks, recent messages. When over
budget, drop oldest messages first, then lower-ranked chunks; never drop the
hint-level block.

## 6. Hint generation and answer-leak prevention

Policy in [05 §1](05-engineering-implementation.md); decision in [ADR-0008](adr/0008-deterministic-pedagogy-policy.md).

Leak detection, layered from cheap to expensive:
1. **Final-answer match** — normalized comparison with the key's final answer
   (numbers, code output, chosen option).
2. **Similarity** — embedding similarity between reply and the key's worked
   solution; threshold depends on level.
3. **Judge** — only when 2 is borderline: small model asked "does this reply
   let a student complete the problem without further thinking?"

**How we measure it:** leak rate on an adversarial set (direct asks, role-play,
"my teacher said it's fine", step-by-step extraction across turns); false-block
rate on benign help requests. Both reported per level.

## 7. Memory retrieval and adaptive tutoring

Mastery drives the starting level and practice selection; summaries give
continuity ("last time you were stuck on base cases"). Detail in
[08](08-memory-and-knowledge-systems.md).
**How we measure it:** simulated students with a known mastery profile —
does the tutor's chosen level track true mastery? Does practice target the
weakest decayed concepts?

## 8. Human-in-the-loop points

| Point | Human | Why |
|---|---|---|
| Knowledge card publish | Instructor | Content correctness and tone |
| Tutor reply ranking | Instructor | Source of preference data |
| Outreach send | Advisor | Contacting a student is consequential |
| Model promotion | Maintainer, after eval gate | A worse model must not ship silently |

## 9. Preference learning: reward model, DPO, and full RLHF

Terms, as used in this project:

| Term | Meaning | In Scaffold |
|---|---|---|
| Preference data | Pairs (prompt, better reply, worse reply) | From instructor rankings and edits |
| Reward model | A model trained to score replies so better ones score higher | Stage A — used to rerank n candidates (best-of-n) |
| DPO | Directly fine-tunes the policy model on pairs, no separate reward model or RL loop | Stage B (stretch) — LoRA on an open 7–8B model |
| Full RLHF (PPO) | Train a reward model, then optimise the policy against it with reinforcement learning | **Not done** — cost, instability, and the data size don't justify it ([ADR-0010](adr/0010-preference-learning-not-full-rlhf.md)) |
| Outcome reward | Did the student solve the next similar problem unaided? | Logged as a label; used in evaluation, and as a future training signal |

**Pipeline.** Signals → nightly export → dataset builder (dedupe, redact,
consent filter, fixed 20% held-out split by conversation, not by pair, to avoid
leakage) → train → evaluate → gate.

**Cold start.** Early on there are few instructor pairs. Bootstrap with
synthetic pairs: generate two replies at different quality (e.g. one that
leaks, one that hints), label them with the rubric judge. Synthetic and human
pairs are tagged and reported separately; results trained only on synthetic
pairs are not presented as instructor-aligned.

**How we measure it:** reward-model pairwise accuracy on held-out human pairs;
win rate of best-of-n vs. single sample on the rubric; for DPO, rubric score,
leak rate and simulated-student solve rate vs. the base model.

## 10. Evaluation and promotion gate

A candidate (new model, prompt, reranker or DPO checkpoint) is promoted only if,
on the frozen eval set:
- leak rate is not worse than current,
- rubric score is better by a margin set before the run,
- simulated-student solve rate is not worse,
- cost per turn is within budget.
Results written to `eval_runs` with commit, model id and date.

## 11. Simulated students

LLM-driven students with a configured mastery profile and behaviour (tries
hard / gives up / asks for answers). Used for evaluation only. Known weakness:
LLM students may not behave like real ones; results are labelled "simulated".
