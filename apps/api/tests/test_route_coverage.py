"""Tenant-isolation guard: every route outside the public allowlist must depend on `current_user`."""

import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts
from starlette.routing import BaseRoute

from app.auth import current_user
from app.main import create_app

PUBLIC_ROUTES = {
    ("GET", "/health"),
    ("GET", "/demo/users"),
    ("GET", "/docs"),
    ("GET", "/docs/oauth2-redirect"),
    ("GET", "/redoc"),
    ("GET", "/openapi.json"),
}


def _depends_on_current_user(dependant: Dependant) -> bool:
    return any(d.call is current_user or _depends_on_current_user(d) for d in dependant.dependencies)


def _methods(route: BaseRoute) -> set[str]:
    """HTTP methods of a route; `*` for mounts and websockets, which have none."""
    methods = set(getattr(route, "methods", None) or {"*"})
    # Starlette adds HEAD implicitly to every GET route; it is covered by the GET entry.
    return methods - {"HEAD"} if "GET" in methods else methods


def unprotected_routes(app: FastAPI) -> list[str]:
    """`METHOD path` pairs that are neither public nor guarded. Non-API routes (mounts, raw routes) count as unguarded.

    `iter_route_contexts` flattens included routers, giving the effective path (with prefix)
    and a dependant that includes router-level dependencies.
    """
    return [
        f"{method} {ctx.path}"
        for ctx in iter_route_contexts(app.routes)
        if not (isinstance(ctx.original_route, APIRoute) and _depends_on_current_user(ctx.dependant))
        for method in sorted(_methods(ctx.original_route))
        if (method, ctx.path) not in PUBLIC_ROUTES
    ]


def test_every_non_public_route_requires_current_user() -> None:
    # Arrange
    app = create_app()

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == []


def test_guard_flags_a_route_without_current_user() -> None:
    # Arrange
    app = FastAPI()

    @app.get("/schedules")
    def list_schedules() -> list[str]:
        return []

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == ["GET /schedules"]


def test_guard_flags_an_unguarded_route_inside_an_included_router() -> None:
    # Arrange
    router = APIRouter()

    @router.get("/schedules")
    def list_schedules() -> list[str]:
        return []

    app = FastAPI()
    app.include_router(router, prefix="/v1")

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == ["GET /v1/schedules"]


def test_guard_accepts_current_user_set_on_the_router() -> None:
    # Arrange
    router = APIRouter(dependencies=[Depends(current_user)])

    @router.get("/schedules")
    def list_schedules() -> list[str]:
        return []

    app = FastAPI()
    app.include_router(router)

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == []


def test_guard_accepts_current_user_nested_in_another_dependency() -> None:
    # Arrange
    app = FastAPI()

    def restaurant_scope(user: None = Depends(current_user)) -> None:
        return user

    @app.get("/schedules", dependencies=[Depends(restaurant_scope)])
    def list_schedules() -> list[str]:
        return []

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == []


def test_public_allowlist_only_names_routes_the_app_has_so_it_cannot_hide_a_future_route() -> None:
    # Arrange
    app = create_app()

    # Act
    existing = {(m, ctx.path) for ctx in iter_route_contexts(app.routes) for m in _methods(ctx.original_route)}

    # Assert
    assert existing >= PUBLIC_ROUTES


@pytest.mark.parametrize("path", ["/me", "/demand"])
def test_tenant_routes_are_guarded_by_current_user_not_by_the_allowlist(path: str) -> None:
    # Arrange
    app = create_app()

    # Act
    guarded = {
        (m, ctx.path)
        for ctx in iter_route_contexts(app.routes)
        if isinstance(ctx.original_route, APIRoute) and _depends_on_current_user(ctx.dependant)
        for m in _methods(ctx.original_route)
    }

    # Assert
    assert ("GET", path) in guarded


def test_guard_flags_a_non_public_method_on_a_public_path() -> None:
    # Arrange
    app = FastAPI()

    @app.post("/health")
    def reset_health() -> None:
        return None

    # Act
    unprotected = unprotected_routes(app)

    # Assert
    assert unprotected == ["POST /health"]
