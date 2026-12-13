import math

import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.src.core.database import db_session, init_db
from backend.src.pipeline.seed_data import load_seed_data
from backend.src.services.replay_service import _unwrap_arcs

client = TestClient(app)

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    init_db()
    load_seed_data()

def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database_connected"] is True
    assert data["total_races_loaded"] >= 20

def test_get_seasons():
    response = client.get("/api/v1/seasons")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(s["year"] == 2024 for s in data)

def test_get_season_calendar():
    response = client.get("/api/v1/seasons/2024/races")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 24
    # Check Monza
    monza = next((r for r in data if "monza" in r["race_id"]), None)
    assert monza is not None
    assert monza["race_name"] == "Italian Grand Prix"
    assert monza["winner"]["full_name"] == "Charles Leclerc"

def test_get_driver_standings():
    response = client.get("/api/v1/standings/2024/drivers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 22
    assert data[0]["position"] == 1
    assert data[0]["driver"]["code"] == "VER"
    assert data[1]["driver"]["code"] == "NOR"

def test_get_constructor_standings():
    response = client.get("/api/v1/standings/2024/constructors")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 10
    assert data[0]["constructor"]["name"] == "McLaren"
    assert data[0]["points"] == 666.0

def test_get_race_overview_monza():
    response = client.get("/api/v1/races/2024_16_monza/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["race"]["race_name"] == "Italian Grand Prix"
    assert len(data["podium"]) == 3
    assert data["podium"][0]["driver"]["code"] == "LEC"
    assert data["podium"][1]["driver"]["code"] == "PIA"
    assert data["podium"][2]["driver"]["code"] == "NOR"
    assert len(data["results"]) == 20
    assert len(data["stints"]) > 0
    assert len(data["pit_stops"]) > 0
    assert data["weather"] is not None

def test_get_race_stints():
    response = client.get("/api/v1/races/2024_16_monza/stints")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    # Leclerc 1-stop strategy
    lec_stints = [s for s in data if s["driver_code"] == "LEC"]
    assert len(lec_stints) == 2
    assert lec_stints[0]["compound"] == "MEDIUM"
    assert lec_stints[1]["compound"] == "HARD"

def test_get_race_pit_stops():
    response = client.get("/api/v1/races/2024_16_monza/pit-stops")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0


def test_get_lap_chart():
    response = client.get("/api/v1/races/2024_16_monza/lap-chart")
    assert response.status_code == 200
    data = response.json()
    assert data["race_id"] == "2024_16_monza"
    assert data["total_laps"] == 53
    assert len(data["entries"]) > 0
    # Check lap 0 entries exist
    lap0 = [e for e in data["entries"] if e["lap"] == 0]
    assert len(lap0) == 20


def test_get_tyre_usage():
    response = client.get("/api/v1/races/2024_16_monza/tyre-usage")
    assert response.status_code == 200
    data = response.json()
    assert data["race_id"] == "2024_16_monza"
    assert data["total_driver_laps"] > 0
    compounds = [c["compound"] for c in data["compounds"]]
    assert "HARD" in compounds
    assert "MEDIUM" in compounds


def test_get_driver_comparison():
    response = client.get(
        "/api/v1/races/2024_16_monza/comparison?driver_a=charles_leclerc&driver_b=oscar_piastri"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["driver_a"]["driver"]["code"] == "LEC"
    assert data["driver_b"]["driver"]["code"] == "PIA"
    assert data["driver_a"]["finish_position"] == 1
    assert data["driver_b"]["finish_position"] == 2


def test_get_points_progression():
    response = client.get("/api/v1/analytics/2024/points-progression")
    assert response.status_code == 200
    data = response.json()
    assert data["season_year"] == 2024
    assert len(data["drivers"]) > 0
    assert len(data["constructors"]) > 0


def test_get_season_fastest_laps():
    response = client.get("/api/v1/analytics/2024/fastest-laps")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert any("monza" in fl["race_id"] for fl in data)


# ---------------------------------------------------------------------------
# Phase 5 - Telemetry endpoint tests
#
# These read data ingested by the pipeline:
#     python run_ingest.py --season 2024 --race monza --all-drivers
# They never hit the network, and they skip (rather than fail) when the
# Parquet telemetry store has not been populated yet.
# ---------------------------------------------------------------------------

_MONZA = "2024_16_monza"


def _drivers_with_telemetry(race_id: str = _MONZA):
    """Return the telemetry driver list, skipping when nothing is ingested."""
    response = client.get(f"/api/v1/races/{race_id}/telemetry/drivers")
    if response.status_code != 200:
        pytest.skip("Telemetry not ingested for this race - run run_ingest.py to populate it.")
    drivers = response.json()
    if not drivers:
        pytest.skip("Telemetry not ingested for this race - run run_ingest.py to populate it.")
    return drivers


def _first_lap_with_telemetry(driver_id: str, race_id: str = _MONZA) -> dict:
    response = client.get(f"/api/v1/races/{race_id}/telemetry/laps", params={"driver_id": driver_id})
    assert response.status_code == 200
    laps = response.json()["laps"]
    return next(lap for lap in laps if lap["has_telemetry"])


def _fastest_lap_with_telemetry(driver_id: str, race_id: str = _MONZA) -> dict:
    """The driver's quickest lap that has telemetry - a representative flying lap."""
    response = client.get(f"/api/v1/races/{race_id}/telemetry/laps", params={"driver_id": driver_id})
    assert response.status_code == 200
    candidates = [
        lap
        for lap in response.json()["laps"]
        if lap["has_telemetry"] and lap["is_valid"] and lap["lap_time_sec"]
    ]
    assert candidates, "no valid laps with telemetry"
    return min(candidates, key=lambda lap: lap["lap_time_sec"])


def test_seasons_exclude_seasons_without_races():
    """A season without races must not be advertised to the UI."""
    empty_year = 9998
    with db_session() as conn:
        conn.execute("INSERT INTO seasons (year, total_rounds) VALUES (?, 0)", [empty_year])
    try:
        response = client.get("/api/v1/seasons")
    finally:
        with db_session() as conn:
            conn.execute("DELETE FROM seasons WHERE year = ?", [empty_year])
    assert response.status_code == 200
    data = response.json()
    years = [s["year"] for s in data]
    assert 2024 in years
    assert 2023 in years
    assert empty_year not in years
    assert all(s["race_count"] > 0 for s in data)


def test_telemetry_unknown_race_returns_404():
    assert client.get("/api/v1/races/1999_01_nowhere/telemetry/drivers").status_code == 404
    assert client.get("/api/v1/races/1999_01_nowhere/telemetry?driver_id=x&lap=1").status_code == 404


def test_telemetry_drivers_and_laps_listing():
    drivers = _drivers_with_telemetry()
    first = drivers[0]
    assert first["driver_code"]
    assert first["team_color"]

    response = client.get(f"/api/v1/races/{_MONZA}/telemetry/laps", params={"driver_id": first["driver_id"]})
    assert response.status_code == 200
    payload = response.json()
    assert payload["driver_id"] == first["driver_id"]
    assert payload["total_laps"] == 53
    assert len(payload["laps"]) > 0
    assert any(lap["has_telemetry"] for lap in payload["laps"])


def test_telemetry_trace_has_monotonic_distance():
    drivers = _drivers_with_telemetry()
    driver = drivers[0]
    lap = _first_lap_with_telemetry(driver["driver_id"])

    response = client.get(
        f"/api/v1/races/{_MONZA}/telemetry",
        params={"driver_id": driver["driver_id"], "lap": lap["lap_number"]},
    )
    assert response.status_code == 200
    trace = response.json()
    assert trace["lap_number"] == lap["lap_number"]
    assert len(trace["samples"]) > 50

    distances = [sample["distance"] for sample in trace["samples"]]
    assert distances == sorted(distances)
    assert trace["max_speed"] > 100
    assert trace["lap_distance"] > 1000  # Monza is ~5793 m

    sample = trace["samples"][0]
    assert {"distance", "speed", "throttle", "brake", "rpm", "gear", "drs", "drs_open", "time"} <= set(sample)


def test_telemetry_single_lap_404_for_unknown_lap():
    drivers = _drivers_with_telemetry()
    response = client.get(
        f"/api/v1/races/{_MONZA}/telemetry",
        params={"driver_id": drivers[0]["driver_id"], "lap": 999},
    )
    assert response.status_code == 404


def test_telemetry_comparison_returns_both_sides():
    drivers = _drivers_with_telemetry()
    if len(drivers) < 2:
        pytest.skip("Need at least two drivers with ingested telemetry.")

    driver_a, driver_b = drivers[0], drivers[1]
    lap_a = _first_lap_with_telemetry(driver_a["driver_id"])
    lap_b = _first_lap_with_telemetry(driver_b["driver_id"])

    response = client.get(
        f"/api/v1/races/{_MONZA}/telemetry/compare",
        params={
            "driver_a": driver_a["driver_id"],
            "lap_a": lap_a["lap_number"],
            "driver_b": driver_b["driver_id"],
            "lap_b": lap_b["lap_number"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["driver_a"]["driver_id"] == driver_a["driver_id"]
    assert data["driver_b"]["driver_id"] == driver_b["driver_id"]
    assert len(data["driver_a"]["samples"]) > 0
    assert len(data["driver_b"]["samples"]) > 0


# ---------------------------------------------------------------------------
# Phase 6 - Circuit Analysis tests
#
# Pure unit tests for the derived-geometry helpers plus endpoint tests that
# skip (rather than fail) when telemetry has not been ingested.
# ---------------------------------------------------------------------------

from backend.src.services.circuit_service import (  # noqa: E402
    detect_corners,
    drs_ranges,
    resample_path,
)


def _straight_path(n: int = 40, step: float = 10.0):
    return [{"x": float(i * step), "y": 0.0, "distance": float(i * step)} for i in range(n)]


def _rectangle_path(side: float = 200.0, step: float = 10.0):
    """A closed rectangle walked with ~`step` m increments: 4 sharp 90-degree corners."""
    pts = []
    x, y, dist = 0.0, 0.0, 0.0
    for cx, cy in [(side, 0.0), (side, side), (0.0, side), (0.0, 0.0)]:
        seg = math.hypot(cx - x, cy - y)
        n = max(1, int(seg // step))
        for i in range(1, n + 1):
            t = i / n
            nx, ny = x + t * (cx - x), y + t * (cy - y)
            dist += math.hypot(nx - x, ny - y)
            pts.append({"x": nx, "y": ny, "distance": dist})
            x, y = nx, ny
    return pts


def test_resample_path_is_uniform():
    path = resample_path(_straight_path(20, 10.0), step=10.0)
    gaps = [round(path[i + 1]["distance"] - path[i]["distance"], 6) for i in range(len(path) - 1)]
    assert gaps
    assert all(gap == 10.0 for gap in gaps)


def test_detect_corners_on_straight_yields_none():
    assert detect_corners(_straight_path(60, 10.0)) == []


def test_detect_corners_on_rectangle_yields_four():
    corners = detect_corners(_rectangle_path())
    assert 3 <= len(corners) <= 5, corners
    assert [c["index"] for c in corners] == list(range(1, len(corners) + 1))
    assert all(0.0 <= c["severity"] <= 1.0 for c in corners)


def test_drs_ranges_merges_contiguous_open_samples():
    points = [{"distance": float(i * 10), "drs_open": (100 <= i * 10 < 300)} for i in range(60)]
    ranges = drs_ranges(points, min_length_m=50.0)
    assert len(ranges) == 1
    assert ranges[0]["start_distance"] == 100.0
    assert ranges[0]["end_distance"] == 300.0


def test_drs_ranges_ignores_short_blips():
    points = [{"distance": float(i * 10), "drs_open": (i * 10 == 100)} for i in range(60)]
    assert drs_ranges(points, min_length_m=50.0) == []


def test_circuit_unknown_race_returns_404():
    response = client.get("/api/v1/races/1999_01_nowhere/circuit?driver_id=x&lap=1")
    assert response.status_code == 404


def test_circuit_trace_shape_and_derived_geometry():
    drivers = _drivers_with_telemetry()
    driver = drivers[0]
    lap = _fastest_lap_with_telemetry(driver["driver_id"])

    response = client.get(
        f"/api/v1/races/{_MONZA}/circuit",
        params={"driver_id": driver["driver_id"], "lap": lap["lap_number"]},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["race_id"] == _MONZA
    assert data["lap_number"] == lap["lap_number"]
    assert data["circuit"]["circuit_name"]
    assert data["driver"]["code"]

    assert len(data["points"]) > 50
    distances = [p["distance"] for p in data["points"]]
    assert distances == sorted(distances)

    bounds = data["bounds"]
    assert bounds["max_x"] > bounds["min_x"]
    assert bounds["max_y"] > bounds["min_y"]
    # Coordinates are stored in metres; a circuit fits inside a few km.
    assert (bounds["max_x"] - bounds["min_x"]) < 5000
    assert (bounds["max_y"] - bounds["min_y"]) < 5000

    assert data["start_finish"] is not None
    assert data["lap_distance"] > 1000

    # Monza has real corners; the derived detector must find several.
    assert len(data["derived_corners"]) >= 5
    assert all(0.0 <= c["severity"] <= 1.0 for c in data["derived_corners"])

    sample = data["points"][0]
    assert {"x", "y", "distance", "speed", "throttle", "brake", "rpm", "gear", "drs", "drs_open"} <= set(sample)


def test_circuit_unknown_lap_returns_404():
    drivers = _drivers_with_telemetry()
    response = client.get(
        f"/api/v1/races/{_MONZA}/circuit",
        params={"driver_id": drivers[0]["driver_id"], "lap": 999},
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Phase 7 - Driver / Team profile tests
# ---------------------------------------------------------------------------

def test_drivers_listing():
    response = client.get("/api/v1/drivers", params={"year": 2024})
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 20
    leader = data[0]
    assert leader["championship_position"] == 1
    assert leader["driver"]["code"] == "VER"
    assert leader["points"] > 0
    assert leader["constructor"]["constructor_id"]


def test_driver_profile_season_stats_and_races():
    response = client.get("/api/v1/drivers/charles_leclerc", params={"year": 2024})
    assert response.status_code == 200
    data = response.json()

    assert data["driver"]["code"] == "LEC"
    assert data["driver"]["full_name"] == "Charles Leclerc"
    assert data["constructor"]["constructor_id"] == "ferrari"

    assert len(data["seasons"]) == 1
    season = data["seasons"][0]
    assert season["season_year"] == 2024
    assert season["races"] > 0
    assert season["wins"] >= 1
    assert season["podiums"] >= season["wins"]
    assert season["points"] > 0
    assert season["championship_position"] is not None
    # Official championship points include sprint sessions, so they must be >=
    # the sum of race-result points.
    assert season["standings_points"] is not None
    assert season["standings_points"] >= season["points"]
    assert season["avg_grid"] is not None and season["avg_finish"] is not None
    assert 0.0 <= season["finish_rate"] <= 100.0
    assert season["dnfs"] >= 0

    # race-by-race rows must line up with the season race count
    assert len(data["races"]) == season["races"]
    assert all(row["season_year"] == 2024 for row in data["races"])

    monza = next(row for row in data["races"] if "monza" in row["race_id"])
    assert monza["finish_position"] == 1
    assert monza["grid_position"] >= 1
    # positions gained is defined as grid - finish for classified results
    assert monza["positions_gained"] == monza["grid_position"] - 1
    assert monza["is_dnf"] is False
    assert monza["team_color"].startswith("#")


def test_driver_profile_unknown_returns_404():
    assert client.get("/api/v1/drivers/not_a_driver").status_code == 404


def test_constructors_listing():
    response = client.get("/api/v1/constructors", params={"year": 2024})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 10
    assert data[0]["constructor"]["name"] == "McLaren"
    assert data[0]["points"] == 666.0
    assert data[0]["championship_position"] == 1


def test_constructor_profile_contribution_and_races():
    response = client.get("/api/v1/constructors/mclaren", params={"year": 2024})
    assert response.status_code == 200
    data = response.json()

    assert data["constructor"]["name"] == "McLaren"
    assert len(data["seasons"]) == 1
    season = data["seasons"][0]
    assert season["season_year"] == 2024
    assert season["points"] > 0
    assert season["championship_position"] == 1
    assert season["standings_points"] is not None
    assert season["standings_points"] >= season["points"]

    # driver contribution must reconcile with the team season total
    assert len(data["drivers"]) >= 2
    driver_points = sum(entry["points"] for entry in data["drivers"])
    assert abs(driver_points - season["points"]) < 2.0
    share = sum(entry["share_pct"] for entry in data["drivers"])
    assert 99.0 <= share <= 101.0

    assert len(data["races"]) == season["races"] > 0
    assert sum(row["points"] for row in data["races"]) == pytest.approx(season["points"])
    assert all(row["points"] >= 0 for row in data["races"])


def test_constructor_profile_unknown_returns_404():
    assert client.get("/api/v1/constructors/not_a_team").status_code == 404


def test_records_filter_and_qualifying_coverage():
    response = client.get("/api/v1/analytics/records", params={"entity": "team", "start": 2023, "end": 2023})
    assert response.status_code == 200
    records = response.json()
    if 2023 not in records["available_seasons"]:
        pytest.skip("2023 classifications have not been ingested.")
    assert records["seasons"] == [2023]
    assert records["classified_races"] == records["qualifying_races"] == 22
    red_bull = next(row for row in records["rows"] if row["entity_id"] == "red_bull")
    assert (red_bull["starts"], red_bull["wins"], red_bull["poles"]) == (22, 21, 15)
    assert client.get("/api/v1/analytics/records", params={"start": 2024, "end": 2023}).status_code == 422


def test_profiles_filter_2023_races_and_team_contributions():
    driver = client.get("/api/v1/drivers/charles_leclerc").json()
    if not any(race["season_year"] == 2023 for race in driver["races"]):
        pytest.skip("2023 classifications have not been ingested.")
    assert {season["season_year"] for season in driver["seasons"]} >= {2023, 2024}
    season = client.get("/api/v1/drivers/charles_leclerc", params={"year": 2023}).json()
    assert [item["season_year"] for item in season["seasons"]] == [2023]
    assert len(season["races"]) == 22
    assert season["races"][0]["qualifying_position"] == 3
    team = client.get("/api/v1/constructors/red_bull", params={"year": 2023}).json()
    assert len(team["races"]) == 22
    assert {race["season_year"] for race in team["races"]} == {2023}
    assert sum(row["points"] for row in team["drivers"]) == team["seasons"][0]["points"]



# ---------------------------------------------------------------------------
# Phase 8 - Race Replay
# ---------------------------------------------------------------------------


def _replay_payload() -> dict:
    """Monza replay payload, skipping when telemetry has not been ingested."""
    response = client.get(f"/api/v1/races/{_MONZA}/replay")
    if response.status_code != 200:
        pytest.skip("Telemetry not ingested for this race - run run_ingest.py to populate it.")
    return response.json()


def test_unwrap_arcs_keeps_progress_continuous():
    lap_length = 1000.0
    # Clean line crossing: 980 -> 10 wraps by one lap.
    prog = _unwrap_arcs(np.array([980.0, 10.0, 20.0]), lap_length)
    assert np.all(np.abs(np.diff(prog)) <= 50.0)
    assert prog[0] == 980.0
    # Projection jitter around the line cancels instead of double-counting.
    jitter = _unwrap_arcs(np.array([980.0, 10.0, 990.0, 5.0, 15.0]), lap_length)
    assert np.all(np.abs(np.diff(jitter)) <= 50.0)


def test_replay_monza_payload_shape():
    data = _replay_payload()

    assert data["race_id"] == "2024_16_monza"
    assert data["laps_total"] == 53
    assert data["sample_dt"] == 0.25
    assert len(data["drivers"]) == 20
    assert 4400 < data["duration"] < 4700

    track = data["track"]
    assert len(track["points"]) > 1000
    assert len(track["points"]) % 2 == 0
    assert track["max_x"] > track["min_x"]
    assert track["max_y"] > track["min_y"]
    assert len(track["start_finish"]) == 2

    for drv in data["drivers"]:
        assert len(drv["xy"]) % 2 == 0
        assert len(drv["xy"]) > 2000
        assert len(drv["laps"]) > 0
        assert len(drv["lap_start"]) == len(drv["laps"])
        assert drv["lap_start"][0] is not None

    # Order timeline: every snapshot is a full permutation of the 20 drivers.
    changes = data["order_changes"]
    assert changes[0]["t"] == 0.0
    assert all(sorted(c["order"]) == list(range(20)) for c in changes)
    ts = [c["t"] for c in changes]
    assert ts == sorted(ts)
    assert 30 < len(changes) < 700
    assert ts[-1] <= data["duration"] + data["sample_dt"]


def test_replay_payload_is_gzipped():
    response = client.get(
        "/api/v1/races/2024_16_monza/replay",
        headers={"Accept-Encoding": "gzip"},
    )
    if response.status_code != 200:
        pytest.skip("Telemetry not ingested for this race - run run_ingest.py to populate it.")
    assert response.headers.get("content-encoding", "").lower() == "gzip"
    # The ASGI transport reports bytes transferred on the wire (compressed).
    assert response.num_bytes_downloaded < 3_000_000
    # ...while httpx hands the fully decoded payload to the caller.
    assert len(response.content) > 3_000_000


def test_replay_running_order_ends_in_classification_order():
    data = _replay_payload()
    final_order = data["order_changes"][-1]["order"]
    codes = [data["drivers"][i]["code"] for i in final_order]

    results = client.get("/api/v1/races/2024_16_monza/results").json()
    classified = [row["driver"]["code"] for row in results if row["finish_position"] is not None]
    assert codes[:len(classified)] == classified
    assert set(codes[len(classified):]) == {
        row["driver"]["code"] for row in results if row["finish_position"] is None
    }

    # The first snapshot reflects the grid.
    first_codes = [data["drivers"][i]["code"] for i in data["order_changes"][0]["order"]]
    assert first_codes[:6] == ["NOR", "PIA", "RUS", "LEC", "SAI", "HAM"]


def test_replay_events_cover_race_story():
    data = _replay_payload()
    by_type = {}
    for event in data["events"]:
        by_type.setdefault(event["type"], []).append(event)

    assert "start" in by_type
    assert len(by_type["pit"]) == 31
    assert len(by_type["lead"]) >= 4

    fastest = by_type["fastest_lap"][0]
    assert fastest["label"].startswith("NOR")
    assert fastest["lap"] == 53

    retirement = by_type["retirement"][0]
    assert retirement["driver_id"] == "yuki_tsunoda"
    assert retirement["lap"] == 7

    # Pit stops land inside the race and are labelled with the pit lap.
    for pit in by_type["pit"]:
        assert 0 <= pit["t"] <= data["duration"]
        assert pit["lap"] >= 1
        assert "pits" in pit["label"]

    # Sainz's only stop: in-lap 19, around 21.5 minutes into the replay.
    sainz = [p for p in by_type["pit"] if p["driver_id"] == "carlos_sainz"]
    assert len(sainz) == 1 and sainz[0]["lap"] == 19
    assert 1500 < sainz[0]["t"] < 1900


def test_replay_lead_sequence_matches_stored_positions():
    data = _replay_payload()
    lead_ids = [e["driver_id"] for e in data["events"] if e["type"] == "lead"]
    assert lead_ids == [
        "oscar_piastri",
        "carlos_sainz",
        "max_verstappen",
        "sergio_perez",
        "oscar_piastri",
        "charles_leclerc",
    ]


def test_replay_unknown_race_returns_404():
    response = client.get("/api/v1/races/does_not_exist/replay")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_replay_race_without_telemetry_returns_404():
    races = client.get("/api/v1/seasons/2024/races").json()
    other = next(r for r in races if r["race_id"] not in ("2024_16_monza", "2024_01_bahrain"))
    response = client.get(f"/api/v1/races/{other['race_id']}/replay")
    assert response.status_code == 404
    assert "telemetry" in response.json()["detail"].lower()
