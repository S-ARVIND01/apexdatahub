from typing import Literal, Optional, List
from pydantic import BaseModel, Field


class RecordRowOut(BaseModel):
    entity_id: str
    name: str
    starts: int
    wins: int
    poles: int | None
    podiums: int
    fastest_laps: int | None
    positions_gained: int | None
    best_grid_gain: int | None
    comparable_finishes: int


class RecordsOut(BaseModel):
    available_seasons: list[int]
    seasons: list[int]
    classified_races: int
    qualifying_races: int
    fastest_lap_races: int
    rows: list[RecordRowOut]


class PaceLapOut(BaseModel):
    lap: int
    seconds: float | None
    exclusion: str | None
    rolling_seconds: float | None


class PaceStintOut(BaseModel):
    compound: str
    start_lap: int
    end_lap: int
    pit_in_laps: list[int]
    clean_laps: int
    average_seconds: float | None
    slope_seconds_per_lap: float | None


class DriverPaceOut(BaseModel):
    driver_id: str
    code: str
    name: str
    laps: list[PaceLapOut]
    stints: list[PaceStintOut]


class RacePaceOut(BaseModel):
    total_laps: int
    missing_classified_laps: int | None
    drivers: list[DriverPaceOut]


class AnalyticsEventOut(BaseModel):
    lap: int | None = None
    type: str
    driver_id: str | None = None
    label: str


class StrategyEstimateOut(BaseModel):
    score: float | None
    pit_loss: float | None
    pit_laps: int
    matched_pit_laps: int
    reason: str | None


class AdvancedDriverOut(BaseModel):
    driver_id: str
    code: str
    name: str
    grid: int | None
    finish: int | None
    qualifying: int | None
    grid_gain: int | None
    qualifying_gain: int | None
    qualifying_improvement: int | None
    clean_laps: int
    excluded_laps: dict[str, int]
    median_seconds: float | None
    matched_laps: int
    peer_delta: float | None
    consistency: float | None
    strategy: StrategyEstimateOut
    stints: list[PaceStintOut]


class AdvancedRaceOut(BaseModel):
    total_laps: int
    drivers: list[AdvancedDriverOut]
    events: list[AnalyticsEventOut]
    missing_classified_laps: int | None


class BattleGapOut(BaseModel):
    lap: int
    gap: float | None


class DriverBattleOut(BaseModel):
    rows: list[BattleGapOut]
    events: list[AnalyticsEventOut]
    samples: int = 0
    within_one_second: int = 0
    mean_absolute_gap: float | None = None
    reason: str | None = None

class SeasonOut(BaseModel):
    year: int
    total_rounds: int
    champion_driver_id: Optional[str] = None
    champion_constructor_id: Optional[str] = None
    is_active: bool = False
    race_count: int = 0

class CircuitOut(BaseModel):
    circuit_id: str
    circuit_name: str
    country: str
    city: str
    length_km: Optional[float] = None
    corners: Optional[int] = None
    drs_zones: Optional[int] = None
    lap_record_time: Optional[str] = None
    lap_record_driver: Optional[str] = None
    lap_record_year: Optional[int] = None

class ConstructorOut(BaseModel):
    constructor_id: str
    name: str
    full_name: str
    nationality: str
    color_hex: str
    secondary_color_hex: Optional[str] = None

class DriverOut(BaseModel):
    driver_id: str
    driver_number: Optional[int] = None
    code: str
    first_name: str
    last_name: str
    full_name: str
    nationality: str
    country_code: Optional[str] = None
    permanent_number: Optional[int] = None
    team_id: Optional[str] = None
    constructor: Optional[ConstructorOut] = None

class RaceResultOut(BaseModel):
    result_id: str
    race_id: str
    driver: DriverOut
    constructor: ConstructorOut
    grid_position: int
    finish_position: Optional[int] = None
    position_text: str
    position_delta: int = 0
    points: float
    laps_completed: int
    status: str
    time_millis: Optional[int] = None
    time_string: Optional[str] = None
    gap_to_leader: Optional[str] = None
    interval_gap: Optional[str] = None
    fastest_lap_rank: Optional[int] = None
    fastest_lap_time: Optional[str] = None
    fastest_lap_speed: Optional[float] = None
    pit_stops_count: int = 0

class RaceStintOut(BaseModel):
    stint_id: str
    race_id: str
    driver_id: str
    driver_code: str
    driver_name: str
    constructor_id: str
    team_color: str
    stint_number: int
    compound: str
    start_lap: int
    end_lap: int
    total_laps: int
    tyre_age_at_start: int = 0

class PitStopOut(BaseModel):
    pit_stop_id: str
    race_id: str
    driver_id: str
    driver_code: str
    driver_name: str
    constructor_id: str
    team_color: str
    stop_number: int
    lap: int
    pit_time_duration_sec: Optional[float] = None
    stop_duration_sec: Optional[float] = None
    stint_compound_before: Optional[str] = None
    stint_compound_after: Optional[str] = None

class WeatherOut(BaseModel):
    record_id: str
    race_id: str
    session_type: str
    air_temp_celsius: Optional[float] = None
    track_temp_celsius: Optional[float] = None
    humidity_percent: Optional[float] = None
    pressure_mbar: Optional[float] = None
    wind_speed_ms: Optional[float] = None
    wind_direction_deg: Optional[int] = None
    rainfall: bool = False

class RaceSummaryOut(BaseModel):
    race_id: str
    season_year: int
    round_number: int
    race_name: str
    race_date: str
    circuit: CircuitOut
    laps_total: int
    winner: Optional[DriverOut] = None
    winning_team: Optional[ConstructorOut] = None
    fastest_lap_driver: Optional[DriverOut] = None
    fastest_lap_time: Optional[str] = None
    pole_driver: Optional[DriverOut] = None
    pole_lap_time: Optional[str] = None
    weather_summary: Optional[str] = None
    status: str

class RaceOverviewOut(BaseModel):
    race: RaceSummaryOut
    podium: List[RaceResultOut]
    results: List[RaceResultOut]
    stints: List[RaceStintOut]
    pit_stops: List[PitStopOut]
    weather: Optional[WeatherOut] = None

class DriverStandingOut(BaseModel):
    id: str
    season_year: int
    position: int
    points: float
    wins: int
    podiums: int
    driver: DriverOut
    constructor: ConstructorOut

class ConstructorStandingOut(BaseModel):
    id: str
    season_year: int
    position: int
    points: float
    wins: int
    podiums: int
    constructor: ConstructorOut

class HealthCheckOut(BaseModel):
    status: str
    version: str
    database_connected: bool
    total_races_loaded: int
    total_seasons_loaded: int


# ---------------------------------------------------------------------------
# Phase 4 — Analytics schemas
# ---------------------------------------------------------------------------

class LapChartEntryOut(BaseModel):
    """Single data point: driver position on a given lap."""
    lap: int
    driver_code: str
    driver_name: str
    position: int
    team_color: str
    constructor_id: str


class LapChartOut(BaseModel):
    race_id: str
    total_laps: int
    entries: List[LapChartEntryOut]


class TyreUsageSummaryOut(BaseModel):
    compound: str
    total_stints: int
    total_laps: int
    drivers_count: int
    pct_of_race: float


class TyreUsageOut(BaseModel):
    race_id: str
    total_driver_laps: int
    compounds: List[TyreUsageSummaryOut]


class PointsProgressionEntryOut(BaseModel):
    round_number: int
    race_name: str
    race_date: str
    driver_id: Optional[str] = None
    driver_code: Optional[str] = None
    constructor_id: Optional[str] = None
    cumulative_points: float
    team_color: str


class PointsProgressionOut(BaseModel):
    season_year: int
    drivers: List[List[PointsProgressionEntryOut]]
    constructors: List[List[PointsProgressionEntryOut]]


class SeasonFastestLapOut(BaseModel):
    race_id: str
    round_number: int
    race_name: str
    driver: DriverOut
    constructor: ConstructorOut
    fastest_lap_time: str
    fastest_lap_speed: Optional[float] = None


class DriverComparisonStatOut(BaseModel):
    driver: DriverOut
    constructor: ConstructorOut
    grid_position: int
    finish_position: Optional[int] = None
    position_text: str
    points: float
    laps_completed: int
    fastest_lap_time: Optional[str] = None
    fastest_lap_speed: Optional[float] = None
    fastest_lap_rank: Optional[int] = None
    pit_stops_count: int
    stints: List[RaceStintOut]
    pit_stops: List[PitStopOut]


class DriverComparisonOut(BaseModel):
    race_id: str
    driver_a: DriverComparisonStatOut
    driver_b: DriverComparisonStatOut


# ---------------------------------------------------------------------------
# Phase 5 - Telemetry schemas
# ---------------------------------------------------------------------------

class LapOut(BaseModel):
    """A single stored lap (metadata only - samples live in Parquet)."""
    lap_id: str
    race_id: str
    driver_id: str
    lap_number: int
    lap_time_sec: Optional[float] = None
    lap_time_str: Optional[str] = None
    sector_1_sec: Optional[float] = None
    sector_2_sec: Optional[float] = None
    sector_3_sec: Optional[float] = None
    compound: Optional[str] = None
    tyre_life: Optional[int] = None
    position: Optional[int] = None
    pit_in: bool = False
    pit_out: bool = False
    is_valid: bool = True
    has_telemetry: bool = False


class TelemetryDriverOut(BaseModel):
    """A driver that has telemetry samples ingested for a race."""
    driver_id: str
    driver_code: str
    driver_name: str
    constructor_id: str
    team_color: str


class TelemetryStatusOut(BaseModel):
    """Status of telemetry availability and on-demand ingestion for a race."""
    race_id: str
    is_ingested: bool
    driver_count: int = 0
    lap_count: int = 0
    position_driver_count: int = 0
    coverage: Literal["none", "metadata_only", "partial", "full_replay"] = "none"
    status: str  # "not_ingested" | "running" | "ready" | "failed" | "not_found"
    message: Optional[str] = None
    error: Optional[str] = None


class TelemetryLapOut(BaseModel):
    """Summary row used by the lap picker."""
    lap_number: int
    lap_time_sec: Optional[float] = None
    lap_time_str: Optional[str] = None
    compound: Optional[str] = None
    tyre_life: Optional[int] = None
    position: Optional[int] = None
    is_valid: bool = True
    has_telemetry: bool = False


class TelemetryLapListOut(BaseModel):
    race_id: str
    driver_id: str
    driver_code: str
    driver_name: str
    constructor_id: str
    team_color: str
    total_laps: int
    laps: List[TelemetryLapOut]


class TelemetrySampleOut(BaseModel):
    """One telemetry sample along the lap."""
    distance: float
    speed: float
    throttle: float
    brake: float
    rpm: float
    gear: int
    drs: int | None
    drs_open: bool | None
    time: float


class TelemetryTraceOut(BaseModel):
    """A full telemetry trace for one driver on one lap."""
    race_id: str
    driver_id: str
    driver_code: str
    driver_name: str
    constructor_id: str
    team_color: str
    lap_number: int
    lap_time_sec: Optional[float] = None
    lap_time_str: Optional[str] = None
    compound: Optional[str] = None
    distance_unit: str = "m"
    lap_distance: float = 0.0
    max_speed: float = 0.0
    drs_open_pct: float | None = None
    samples: List[TelemetrySampleOut]


class TelemetryComparisonOut(BaseModel):
    race_id: str
    driver_a: TelemetryTraceOut
    driver_b: TelemetryTraceOut


# ---------------------------------------------------------------------------
# Phase 6 - Circuit Analysis schemas
# ---------------------------------------------------------------------------

class CircuitPointOut(BaseModel):
    """One point of the driven racing line, in FastF1 position coordinates (metres)."""
    x: float
    y: float
    distance: float
    time: float | None = None
    speed: float
    throttle: float
    brake: float
    rpm: float
    gear: int
    drs: int | None
    drs_open: bool | None


class CircuitBoundsOut(BaseModel):
    """Bounding box of the racing line, for SVG scaling."""
    min_x: float
    max_x: float
    min_y: float
    max_y: float


class DerivedCornerOut(BaseModel):
    """
    A corner marker **derived** from the racing line (not from track metadata).

    Detection: the path is resampled to a uniform distance grid and the signed
    turn angle is measured over a sliding window; sustained high-angle runs are
    merged into one corner whose apex is the highest-angle sample.
    """
    index: int
    apex_x: float
    apex_y: float
    distance: float
    severity: float = Field(ge=0.0, le=1.0, description="Normalised apex turn angle")


class DrsRangeOut(BaseModel):
    """A contiguous distance range where DRS was observed open on this lap."""
    start_distance: float
    end_distance: float


class StartFinishOut(BaseModel):
    """Lap start point (distance = 0)."""
    x: float
    y: float
    distance: float


class CircuitTraceOut(BaseModel):
    """Phase 6 - one driver's lap mapped onto the circuit."""
    race_id: str
    circuit: CircuitOut
    driver: DriverOut
    constructor: ConstructorOut
    lap_number: int
    lap_time_sec: Optional[float] = None
    lap_time_str: Optional[str] = None
    compound: Optional[str] = None
    lap_distance: float = 0.0
    max_speed: float = 0.0
    bounds: CircuitBoundsOut
    start_finish: Optional[StartFinishOut] = None
    derived_corners: List[DerivedCornerOut] = []
    drs_ranges: List[DrsRangeOut] = []
    points: List[CircuitPointOut] = []


# ---------------------------------------------------------------------------
# Phase 7 - Driver / Team profile schemas
# ---------------------------------------------------------------------------
#
# Documented metric definitions (see README "Driver / Team Analytics"):
#   wins            finish_position = 1
#   podiums         finish_position <= 3
#   poles           grid_position = 1  (race-grid proxy for pole position)
#   fastest_laps    fastest_lap_rank = 1
#   dnfs            finish_position IS NULL (not classified)
#   avg_finish      mean finish_position over classified rows
#   avg_grid        mean grid_position over all rows
#   positions_gained  sum(grid_position - finish_position) over classified rows
#   finish_rate     classified rows / races * 100
# ---------------------------------------------------------------------------

class DriverSeasonStatOut(BaseModel):
    season_year: int
    races: int
    wins: int
    podiums: int
    poles: int
    fastest_laps: int
    dnfs: int
    #: Sum of race-result points (excludes sprint sessions, which are separate
    #: sessions and are not ingested as race results).
    points: float
    #: Official championship total from the standings table (includes sprints).
    standings_points: Optional[float] = None
    championship_position: Optional[int] = None
    best_finish: Optional[int] = None
    avg_finish: Optional[float] = None
    avg_grid: Optional[float] = None
    positions_gained: int = 0
    finish_rate: float = 0.0


class DriverRaceRowOut(BaseModel):
    race_id: str
    season_year: int
    round_number: int
    race_name: str
    circuit_name: Optional[str] = None
    constructor_id: str
    team_color: str
    grid_position: int
    qualifying_position: int | None = None
    finish_position: Optional[int] = None
    position_text: str
    status: str
    points: float
    laps_completed: int
    positions_gained: int = 0
    fastest_lap_rank: Optional[int] = None
    is_dnf: bool = False


class DriverProfileOut(BaseModel):
    driver: DriverOut
    constructor: Optional[ConstructorOut] = None
    seasons: List[DriverSeasonStatOut]
    races: List[DriverRaceRowOut]


class DriverSummaryOut(BaseModel):
    driver: DriverOut
    constructor: Optional[ConstructorOut] = None
    season_year: int
    championship_position: Optional[int] = None
    points: float = 0.0
    wins: int = 0
    podiums: int = 0


class ConstructorDriverContributionOut(BaseModel):
    driver: DriverOut
    points: float
    wins: int
    podiums: int
    share_pct: float


class ConstructorSeasonStatOut(BaseModel):
    season_year: int
    races: int
    wins: int
    podiums: int
    poles: int
    fastest_laps: int
    dnfs: int
    #: Sum of race-result points; see DriverSeasonStatOut.points.
    points: float
    #: Official championship total from the standings table (includes sprints).
    standings_points: Optional[float] = None
    championship_position: Optional[int] = None


class ConstructorRaceRowOut(BaseModel):
    race_id: str
    season_year: int
    round_number: int
    race_name: str
    points: float
    best_finish: Optional[int] = None
    dnfs: int = 0
    fastest_lap: bool = False


class ConstructorProfileOut(BaseModel):
    constructor: ConstructorOut
    seasons: List[ConstructorSeasonStatOut]
    drivers: List[ConstructorDriverContributionOut]
    races: List[ConstructorRaceRowOut]


class ConstructorSummaryOut(BaseModel):
    constructor: ConstructorOut
    season_year: int
    championship_position: Optional[int] = None
    points: float = 0.0
    wins: int = 0
    podiums: int = 0


# ---------------------------------------------------------------------------
# Phase 8 - Race Replay
# ---------------------------------------------------------------------------

class ReplayTrackOut(BaseModel):
    """Circuit outline (derived from the fastest stored lap) in integer decimetres."""
    points: List[int]
    min_x: int
    max_x: int
    min_y: int
    max_y: int
    start_finish: List[int]


class ReplayLapOut(BaseModel):
    lap: int
    compound: Optional[str] = None
    tyre_life: Optional[int] = None
    pos: Optional[int] = None
    pit_in: bool = False


class ReplayDriverOut(BaseModel):
    driver_id: str
    code: str
    full_name: str
    team_id: str
    team_name: str
    team_color: str
    grid: Optional[int] = None
    finish_position: Optional[int] = None
    status: str = ""
    laps_completed: int = 0
    #: Seconds from replay time zero to this driver's first stored sample.
    t0: float
    #: Flat [x, y, x, y, ...] samples on the shared replay clock, decimetres.
    xy: List[int]
    laps: List[ReplayLapOut]
    #: Replay-clock seconds at which each stored lap starts (aligned with laps[]).
    lap_start: List[Optional[float]]


class ReplayOrderChangeOut(BaseModel):
    t: float
    #: Driver indices into ReplayOut.drivers, front of the field first.
    order: List[int]


class ReplayEventOut(BaseModel):
    type: str
    t: float
    lap: Optional[int] = None
    driver_id: Optional[str] = None
    label: str


class ReplayOut(BaseModel):
    race_id: str
    race_name: str
    season_year: int
    round_number: int
    circuit_name: Optional[str] = None
    laps_total: int
    #: Shared replay clock step in seconds (4 Hz).
    sample_dt: float
    duration: float
    track: ReplayTrackOut
    drivers: List[ReplayDriverOut]
    order_changes: List[ReplayOrderChangeOut]
    events: List[ReplayEventOut]

