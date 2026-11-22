from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from app.auth import CurrentUser
from app.config import Settings, get_settings
from app.db import get_session
from app.models import Restaurant, Role, User

router = APIRouter(tags=["users"])


class UserPublic(BaseModel):
    """Who the caller is. No ids or token: the UI only shows it."""

    name: str
    role: Role
    restaurant_name: str


class DemoUserPublic(UserPublic):
    demo_token: str


class DemoUsersPublic(BaseModel):
    data: list[DemoUserPublic]
    count: int


@router.get("/me")
def get_me(user: CurrentUser, session: Annotated[Session, Depends(get_session)]) -> UserPublic:
    restaurant = session.exec(select(Restaurant).where(Restaurant.id == user.restaurant_id)).one()
    return UserPublic(name=user.name, role=user.role, restaurant_name=restaurant.name)


@router.get("/demo/users", responses={404: {"description": "DEMO_MODE is off"}})
def list_demo_users(
    settings: Annotated[Settings, Depends(get_settings)], session: Annotated[Session, Depends(get_session)]
) -> DemoUsersPublic:
    """Public demo switcher: the one token-issuing endpoint X-SEC-01 allows. Lists every seeded user."""
    if not settings.demo_mode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    rows = session.exec(select(User, Restaurant).join(Restaurant).order_by(Restaurant.name, User.role, User.name)).all()
    # shortcut: no limit/offset (X-PAG-01); the seed is a handful of users. Add them if the list grows.
    data = [DemoUserPublic(name=u.name, role=u.role, restaurant_name=r.name, demo_token=u.demo_token) for u, r in rows]
    return DemoUsersPublic(data=data, count=len(data))
