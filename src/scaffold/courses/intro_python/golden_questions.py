"""Retrieval evaluation set: questions and the slides (document, page) that answer them."""

from __future__ import annotations

GOLDEN_QUESTIONS: list[tuple[str, set[tuple[str, int]]]] = [
    ("What is the difference between declarative and imperative knowledge?", {("lec1", 10)}),
    ("What are the scalar object types in Python?", {("lec1", 25)}),
    ("How do I convert a float to an int?", {("lec1", 26)}),
    ("Why is x = x + 1 fine in programming but not in math?", {("lec1", 33), ("lec1", 34)}),
    ("What is the difference between = and ==?", {("lec2", 13)}),
    ("How do I get input from the user?", {("lec2", 6)}),
    ("What does range(start, stop, step) do?", {("lec2", 20)}),
    ("What does the break statement do inside a loop?", {("lec2", 21), ("lec2", 22)}),
    ("When should I use a for loop instead of a while loop?", {("lec2", 23)}),
    ("How does string slicing work with a step?", {("lec3", 6), ("lec3", 5)}),
    ("Are strings mutable?", {("lec3", 7)}),
    ("What is guess and check?", {("lec3", 12), ("lec3", 13)}),
    ("How does bisection search find a square root?", {("lec3", 17), ("lec3", 18), ("lec3", 19)}),
    ("What is the difference between return and print?", {("lec4", 20)}),
    ("What happens if a function has no return statement?", {("lec4", 19)}),
    ("What is variable scope?", {("lec4", 16), ("lec4", 17), ("lec4", 18)}),
    ("Can I pass a function as an argument?", {("lec4", 21), ("lec4", 22)}),
    ("What is a tuple and can I change its elements?", {("lec5", 4), ("lec5", 5)}),
    ("How do I add elements to a list?", {("lec5", 11), ("lec5", 12)}),
    ("What is aliasing with lists?", {("lec5", 19), ("lec5", 17)}),
    ("How do I clone a list?", {("lec5", 20)}),
    ("What is the difference between sort and sorted?", {("lec5", 21)}),
    ("What is a base case in recursion?", {("lec6", 17), ("lec6", 33), ("lec6", 12)}),
    ("How does the Towers of Hanoi recursive solution work?", {("lec6", 18), ("lec6", 19), ("lec6", 20)}),
    ("Why is recursive fibonacci inefficient and how do dictionaries help?", {("lec6", 55), ("lec6", 56)}),
    ("What kinds of values can be dictionary keys?", {("lec6", 48)}),
    ("How is a list different from a dictionary?", {("lec6", 49)}),
]
