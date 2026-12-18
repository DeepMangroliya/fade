"""Verify bearer tokens into a Scope; in the local environment, also issue tokens for the demo users."""

from __future__ import annotations

import time

import jwt
from fastapi import Depends, Header, HTTPException, Request

from scaffold.shared.exceptions import NotAllowedError
from scaffold.shared.scope import Role, Scope
from scaffold.shared.settings import AuthCfg

TOKEN_TTL_S = 8 * 3600
# Demo identities for the local stack only; issuing is refused in any other environment.
DEMO_USERS = {
    "student": Scope(
        user_id="sam",
        role=Role.STUDENT,
        display_name="Sam Rivera",
        course_ids=frozenset({"intro_python"}),
        program_ids=frozenset({"cs-diploma"}),
    ),
    "instructor": Scope(
        user_id="prof-lee",
        role=Role.INSTRUCTOR,
        display_name="Prof. Lee",
        course_ids=frozenset({"intro_python"}),
    ),
    "advisor": Scope(
        user_id="advisor-kim",
        role=Role.ADVISOR,
        display_name="Kim Osei",
        program_ids=frozenset({"cs-diploma"}),
    ),
}


def issue(cfg: AuthCfg, scope: Scope) -> str:
    now = int(time.time())
    claims = {
        "sub": scope.user_id,
        "role": scope.role.value,
        "name": scope.display_name,
        "courses": sorted(scope.course_ids),
        "programs": sorted(scope.program_ids),
        "iss": cfg.issuer,
        "aud": cfg.audience,
        "iat": now,
        "exp": now + TOKEN_TTL_S,
    }
    return jwt.encode(claims, cfg.secret, algorithm="HS256")


def verify(cfg: AuthCfg, token: str) -> Scope:
    try:
        claims = jwt.decode(token, cfg.secret, algorithms=["HS256"], audience=cfg.audience, issuer=cfg.issuer)
    except jwt.PyJWTError as exc:
        raise NotAllowedError(f"invalid token: {exc}") from exc
    return Scope(
        user_id=claims["sub"],
        role=Role(claims["role"]),
        display_name=claims["name"],
        course_ids=frozenset(claims["courses"]),
        program_ids=frozenset(claims["programs"]),
    )


def current_scope(request: Request, authorization: str = Header(default="")) -> Scope:
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing bearer token")
    try:
        return verify(request.app.state.resources.settings.auth, authorization.removeprefix("Bearer "))
    except NotAllowedError as exc:
        raise HTTPException(401, str(exc)) from exc


def require(*roles: Role):  # type: ignore[no-untyped-def]
    """Route dependency: the caller's Scope, refused unless it has one of ``roles``."""

    def check(scope: Scope = Depends(current_scope)) -> Scope:
        if scope.role not in roles and scope.role != Role.ADMIN:
            raise HTTPException(403, f"{scope.role.value} cannot use this")
        return scope

    return check
