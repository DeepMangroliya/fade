from scaffold.agent.pedagogy.grading import is_correct
from scaffold.agent.pedagogy.leak_check import states_answer
from scaffold.courses import INTRO_PYTHON

WHILE = INTRO_PYTHON.problem("p_while_1")
SLICE = INTRO_PYTHON.problem("p_strings_1")
assert WHILE and SLICE


def test_short_answer_counts_only_when_stated_as_the_result() -> None:
    assert states_answer("So the loop prints 4 at the end.", WHILE)
    assert states_answer("The answer is `4`.", WHILE)
    assert states_answer("Therefore, the output will be 4.", WHILE)
    assert not states_answer("The value is 4.5 in this other case", WHILE)
    assert not states_answer("Think about what happens on each of the 4 lines.", WHILE)


def test_long_answer_is_caught_anywhere_in_the_sentence() -> None:
    assert states_answer("Slicing gives you 'def' here.", SLICE)
    assert not states_answer("Slicing stops before the end index.", SLICE)


def test_grading_accepts_quotes_and_spacing_variants() -> None:
    assert is_correct(SLICE, " 'def' ")
    assert not is_correct(SLICE, "de")
