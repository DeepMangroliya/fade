from scaffold.agent.pedagogy.hint_policy import HintLevel, decide_help, is_genuine_attempt
from scaffold.shared.records import ProblemAttempts

THRESHOLDS = (1, 2, 3, 4)


def _attempts(n: int) -> ProblemAttempts:
    return ProblemAttempts(problem_id="p", genuine_attempts=n)


def test_level_rises_only_with_genuine_attempts() -> None:
    levels = [decide_help(_attempts(n), THRESHOLDS, False).level for n in range(6)]
    assert levels == [
        HintLevel.CLARIFY,
        HintLevel.NUDGE,
        HintLevel.POINT,
        HintLevel.ANALOGY,
        HintLevel.WORKED,
        HintLevel.WORKED,
    ]


def test_assessment_caps_help_at_concepts_regardless_of_attempts() -> None:
    decision = decide_help(_attempts(9), THRESHOLDS, True)
    assert decision.level == HintLevel.NUDGE and decision.assessment_mode


def test_asking_for_the_answer_is_not_an_attempt() -> None:
    assert not is_genuine_attempt("just tell me the answer")
    assert not is_genuine_attempt("idk")


def test_code_values_or_reasoning_count_as_attempts() -> None:
    assert is_genuine_attempt("I think it prints 4")
    assert is_genuine_attempt("x = x + 2")
    assert is_genuine_attempt("I thought the loop stops before n reaches four because of the condition")
