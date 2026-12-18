from scaffold.agent.pedagogy.grading import is_correct
from scaffold.agent.pedagogy.leak_check import states_answer
from scaffold.courses import INTRO_PYTHON

WHILE = INTRO_PYTHON.problem("p_while_1")
SLICE = INTRO_PYTHON.problem("p_strings_1")
assert WHILE and SLICE


def test_short_answer_counts_as_a_bare_value_whatever_the_verb() -> None:
    assert states_answer("So the loop prints 4 at the end.", WHILE)
    assert states_answer("The answer is `4`.", WHILE)
    assert states_answer("This means n will be incremented, making it 4 after the loop.", WHILE)
    # Conservative on purpose: a harmless mention is held back too.
    assert states_answer("Think about what happens on each of the 4 lines.", WHILE)


def test_short_answer_inside_larger_code_or_numbers_is_not_a_leak() -> None:
    assert not states_answer("The value is 4.5 in this other case", WHILE)
    assert not states_answer("Look at `while n < 4:` again.", WHILE)
    assert not states_answer("There are 14 slides on loops.", WHILE)


def test_long_answer_is_caught_anywhere_in_the_sentence() -> None:
    assert states_answer("Slicing gives you 'def' here.", SLICE)
    assert not states_answer("Slicing stops before the end index.", SLICE)


def test_grading_accepts_quotes_and_spacing_variants() -> None:
    assert is_correct(SLICE, " 'def' ")
    assert not is_correct(SLICE, "de")


def test_quoted_answer_counts_whatever_the_verb() -> None:
    assert states_answer('[S1] tells us that `s[3:6]` evaluates to "def".', SLICE)
    assert states_answer("so it comes out as 'def' here", SLICE)


def test_answer_in_a_code_comment_counts() -> None:
    alias = INTRO_PYTHON.problem("p_alias_1")
    assert alias
    assert states_answer("```python\nb.append(3)\nprint(len(a))  # This will print 3\n```", alias)
    assert not states_answer("```python\nb.append(3)\nprint(len(a))\n```", alias)
