import pytest

from backend.src.services.pace_service import Lap, _driver_pace


def test_clean_window_and_stint_slope_use_observed_laps():
    laps = [
        Lap(1, 110, "MEDIUM", 1, False, False, True),
        Lap(2, 90, "MEDIUM", 2, False, False, True),
        Lap(3, 91, "MEDIUM", 3, False, False, True),
        Lap(4, 92, "MEDIUM", 4, False, False, True),
        Lap(5, 93, "MEDIUM", 5, False, False, True),
        Lap(6, 94, "MEDIUM", 6, False, False, True),
        Lap(7, 130, "MEDIUM", 7, False, False, True),
        Lap(8, 110, "MEDIUM", 8, True, False, True),
        Lap(9, 120, "HARD", 1, False, True, True),
        Lap(10, 94, "HARD", 2, False, False, False),
        Lap(12, None, "HARD", 4, False, False, True),
    ]
    points, stints = _driver_pace(laps)
    assert [point.exclusion for point in points if point.exclusion] == [
        "Opening lap", "Timing outlier", "Pit in/out", "Pit in/out",
        "Timing flagged inaccurate", "Missing or invalid time",
    ]
    assert points[2].rolling_seconds is None
    assert points[3].rolling_seconds == pytest.approx(91)
    assert points[6].rolling_seconds is None
    assert [(s.start_lap, s.end_lap) for s in stints] == [(1, 8), (9, 10), (12, 12)]
    assert stints[0].pit_in_laps == [8]
    assert stints[0].clean_laps == 5
    assert stints[0].average_seconds == pytest.approx(92)
    assert stints[0].slope_seconds_per_lap == pytest.approx(1)
    assert stints[1].slope_seconds_per_lap is None
