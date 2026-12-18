"""Who is asking and what they may see; built once per request at the route and passed down."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADVISOR = "advisor"
    ADMIN = "admin"


@dataclass(frozen=True)
class Scope:
    """The caller's identity and reach. Repositories filter by it; it never comes from the request body."""

    user_id: str
    role: Role
    display_name: str
    course_ids: frozenset[str] = frozenset()
    program_ids: frozenset[str] = frozenset()

    def can_teach(self, course_id: str) -> bool:
        return self.role is Role.INSTRUCTOR and course_id in self.course_ids

    def can_study(self, course_id: str) -> bool:
        return self.role in (Role.STUDENT, Role.INSTRUCTOR) and course_id in self.course_ids
