from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.auth import CurrentUser, CurrentWorkerIdentity
from app.config import Settings, app_settings
from app.db import get_session
from app.errors import ErrorResponse, NotFound
from app.models import Role, Station
from app.services.users import demo_users, my_staff_member_and_restaurant, restaurant_of

router = APIRouter(tags=["users"])


class UserPublic(BaseModel):
    """Who the caller is. No ids or token: the UI only shows it."""

    name: str
    role: Role
    restaurant_name: str


class MyProfilePublic(BaseModel):
    """A worker's own profile: who they are and where they work. No ids or token: the UI only shows it."""

    name: str
    restaurant_name: str
    station: Station
    weekly_limit: int


class DemoUserPublic(UserPublic):
    demo_token: str


class DemoUsersPublic(BaseModel):
    data: list[DemoUserPublic]
    count: int


@router.get("/me")
def get_me(user: CurrentUser, session: Annotated[Session, Depends(get_session)]) -> UserPublic:
    restaurant = restaurant_of(session, user)
    return UserPublic(name=user.name, role=user.role, restaurant_name=restaurant.name)


@router.get(
    "/me/profile",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a worker (`forbidden`)"},
    },
)
def get_my_profile(worker: CurrentWorkerIdentity, session: Annotated[Session, Depends(get_session)]) -> MyProfilePublic:
    """The caller's name, restaurant, station and weekly limit. Worker only; everything comes from the token.

    The name is the staff member's (what the schedule shows), not `User.name` (what `/me` shows).
    """
    staff_member, restaurant = my_staff_member_and_restaurant(session, worker.restaurant_id, worker.staff_member_id)
    return MyProfilePublic(
        name=staff_member.name,
        restaurant_name=restaurant.name,
        station=staff_member.station,
        weekly_limit=staff_member.weekly_limit,
    )


@router.get("/demo/users", responses={404: {"model": ErrorResponse, "description": "DEMO_MODE is off"}})
def list_demo_users(
    settings: Annotated[Settings, Depends(app_settings)], session: Annotated[Session, Depends(get_session)]
) -> DemoUsersPublic:
    """Public demo switcher: the one token-issuing endpoint X-SEC-01 allows. Lists every seeded user."""
    if not settings.demo_mode:
        raise NotFound()
    rows = demo_users(session)
    # shortcut: no limit/offset (X-PAG-01); the seed is a handful of users. Add them if the list grows.
    data = [DemoUserPublic(name=u.name, role=u.role, restaurant_name=r.name, demo_token=u.demo_token) for u, r in rows]
    return DemoUsersPublic(data=data, count=len(data))
