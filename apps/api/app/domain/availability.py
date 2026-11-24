"""A staff member's answer for one slot. Its own module: the DB models and the solver both use it."""

from enum import StrEnum


class Availability(StrEnum):
    preferred = "preferred"
    available = "available"
    unavailable = "unavailable"
