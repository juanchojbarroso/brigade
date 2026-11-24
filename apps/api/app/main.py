from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.config import Settings, get_settings
from app.db import make_engine
from app.errors import DEFAULT_ERROR_RESPONSES, install_error_handlers
from app.routes import availability, demand, health, schedule, staffing, team, users
from app.seed import seed


def operation_id(route: APIRoute) -> str:
    """The endpoint function name becomes the OpenAPI operationId (and the TS client method name)."""
    return route.name


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    # Requests and the startup seed both use this engine (read by `get_session`), never a module-level one.
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # The demo data is fake: rebuild it from scratch on every start. Never drop tables outside a demo.
        # shortcut: one process only (concurrent workers would race on drop/create); fine for the demo deploy.
        if settings.demo_mode:
            seed(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="Brigade API",
        generate_unique_id_function=operation_id,
        lifespan=lifespan,
        responses=DEFAULT_ERROR_RESPONSES,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = settings
    app.state.engine = engine
    install_error_handlers(app)
    app.include_router(health.router)
    app.include_router(users.router)
    app.include_router(team.router)
    app.include_router(demand.router)
    app.include_router(staffing.router)
    app.include_router(schedule.router)
    app.include_router(availability.router)
    return app


app = create_app()
