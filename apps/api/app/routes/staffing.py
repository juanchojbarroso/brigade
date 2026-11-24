from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.auth import CurrentManager
from app.clock import utc_now
from app.db import get_session
from app.domain.demand import DEMAND_WINDOW_WEEKS, Weekday, demand_by_weekday_and_hour
from app.domain.staffing import staffing_needs
from app.errors import ErrorResponse
from app.models import Station
from app.services.demand import visitor_events_for_restaurant
from app.services.staffing import shifts_for_restaurant, station_rules_for_restaurant

router = APIRouter(tags=["staffing"])


class StaffingShiftPublic(BaseModel):
    id: int
    name: str
    start_hour: int
    end_hour: int


class SlotStaffingNeedPublic(BaseModel):
    weekday: Weekday
    shift: StaffingShiftPublic
    station: Station
    demand: int = Field(
        ge=0,
        description=f"Demand per week of the hours the shift covers, added up (the last {DEMAND_WINDOW_WEEKS} weeks "
        "of visitor events, see `GET /demand`).",
    )
    staffing_need: int = Field(
        ge=1,
        description="Staff members this station needs in the slot: ceil(demand ÷ station capacity), at least 1, "
        "at most the station's cap.",
    )


class StaffingNeedPublic(BaseModel):
    data: list[SlotStaffingNeedPublic]
    count: int


# shortcut: no limit/offset (X-PAG-01): the list is bounded, 7 weekdays × the restaurant's shifts × 2 stations.
@router.get(
    "/staffing-need",
    responses={
        401: {"model": ErrorResponse, "description": "No valid token (`unauthenticated`)"},
        403: {"model": ErrorResponse, "description": "The caller is not a manager (`forbidden`)"},
    },
)
def get_staffing_need(
    manager: CurrentManager,
    session: Annotated[Session, Depends(get_session)],
    now: Annotated[datetime, Depends(utc_now)],
) -> StaffingNeedPublic:
    """Staffing need per slot (weekday × shift) and station of the caller's restaurant. Manager only."""
    events = visitor_events_for_restaurant(session, manager.restaurant_id, now)
    needs = staffing_needs(
        demand_by_weekday_and_hour(events),
        shifts_for_restaurant(session, manager.restaurant_id),
        station_rules_for_restaurant(session, manager.restaurant_id),
    )
    data = [SlotStaffingNeedPublic.model_validate(need, from_attributes=True) for need in needs]
    return StaffingNeedPublic(data=data, count=len(data))
