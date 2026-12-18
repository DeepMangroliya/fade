"""Everything the routes need, built once at startup and reached through ``request.app.state.resources``."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from scaffold.agent.registration import AgentServices
from scaffold.data_access.registration import DataAccess
from scaffold.shared.settings import ScaffoldSettings


@dataclass
class AppResources:
    settings: ScaffoldSettings
    data: DataAccess
    agent: AgentServices


def get_resources(request: Request) -> AppResources:
    resources: AppResources = request.app.state.resources
    return resources
