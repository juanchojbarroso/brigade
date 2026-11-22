from typing import NoReturn

from fastapi import HTTPException, status


def current_user() -> NoReturn:
    """Dependency every non-public route must use (enforced by tests/test_route_coverage.py).

    shortcut: always 401 (fails closed) until slice 1 implements real auth.
    """
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
