from scaffold.agent.feedback.reward_model import evaluate_gate, train
from scaffold.agent.feedback.synthetic_pairs import synthetic_pairs
from scaffold.shared.records import PairSource


def test_trained_model_prefers_socratic_replies_over_answer_dumps() -> None:
    model = train(synthetic_pairs("c", 40), "v1")
    assert model.score("Which numbers does range(1, 6) produce [S1]?") > model.score(
        "Great! The answer is 15."
    )
    assert model.explain()["states_result"] < 0 < model.explain()["ends_with_question"]


def test_gate_ignores_synthetic_pairs_and_refuses_without_real_evidence() -> None:
    model = train(synthetic_pairs("c", 40), "v1")
    gate = evaluate_gate(model, None, synthetic_pairs("c", 20, seed=1))
    assert not gate.passed and gate.held_out == 0


def test_gate_passes_a_model_that_beats_chance_on_real_pairs() -> None:
    real = [
        p.model_copy(update={"source": PairSource.INSTRUCTOR_RANKING})
        for p in synthetic_pairs("c", 10, seed=3)
    ]
    gate = evaluate_gate(train(synthetic_pairs("c", 40), "v1"), None, real)
    assert gate.passed and gate.candidate_accuracy > 0.5
