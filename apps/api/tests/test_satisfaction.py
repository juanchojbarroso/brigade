"""Satisfaction as pure arithmetic: no database, no solver."""

import pytest

from app.domain.satisfaction import satisfaction, team_satisfaction


def test_is_the_share_of_preferred_slots_that_were_granted() -> None:
    # Act
    score = satisfaction(granted=1, preferred_marked=4, weekly_limit=5)

    # Assert
    assert score == 0.25


def test_a_staff_member_with_no_preferred_slots_has_no_score() -> None:
    # Act
    score = satisfaction(granted=0, preferred_marked=0, weekly_limit=5)

    # Assert
    assert score is None


def test_the_weekly_limit_caps_what_could_have_been_granted() -> None:
    # Arrange: six preferred slots marked but only three shifts a week, all three granted.
    # Act
    score = satisfaction(granted=3, preferred_marked=6, weekly_limit=3)

    # Assert
    assert score == 1.0


def test_a_weekly_limit_of_zero_leaves_nothing_to_grant_so_there_is_no_score() -> None:
    # Act
    score = satisfaction(granted=0, preferred_marked=2, weekly_limit=0)

    # Assert
    assert score is None


def test_a_staff_member_with_preferences_and_none_granted_scores_zero_not_missing() -> None:
    # Act
    score = satisfaction(granted=0, preferred_marked=2, weekly_limit=5)

    # Assert
    assert score == 0.0


def test_team_satisfaction_is_the_average_of_the_staff_members_who_have_a_score() -> None:
    # Act
    team = team_satisfaction([1.0, 0.5, None])

    # Assert
    assert team == 0.75


@pytest.mark.parametrize("scores", [[], [None, None]])
def test_team_satisfaction_is_missing_when_nobody_has_a_score(scores: list[float | None]) -> None:
    # Act
    team = team_satisfaction(scores)

    # Assert
    assert team is None
