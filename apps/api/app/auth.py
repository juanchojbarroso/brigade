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
