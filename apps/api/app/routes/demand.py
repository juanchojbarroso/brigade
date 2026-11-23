from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlmodel import Session

from app.auth import CurrentManager
from app.clock import utc_now
from app.db import get_session
from app.domain.demand import DEMAND_WINDOW_WEEKS, HOURS_PER_DAY, DemandLevel, Weekday, demand_heatmap
from app.errors import ErrorResponse
from app.services.demand import visitor_events_for_restaurant

router = APIRouter(tags=["demand"])


class DemandCellPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    hour: int = Field(ge=0, le=HOURS_PER_DAY - 1)
    demand: int = Field(
        ge=0,
        description=f"Demand per week in this weekday and hour: the weighted visitor events of the last "
        f"{DEMAND_WINDOW_WEEKS} weeks divided by {DEMAND_WINDOW_WEEKS}, rounded half up to a whole number.",
    )
    # Heatmap step (DESIGN.md chart-1…5), decided here so the UI only renders it.
    level: DemandLevel


class DemandRowPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: Weekday
    cells: list[DemandCellPublic]


class DemandLevelPublic(BaseModel):
    """One legend entry: the demand values a level covers, both ends included."""

    model_config = ConfigDict(from_attributes=True)

    level: DemandLevel
    min_demand: int = Field(ge=0)
    max_demand: int = Field(ge=0)


class DemandPublic(BaseModel):
    """The caller's restaurant's demand per week: a row per weekday (Monday first), a cell per hour, zeros included."""

    model_config = ConfigDict(from_attributes=True)

    hours: list[int]
    rows: list[DemandRowPublic]
    levels: list[DemandLevelPublic]
    visitor_event_count: int = Field(
        ge=0, description=f"Visitor events in the demand window (the last {DEMAND_WINDOW_WEEKS} weeks)."
    )


@router.get(
    "/demand",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a manager (`forbidden`)"},
    },
)
def get_demand(
    user: CurrentManager,
    session: Annotated[Session, Depends(get_session)],
    now: Annotated[datetime, Depends(utc_now)],
) -> DemandPublic:
    """Demand per week of the caller's restaurant by weekday and hour, over the last 4 weeks. Manager only."""
    events = visitor_events_for_restaurant(session, user.restaurant_id, now)
    return DemandPublic.model_validate(demand_heatmap(events))
