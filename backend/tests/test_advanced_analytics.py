from types import SimpleNamespace

import pytest

from backend.src.services.advanced_analytics import crossing_gaps, strategy_estimate


def test_strategy_score_uses_running_baseline_and_complete_pit_windows():
    score, loss, reason = strategy_estimate([-0.5] * 8, [5.5, 3.5], 2)
    assert score == pytest.approx(45)
    assert loss == pytest.approx(10)
    assert reason is None
    assert strategy_estimate([-0.5] * 8, [5.5], 2)[0] is None
    assert strategy_estimate([-0.5] * 7, [5.5, 3.5], 2)[0] is None
    assert strategy_estimate([-0.5] * 8, [], 0)[0] is None


def test_crossing_gap_sign_and_missing_crossings():
    laps = [SimpleNamespace(lap=lap) for lap in range(1, 5)]
    reference = SimpleNamespace(laps=laps, lap_start=[0, 90, 180, 270], laps_completed=4)
    comparison = SimpleNamespace(laps=laps, lap_start=[0, 91, None, 269.5], laps_completed=4)
    assert crossing_gaps(reference, comparison) == [
        {"lap": 1, "gap": 1.0},
        {"lap": 2, "gap": None},
        {"lap": 3, "gap": -0.5},
        {"lap": 4, "gap": None},
    ]
