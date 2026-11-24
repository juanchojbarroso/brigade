"""Satisfaction: how much of what a staff member asked for the schedule granted. Pure arithmetic."""

from collections.abc import Iterable


def satisfaction(granted: int, preferred_marked: int, weekly_limit: int) -> float | None:
    """Preferred slots granted ÷ what could have been granted: the preferred slots marked, capped by the weekly limit.

    A fraction from 0 to 1, or None when there was nothing to grant (no preferred slots, or a limit of zero).
    """
    grantable = min(preferred_marked, weekly_limit)
    if grantable < 1:
        return None
    return granted / grantable


def team_satisfaction(scores: Iterable[float | None]) -> float | None:
    """The average of the staff members who have a score, or None when nobody does."""
    scored = [score for score in scores if score is not None]
    if not scored:
        return None
    return sum(scored) / len(scored)
