"""Sign-in for the local demo users, and who the caller is."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from scaffold.presentation.auth.tokens import DEMO_USERS, current_scope, issue
from scaffold.presentation.resources import AppResources, get_resources
from scaffold.shared.scope import Scope

router = APIRouter(prefix="/api")


class DevLogin(BaseModel):
    role: str


@router.post("/dev/token")
def dev_token(body: DevLogin, resources: AppResources = Depends(get_resources)) -> dict[str, str]:
    if resources.settings.env != "local":
        raise HTTPException(404)
    scope = DEMO_USERS.get(body.role)
    if scope is None:
        raise HTTPException(400, f"role must be one of {sorted(DEMO_USERS)}")
    return {
        "token": issue(resources.settings.auth, scope),
        "name": scope.display_name,
        "role": scope.role.value,
    }


@router.get("/me")
def me(scope: Scope = Depends(current_scope)) -> dict[str, object]:
    return {"user_id": scope.user_id, "role": scope.role.value, "name": scope.display_name}
