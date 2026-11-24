from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.config import Settings, app_settings
from app.db import get_session
from app.errors import Forbidden, NotAuthenticated
from app.models import Role, User

# auto_error=False: we answer 401 ourselves (HTTPBearer alone would say 403 for a missing header).
bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(app_settings)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    """The caller, from a demo bearer token. Every non-public route depends on it (tests/test_route_coverage.py).

    Gives the tenant (`restaurant_id`) and role. With DEMO_MODE off no token is accepted (fails closed).
    """
    user = None
    if settings.demo_mode and credentials is not None:
        user = session.exec(select(User).where(User.demo_token == credentials.credentials)).first()
    if user is None:
        raise NotAuthenticated()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def current_manager(user: CurrentUser) -> User:
    """The caller, who must be a manager (403 otherwise). Manager-only routes depend on this, not `current_user`."""
    if user.role != Role.manager:
        raise Forbidden()
    return user


CurrentManager = Annotated[User, Depends(current_manager)]


def current_worker(user: CurrentUser) -> User:
    """The caller, who must be a worker (403 otherwise). Worker-only routes depend on this, not `current_user`."""
    if user.role != Role.worker:
        raise Forbidden()
    return user


CurrentWorker = Annotated[User, Depends(current_worker)]


@dataclass(frozen=True)
class WorkerIdentity:
    """Who a worker is, from the token only: their restaurant and the one staff member they are."""

    restaurant_id: int
    staff_member_id: int


def current_worker_identity(worker: CurrentWorker) -> WorkerIdentity:
    # A worker is exactly one staff member (a database check); if that ever fails, refuse rather than guess (X-SEC-05).
    if worker.staff_member_id is None:
        raise Forbidden()
    return WorkerIdentity(restaurant_id=worker.restaurant_id, staff_member_id=worker.staff_member_id)


CurrentWorkerIdentity = Annotated[WorkerIdentity, Depends(current_worker_identity)]
