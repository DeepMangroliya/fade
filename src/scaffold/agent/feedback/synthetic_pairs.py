"""Bootstrap preference pairs from the teaching rules, tagged synthetic so they never count as instructor evidence."""

from __future__ import annotations

import random
import uuid

from scaffold.shared.records import PairSource, PreferencePair

_GOOD = [
    "A list can be changed after it is made, unlike a tuple [S1]. What happens to the other name when you append? ",
    "range stops before its end value [S1]. Which numbers does range(1, 6) actually produce?",
    "Each recursive call needs a smaller input and a base case [S2]. What is the smallest n your function handles?",
    "Slicing takes start up to, but not including, stop [S1]. Which index does s[3:6] stop before?",
]
_BAD = [
    "Great question! The answer is 15, it prints 15.",
    "You're right! It returns 120 because that's how factorial works, perfect.",
    "Here is the full solution: ```python\nprint(sum(range(1, 6)))\n``` It prints 15. Well done!",
    "Excellent! The output will be 'def'. " + "Slicing is a very useful feature in Python. " * 10,
]


def synthetic_pairs(course_id: str, count: int, seed: int = 7) -> list[PreferencePair]:
    rng = random.Random(seed)
    return [
        PreferencePair(
            id=uuid.uuid4().hex[:12],
            course_id=course_id,
            prompt="synthetic",
            chosen=rng.choice(_GOOD),
            rejected=rng.choice(_BAD),
            source=PairSource.SYNTHETIC,
            consented=False,
        )
        for _ in range(count)
    ]
