# ADR-0010 — Preference learning (reward model, then DPO), not full RLHF

- **Date:** 2026-12-17 · **Status:** Accepted (design); DPO is a stretch goal
- **Context:** Brief asked for RLHF. Available data: small numbers of instructor rankings and edits. Budget: one GPU.
- **Options:** (1) PPO-based RLHF. (2) Reward model + best-of-n reranking. (3) DPO on an open model. (4) Both 2 and 3, staged.
- **Decision:** Option 4: reward-model reranking first, DPO with LoRA second.
- **Rationale:** Reranking improves the hosted model with no fine-tuning; DPO trains directly on pairs without an RL loop and is far more stable and cheaper than PPO. LearnLM-style work uses reward models; DPO is established for pedagogical alignment on open models.
- **Negative:** Best-of-n multiplies generation cost; DPO on small data may overfit; single-turn pairs may not capture multi-turn tutoring.
- **Communication rule:** Always called "preference learning with a reward model and DPO", never "RLHF" without qualification.
- **Revisit when:** Thousands of multi-turn pairs exist or outcome rewards prove reliable — consider online RL with simulated students.
