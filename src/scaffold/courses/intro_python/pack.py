"""Intro to Python, built on MIT OpenCourseWare 6.0001 (Fall 2016) lectures 1-6, CC BY-NC-SA 4.0."""

from __future__ import annotations

from datetime import UTC, datetime

from scaffold.shared.packs import AssessmentWindow, Concept, CoursePack, Problem, SourceDocument

_OCW = (
    "https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016"
)
_LICENCE = "CC BY-NC-SA 4.0, MIT OpenCourseWare, Ana Bell, Eric Grimson, John Guttag"

DOCUMENTS = [
    SourceDocument(
        id="lec1",
        title="Lecture 1: What is computation",
        url=f"{_OCW}/resources/mit6_0001f16_lec1/",
        licence=_LICENCE,
        version="f16",
    ),
    SourceDocument(
        id="lec2",
        title="Lecture 2: Branching and iteration",
        url=f"{_OCW}/resources/mit6_0001f16_lec2/",
        licence=_LICENCE,
        version="f16",
    ),
    SourceDocument(
        id="lec3",
        title="Lecture 3: String manipulation, guess and check, approximation, bisection",
        url=f"{_OCW}/resources/mit6_0001f16_lec3/",
        licence=_LICENCE,
        version="f16",
    ),
    SourceDocument(
        id="lec4",
        title="Lecture 4: Decomposition, abstraction, functions",
        url=f"{_OCW}/resources/mit6_0001f16_lec4/",
        licence=_LICENCE,
        version="f16",
    ),
    SourceDocument(
        id="lec5",
        title="Lecture 5: Tuples, lists, aliasing, mutability, cloning",
        url=f"{_OCW}/resources/mit6_0001f16_lec5/",
        licence=_LICENCE,
        version="f16",
    ),
    SourceDocument(
        id="lec6",
        title="Lecture 6: Recursion and dictionaries",
        url=f"{_OCW}/resources/mit6_0001f16_lec6/",
        licence=_LICENCE,
        version="f16",
    ),
]

CONCEPTS = [
    Concept(
        id="types",
        name="Objects, types and expressions",
        keywords=["scalar", "int", "float", "bool", "type(", "cast", "expression", "operator"],
    ),
    Concept(
        id="variables", name="Variables and binding", keywords=["binding", "variable", "assign", "rebind"]
    ),
    Concept(
        id="branching",
        name="Branching with if/elif/else",
        keywords=["if ", "elif", "else", "branching", "comparison", "indentation"],
    ),
    Concept(id="while_loops", name="while loops", keywords=["while"]),
    Concept(id="for_loops", name="for loops and range", keywords=["for ", "range(", "break"]),
    Concept(
        id="strings",
        name="Strings, indexing and slicing",
        keywords=["string", "slice", "slicing", "index", "len(", "immutable"],
    ),
    Concept(
        id="guess_check",
        name="Guess and check, approximation",
        keywords=["guess", "approximat", "epsilon", "exhaustive enumeration"],
    ),
    Concept(id="bisection", name="Bisection search", keywords=["bisection", "half", "low", "high"]),
    Concept(
        id="functions",
        name="Functions, parameters and return",
        keywords=["def ", "function", "return", "parameter", "argument", "docstring"],
    ),
    Concept(id="scope", name="Variable scope", keywords=["scope", "global", "frame", "environment"]),
    Concept(id="tuples", name="Tuples", keywords=["tuple"]),
    Concept(
        id="lists",
        name="Lists and list operations",
        keywords=["list", "append", "extend", "sort", "remove", "mutable"],
    ),
    Concept(
        id="aliasing",
        name="Mutation, aliasing and cloning",
        keywords=["alias", "clone", "mutation", "side effect"],
    ),
    Concept(
        id="recursion",
        name="Recursion",
        keywords=["recursion", "recursive", "base case", "factorial", "fibonacci", "hanoi", "induction"],
    ),
    Concept(id="dictionaries", name="Dictionaries", keywords=["dictionary", "dict", "key", "value", "memo"]),
]

PROBLEMS = [
    Problem(
        id="p_types_1",
        concept_id="types",
        prompt="What does `print(7 // 2)` print?",
        answer="3",
        worked_solution="`//` is integer division: 7 divided by 2 is 3.5, and the fractional part is dropped, so 3.",
        hints=["Look at the difference between / and // on the slide about operators."],
    ),
    Problem(
        id="p_vars_1",
        concept_id="variables",
        prompt="After `x = 3` then `x = x + 2`, what is `x`?",
        answer="5",
        worked_solution="The right side is evaluated first using the old binding (3 + 2), then x is rebound to 5.",
    ),
    Problem(
        id="p_branch_1",
        concept_id="branching",
        prompt="What does this print?\n```python\nx = 7\nif x % 2 == 0:\n    print('even')\nelse:\n    print('odd')\n```",
        answer="odd",
        worked_solution="7 % 2 is 1, so the condition is False and the else branch prints odd.",
    ),
    Problem(
        id="p_while_1",
        concept_id="while_loops",
        prompt="What is printed?\n```python\nn = 0\nwhile n < 4:\n    n += 1\nprint(n)\n```",
        answer="4",
        worked_solution="n goes 1, 2, 3, 4; when n is 4 the condition n < 4 is False, the loop exits and 4 is printed.",
    ),
    Problem(
        id="p_for_1",
        concept_id="for_loops",
        prompt="What does this print?\n```python\ntotal = 0\nfor i in range(1, 6):\n    total += i\nprint(total)\n```",
        answer="15",
        worked_solution="range(1, 6) gives 1, 2, 3, 4, 5; their sum is 15.",
    ),
    Problem(
        id="p_strings_1",
        concept_id="strings",
        prompt="If `s = 'abcdefgh'`, what is `s[3:6]`?",
        answer="def",
        accepted=["'def'", '"def"'],
        worked_solution="Slicing starts at index 3 ('d') and stops before index 6, so it gives 'def'.",
    ),
    Problem(
        id="p_strings_2",
        concept_id="strings",
        prompt="If `s = 'abcdefgh'`, what is `s[::-1]`?",
        answer="hgfedcba",
        accepted=["'hgfedcba'", '"hgfedcba"'],
        worked_solution="A step of -1 walks the string backwards from the end, giving 'hgfedcba'.",
    ),
    Problem(
        id="p_bisect_1",
        concept_id="bisection",
        prompt="Bisection search over the integers 0 to 1000: at most how many guesses do you need to find any number?",
        answer="10",
        worked_solution="Each guess halves the range: 2^10 = 1024 ≥ 1001, so 10 guesses are enough.",
    ),
    Problem(
        id="p_funcs_1",
        concept_id="functions",
        prompt="What does this print?\n```python\ndef f(x):\n    return x * 2\nprint(f(f(3)))\n```",
        answer="12",
        worked_solution="The inner call f(3) returns 6, then f(6) returns 12.",
    ),
    Problem(
        id="p_scope_1",
        concept_id="scope",
        prompt="What does this print?\n```python\nx = 5\ndef g():\n    x = 1\n    return x\ng()\nprint(x)\n```",
        answer="5",
        worked_solution="The x inside g is a new local binding; the global x stays 5.",
    ),
    Problem(
        id="p_tuples_1",
        concept_id="tuples",
        prompt="If `t = (2, 'mit', 3)`, what is `t[1]`?",
        answer="mit",
        accepted=["'mit'", '"mit"'],
        worked_solution="Indexing starts at 0, so t[1] is the second element, 'mit'.",
    ),
    Problem(
        id="p_alias_1",
        concept_id="aliasing",
        prompt="What does this print?\n```python\na = [1, 2]\nb = a\nb.append(3)\nprint(len(a))\n```",
        answer="3",
        worked_solution="b is an alias for the same list object, so appending through b changes a too: length 3.",
    ),
    Problem(
        id="p_lists_1",
        concept_id="lists",
        prompt="What is `L` after `L = [3, 1, 2]` then `L.sort()`?",
        answer="[1, 2, 3]",
        accepted=["[1,2,3]", "1, 2, 3"],
        worked_solution="sort() mutates the list in place into ascending order: [1, 2, 3].",
    ),
    Problem(
        id="p_rec_1",
        concept_id="recursion",
        prompt="What does `fact(5)` return?\n```python\ndef fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n - 1)\n```",
        answer="120",
        worked_solution="fact(5) = 5*4*3*2*1 = 120; the base case n <= 1 stops the recursion.",
    ),
    Problem(
        id="p_dict_1",
        concept_id="dictionaries",
        prompt="What does this print?\n```python\nd = {'a': 1}\nd['b'] = 2\nd['a'] = 5\nprint(len(d))\n```",
        answer="2",
        worked_solution="Assigning to an existing key replaces its value, so there are two keys: 'a' and 'b'.",
    ),
]

PACK = CoursePack(
    id="intro_python",
    title="Introduction to Programming in Python",
    concepts=CONCEPTS,
    problems=PROBLEMS,
    assessments=[
        AssessmentWindow(
            name="Quiz 2: recursion and dictionaries",
            concept_ids=["recursion", "dictionaries"],
            opens=datetime(2026, 12, 16, tzinfo=UTC),
            closes=datetime(2026, 12, 19, tzinfo=UTC),
        ),
    ],
    documents=DOCUMENTS,
)
