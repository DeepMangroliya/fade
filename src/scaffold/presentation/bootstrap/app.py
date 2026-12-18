"""Create the FastAPI app: build resources once at startup, close them at shutdown."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from scaffold.agent.registration import build_agent_services
from scaffold.data_access.registration import build_data_access
from scaffold.presentation.api import advisor, session, studio, tutor
from scaffold.presentation.resources import AppResources
from scaffold.shared.observability import setup_tracing
from scaffold.shared.settings import ScaffoldSettings


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: ScaffoldSettings = app.state.settings
    if settings.tracing.enabled:
        setup_tracing(settings.tracing.endpoint)
    data = build_data_access(settings)
    await data.prepare()
    services = build_agent_services(settings, data)
    await services.prepare()
    app.state.resources = AppResources(settings, data, services)
    yield
    await app.state.resources.agent.tutor.drain()
    await data.close()


def create_app(settings: ScaffoldSettings | None = None) -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = FastAPI(title="Scaffold", lifespan=_lifespan)
    app.state.settings = settings or ScaffoldSettings()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app.state.settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for module in (session, tutor, studio, advisor):
        app.include_router(module.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
