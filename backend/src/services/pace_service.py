"""Race pace and stint estimates from stored lap timing."""

from collections import defaultdict
from dataclasses import dataclass
from math import isfinite
from statistics import mean, median

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import DriverPaceOut, PaceLapOut, PaceStintOut, RacePaceOut


@dataclass(frozen=True)
class Lap:
    number: int
    seconds: float | None
    compound: str | None
    tyre_age: int | None
    pit_in: bool
    pit_out: bool
    valid: bool

    @property
    def exclusion(self) -> str | None:
        if self.pit_in or self.pit_out:
            return "Pit in/out"
        if self.seconds is None or not isfinite(self.seconds) or self.seconds <= 0:
            return "Missing or invalid time"
        if self.number == 1:
            return "Opening lap"
        if not self.valid:
            return "Timing flagged inaccurate"
        return None


def _stints(laps: list[Lap], clean: dict[int, float]) -> list[PaceStintOut]:
    groups: list[list[Lap]] = []
    for lap in laps:
        if not lap.compound or lap.compound.upper() in {"UNKNOWN", "NAN"}:
            continue
        previous = groups[-1][-1] if groups else None
        if (previous is None or lap.number != previous.number + 1
                or lap.compound != previous.compound or previous.pit_in or lap.pit_out
                or (lap.tyre_age is not None and previous.tyre_age is not None
                    and lap.tyre_age < previous.tyre_age)):
            groups.append([])
        groups[-1].append(lap)

    stints = []
    for group in groups:
        times = [clean[lap.number] for lap in group if lap.number in clean]
        timed_ages = [(lap.tyre_age, clean[lap.number]) for lap in group
                      if lap.number in clean and lap.tyre_age is not None and lap.tyre_age > 0]
        slope = None
        if len(timed_ages) >= 5 and len({age for age, _ in timed_ages}) >= 5:
            age_mean = mean(age for age, _ in timed_ages)
            time_mean = mean(time for _, time in timed_ages)
            slope = (sum((age - age_mean) * (time - time_mean) for age, time in timed_ages)
                     / sum((age - age_mean) ** 2 for age, _ in timed_ages))
        stints.append(PaceStintOut(
            compound=group[0].compound, start_lap=group[0].number, end_lap=group[-1].number,
            pit_in_laps=[lap.number for lap in group if lap.pit_in],
            clean_laps=len(times), average_seconds=round(mean(times), 3) if times else None,
            slope_seconds_per_lap=round(slope, 3) if slope is not None else None,
        ))
    return stints


def _driver_pace(laps: list[Lap]) -> tuple[list[PaceLapOut], list[PaceStintOut]]:
    candidates = {lap.number: lap.seconds for lap in laps if lap.exclusion is None}
    clean = dict(candidates)
    anomalies = set()
    if len(candidates) >= 5:
        center = median(candidates.values())
        threshold = max(5.0, 6 * median(abs(time - center) for time in candidates.values()))
        anomalies = {lap for lap, time in candidates.items() if abs(time - center) > threshold}
        clean = {lap: time for lap, time in candidates.items() if lap not in anomalies}

    points = []
    for lap in laps:
        seconds = lap.seconds
        if seconds is not None and (not isfinite(seconds) or seconds <= 0):
            seconds = None
        window = [clean[number] for number in range(lap.number - 4, lap.number + 1) if number in clean]
        rolling = round(mean(window), 3) if lap.number in clean and len(window) >= 3 else None
        points.append(PaceLapOut(
            lap=lap.number, seconds=seconds,
            exclusion="Timing outlier" if lap.number in anomalies else lap.exclusion,
            rolling_seconds=rolling,
        ))
    return points, _stints(laps, clean)


def get_race_pace(race_id: str) -> RacePaceOut | None:
    with db_session() as conn:
        race = conn.execute("SELECT laps_total FROM races WHERE race_id = ?", [race_id]).fetchone()
        if race is None:
            return None
        rows = conn.execute(
            """SELECT l.driver_id, d.code, d.full_name, l.lap_number, l.lap_time_sec,
                      l.compound, l.tyre_life, l.pit_in, l.pit_out, l.is_valid
               FROM laps l JOIN drivers d USING (driver_id)
               WHERE l.race_id = ? AND l.lap_number > 0
               ORDER BY l.driver_id, l.lap_number""", [race_id],
        ).fetchall()
        results = conn.execute(
            "SELECT driver_id, laps_completed, finish_position FROM race_results WHERE race_id = ?",
            [race_id],
        ).fetchall()
        classified = {driver: count for driver, count, _ in results if count > 0}
        finish = {driver: position for driver, _, position in results if position is not None}

    by_driver = defaultdict(dict)
    names = {}
    for driver_id, code, name, *raw_lap in rows:
        lap = Lap(*raw_lap)
        by_driver[driver_id][lap.number] = lap
        names[driver_id] = (code, name)

    drivers = []
    for driver_id, stored in by_driver.items():
        laps = sorted(stored.values(), key=lambda lap: lap.number)
        points, stints = _driver_pace(laps)
        code, name = names[driver_id]
        drivers.append(DriverPaceOut(driver_id=driver_id, code=code, name=name, laps=points, stints=stints))

    return RacePaceOut(
        total_laps=race[0],
        missing_classified_laps=sum(
            sum(lap not in by_driver.get(driver, {}) for lap in range(1, count + 1))
            for driver, count in classified.items()
        ) if classified else None,
        drivers=sorted(drivers, key=lambda driver: (finish.get(driver.driver_id, float("inf")), driver.code)),
    )
