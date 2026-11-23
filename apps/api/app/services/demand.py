"""Loads what demand needs from the database, scoped to one restaurant."""

from datetime import datetime

from sqlmodel import Session, col, select

from app.domain.demand import VisitorEventSignal, demand_window_start
from app.models import VisitorEvent


def visitor_events_for_restaurant(session: Session, restaurant_id: int, now: datetime) -> list[VisitorEventSignal]:
    """This restaurant's visitor events in the demand window before `now`.

    Tenant isolation: the restaurant filter runs first, then the window, both before any aggregation.
    """
    rows = session.exec(
        select(VisitorEvent.kind, VisitorEvent.occurred_at)
        .where(VisitorEvent.restaurant_id == restaurant_id)
        .where(col(VisitorEvent.occurred_at) >= demand_window_start(now), col(VisitorEvent.occurred_at) < now)
    ).all()
    return [VisitorEventSignal(kind=kind, occurred_at=occurred_at) for kind, occurred_at in rows]
