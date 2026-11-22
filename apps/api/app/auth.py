from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.config import Settings, get_settings
from app.db import get_session
from app.models import User

# auto_error=False: we answer 401 ourselves (HTTPBearer alone would say 403 for a missing header).
bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
    session: Annotated[Session, Depends(get_session)],
) -> User:
    """The caller, from a demo bearer token. Every non-public route depends on it (tests/test_route_coverage.py).

    Gives the tenant (`restaurant_id`) and role. With DEMO_MODE off no token is accepted (fails closed).
    """
    user = None
    if settings.demo_mode and credentials is not None:
        user = session.exec(select(User).where(User.demo_token == credentials.credentials)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(current_user)]
