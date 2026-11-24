"""Loads what staffing need needs from the database, scoped to one restaurant."""

from sqlmodel import Session, select

from app.domain.staffing import ShiftHours, StationRule
from app.models import Shift, Station, StationCapacity


def shifts_for_restaurant(session: Session, restaurant_id: int) -> list[ShiftHours]:
    """This restaurant's shifts. Tenant isolation: filtered by restaurant before anything is computed."""
    rows = session.exec(select(Shift).where(Shift.restaurant_id == restaurant_id).order_by(Shift.start_hour)).all()
    return [
        ShiftHours(id=row.id, name=row.name, start_hour=row.start_hour, end_hour=row.end_hour) for row in rows if row.id
    ]


def station_rules_for_restaurant(session: Session, restaurant_id: int) -> list[StationRule]:
    """This restaurant's station capacities and caps, in `Station` order (kitchen, then floor)."""
    rows = session.exec(select(StationCapacity).where(StationCapacity.restaurant_id == restaurant_id)).all()
    station_order = list(Station)
    return [
        StationRule(station=row.station, capacity=row.capacity, cap=row.staffing_need_cap)
        for row in sorted(rows, key=lambda row: station_order.index(row.station))
    ]
