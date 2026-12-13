"""Observational analytics from stored classifications, lap timing and replay."""

from collections import Counter, defaultdict
from math import isfinite
from statistics import mean, median

from backend.src.core.database import db_session
from backend.src.services.pace_service import get_race_pace
from backend.src.services.replay_service import ReplayUnavailableError, get_replay

MIN_PACE_LAPS = 5
MIN_STRATEGY_LAPS = 8
MIN_PEERS = 3


def _rounded(value):
    return round(value, 3) if value is not None else None


def _lap_seconds(value):
    try:
        parts = (value or "").split(":")
        seconds = int(parts[0]) * 60 + float(parts[1]) if len(parts) == 2 else float(value)
    except (TypeError, ValueError):
        return None
    return seconds if isfinite(seconds) and seconds > 0 else None


def strategy_estimate(clean_deltas, pit_deltas, pit_window_count):
    """Compare clean running and the observed pit windows to the same-lap field."""
    if len(clean_deltas) < MIN_STRATEGY_LAPS:
        return None, None, "At least eight matched clean laps are required."
    if not pit_window_count:
        return None, None, "Recorded pit windows are required."
    if len(pit_deltas) != pit_window_count:
        return None, None, "Some pit-window laps lack timing or a peer benchmark."
    running = median(clean_deltas)
    pit_loss = sum(max(0, delta - running) for delta in pit_deltas)
    cost = running + pit_loss / (len(clean_deltas) + pit_window_count)
    return round(max(0, min(100, 50 - 10 * cost)), 1), _rounded(pit_loss), None


def race_analytics(race_id):
    pace = get_race_pace(race_id)
    if pace is None:
        return None
    with db_session() as conn:
        rows = conn.execute(
            """WITH qualifying AS (
                SELECT q.race_id, q.driver_id, q.position,
                       lag(q.position) OVER (PARTITION BY q.driver_id, r.season_year
                                             ORDER BY r.round_number) AS prior_position
                FROM qualifying_results q JOIN races r USING (race_id)
            )
            SELECT d.driver_id, d.code, d.full_name, rr.grid_position, rr.finish_position,
                   q.position, q.prior_position, rr.fastest_lap_rank, rr.fastest_lap_time, rr.status
            FROM race_results rr JOIN drivers d USING (driver_id)
            LEFT JOIN qualifying q ON q.race_id = rr.race_id AND q.driver_id = rr.driver_id
            WHERE rr.race_id = ?
            ORDER BY rr.finish_position NULLS LAST, d.code""", [race_id],
        ).fetchall()
        stops = conn.execute(
            """SELECT p.driver_id, d.code, p.lap FROM pit_stops p JOIN drivers d USING (driver_id)
               WHERE p.race_id = ? ORDER BY p.lap, d.code""", [race_id],
        ).fetchall()

    by_driver = {driver.driver_id: driver for driver in pace.drivers}
    clean_by_lap = defaultdict(dict)
    stops_by_driver = defaultdict(set)
    events = []
    for driver, code, lap in stops:
        stops_by_driver[driver].update((lap, lap + 1))
        events.append({"lap": lap, "type": "pit", "driver_id": driver, "label": f"{code} recorded pit stop"})
    for driver in pace.drivers:
        stops_by_driver[driver.driver_id].update(lap.lap for lap in driver.laps if lap.exclusion == "Pit in/out")
        for lap in driver.laps:
            if lap.exclusion is None and lap.seconds is not None and lap.lap not in stops_by_driver[driver.driver_id]:
                clean_by_lap[lap.lap][driver.driver_id] = lap.seconds

    def delta(driver, lap):
        peers = [time for peer, time in clean_by_lap[lap.lap].items() if peer != driver]
        return lap.seconds - median(peers) if lap.seconds is not None and len(peers) >= MIN_PEERS else None

    identities = {row[0]: row for row in rows}
    for driver in pace.drivers:
        identities.setdefault(driver.driver_id, (driver.driver_id, driver.code, driver.name, None, None, None, None, None, None, None))
    drivers = []
    for driver, code, name, grid, finish, qualifying, previous, fastest, fastest_time, status in identities.values():
        observed = by_driver.get(driver)
        laps = observed.laps if observed else []
        expected_pit = stops_by_driver[driver] | {lap.lap for lap in laps if lap.exclusion == "Pit in/out"}
        expected_pit = {lap for lap in expected_pit if 1 < lap <= pace.total_laps}
        clean = [lap for lap in laps if lap.exclusion is None and lap.seconds is not None and lap.lap not in expected_pit]
        matched = [value for lap in clean if (value := delta(driver, lap)) is not None]
        pit = [value for lap in laps if lap.lap in expected_pit and (value := delta(driver, lap)) is not None]
        score, pit_loss, reason = strategy_estimate(matched, pit, len(expected_pit))
        center = median(matched) if len(matched) >= MIN_PACE_LAPS else None
        drivers.append({
            "driver_id": driver, "code": code, "name": name,
            "grid": grid if grid and grid > 0 else None, "finish": finish, "qualifying": qualifying,
            "grid_gain": grid - finish if grid and grid > 0 and finish is not None else None,
            "qualifying_gain": qualifying - finish if qualifying is not None and finish is not None else None,
            "qualifying_improvement": previous - qualifying if previous is not None and qualifying is not None else None,
            "clean_laps": len(clean),
            "excluded_laps": dict(Counter(
                lap.exclusion or "Recorded pit window" for lap in laps if lap.exclusion or lap.lap in expected_pit
            )),
            "median_seconds": _rounded(median(lap.seconds for lap in clean)) if len(clean) >= MIN_PACE_LAPS else None,
            "matched_laps": len(matched), "peer_delta": _rounded(center),
            "consistency": _rounded(median(abs(value - center) for value in matched)) if center is not None else None,
            "strategy": {"score": score, "pit_loss": pit_loss, "pit_laps": len(expected_pit),
                         "matched_pit_laps": len(pit), "reason": reason},
            "stints": observed.stints if observed else [],
        })
        if fastest == 1:
            official = _lap_seconds(fastest_time)
            timed = [lap.lap for lap in laps if official is not None and lap.seconds is not None
                     and abs(lap.seconds - official) < 0.001]
            events.append({"lap": timed[0] if len(timed) == 1 else None,
                           "type": "fastest_lap", "driver_id": driver, "label": f"{code} classified fastest lap"})
        if finish is None and status:
            events.append({"lap": None, "type": "classification", "driver_id": driver, "label": f"{code} · {status}"})
    return {"drivers": drivers, "total_laps": pace.total_laps, "events": events,
            "missing_classified_laps": pace.missing_classified_laps}


def crossing_gaps(reference, comparison):
    """Gap at the next recorded lap start, which marks the prior lap crossing."""
    def crossings(driver):
        return {meta.lap - 1: seconds for meta, seconds in zip(driver.laps, driver.lap_start, strict=True)
                if meta.lap > 1 and seconds is not None and meta.lap - 1 <= driver.laps_completed}

    a, b = crossings(reference), crossings(comparison)
    return [{"lap": lap, "gap": _rounded(b[lap] - a[lap]) if lap in a and lap in b else None}
            for lap in range(1, min(reference.laps_completed, comparison.laps_completed) + 1)]


def battle_analytics(race_id, reference, comparison):
    try:
        replay = get_replay(race_id)
    except ReplayUnavailableError:
        return {"rows": [], "events": [], "reason": "Shared-clock replay timing is unavailable."}
    if replay is None:
        return None
    by_driver = {driver.driver_id: driver for driver in replay.drivers}
    if reference not in by_driver or comparison not in by_driver:
        return {"rows": [], "events": [], "reason": "One selected driver lacks shared-clock timing."}
    a, b = by_driver[reference], by_driver[comparison]
    rows = crossing_gaps(a, b)
    gaps = [row["gap"] for row in rows if row["gap"] is not None]
    events = [event for event in replay.events
              if event.driver_id in (reference, comparison, None) or event.type in ("start", "lead_change")]
    return {"rows": rows, "events": events, "samples": len(gaps),
            "within_one_second": sum(abs(gap) <= 1 for gap in gaps),
            "mean_absolute_gap": _rounded(mean(abs(gap) for gap in gaps)) if gaps else None,
            "reason": None if gaps else "The two drivers have no shared lap crossings."}
