"""Release streamed model text one sentence at a time, so each sentence can be checked before the student sees it."""

from __future__ import annotations

import re

_BOUNDARY = re.compile(r"(?<=[.!?:])\s+|\n")
FENCE = "```"


class SentenceBuffer:
    """Collects deltas; ``feed`` returns the sentences completed so far, ``flush`` the remainder."""

    def __init__(self) -> None:
        self._pending = ""

    def feed(self, delta: str) -> list[str]:
        self._pending += delta
        out: list[str] = []
        while (end := self._next_release()) is not None:
            out.append(self._pending[:end])
            self._pending = self._pending[end:]
        return out

    def flush(self) -> str:
        rest, self._pending = self._pending, ""
        return rest

    def _next_release(self) -> int | None:
        """End of the next releasable piece: a sentence, or a whole code block once it closes."""
        match = _BOUNDARY.search(self._pending)
        if match is None:
            return None
        if self._pending[: match.start()].count(FENCE) % 2 == 0:
            return match.end()
        # Splitting a code block on "." or newlines would break the code, so wait for its closing fence.
        close = self._pending.find(FENCE, self._pending.find(FENCE) + len(FENCE))
        line_end = self._pending.find("\n", close + len(FENCE)) if close != -1 else -1
        return line_end + 1 if line_end != -1 else None
