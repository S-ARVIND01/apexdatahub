export interface Season {
  year: number;
  total_rounds: number;
  champion_driver_id?: string;
  champion_constructor_id?: string;
  is_active: boolean;
}

export interface Circuit {
  circuit_id: string;
  circuit_name: string;
  country: string;
  city: string;
  length_km?: number;
  corners?: number;
  drs_zones?: number;
  lap_record_time?: string;
  lap_record_driver?: string;
  lap_record_year?: number;
}

export interface Constructor {
  constructor_id: string;
  name: string;
  full_name: string;
  nationality: string;
  color_hex: string;
  secondary_color_hex?: string;
}

export interface Driver {
  driver_id: string;
  driver_number?: number;
  code: string;
  first_name: string;
  last_name: string;
  full_name: string;
  nationality: string;
  country_code?: string;
  permanent_number?: number;
  team_id?: string;
  constructor?: Constructor;
}

export interface RaceResult {
  result_id: string;
  race_id: string;
  driver: Driver;
  constructor: Constructor;
  grid_position: number;
  finish_position?: number;
  position_text: string;
  position_delta: number;
  points: number;
  laps_completed: number;
  status: string;
  time_millis?: number;
  time_string?: string;
  gap_to_leader?: string;
  interval_gap?: string;
  fastest_lap_rank?: number;
  fastest_lap_time?: string;
  fastest_lap_speed?: number;
  pit_stops_count: number;
}

export interface RaceStint {
  stint_id: string;
  race_id: string;
  driver_id: string;
  driver_code: string;
  driver_name: string;
  constructor_id: string;
  team_color: string;
  stint_number: number;
  compound: 'SOFT' | 'MEDIUM' | 'HARD' | 'INTERMEDIATE' | 'WET' | string;
  start_lap: number;
  end_lap: number;
  total_laps: number;
  tyre_age_at_start: number;
}

export interface PitStop {
  pit_stop_id: string;
  race_id: string;
  driver_id: string;
  driver_code: string;
  driver_name: string;
  constructor_id: string;
  team_color: string;
  stop_number: number;
  lap: number;
  pit_time_duration_sec?: number;
  stop_duration_sec?: number;
  stint_compound_before?: string;
  stint_compound_after?: string;
}

export interface Weather {
  record_id: string;
  race_id: string;
  session_type: string;
  air_temp_celsius?: number;
  track_temp_celsius?: number;
  humidity_percent?: number;
  pressure_mbar?: number;
  wind_speed_ms?: number;
  wind_direction_deg?: number;
  rainfall: boolean;
}

export interface RaceSummary {
  race_id: string;
  season_year: number;
  round_number: number;
  race_name: string;
  race_date: string;
  circuit: Circuit;
  laps_total: number;
  winner?: Driver;
  winning_team?: Constructor;
  fastest_lap_driver?: Driver;
  fastest_lap_time?: string;
  pole_driver?: Driver;
  pole_lap_time?: string;
  weather_summary?: string;
  status: string;
}

export interface RacePace {
  total_laps: number;
  missing_classified_laps: number | null;
  drivers: {
    driver_id: string;
    code: string;
    name: string;
    laps: { lap: number; seconds: number | null; exclusion: string | null; rolling_seconds: number | null }[];
    stints: {
      compound: string;
      start_lap: number;
      end_lap: number;
      pit_in_laps: number[];
      clean_laps: number;
      average_seconds: number | null;
      slope_seconds_per_lap: number | null;
    }[];
  }[];
}

export interface RecordRow {
  entity_id: string;
  name: string;
  starts: number;
  wins: number;
  poles: number | null;
  podiums: number;
  fastest_laps: number | null;
  positions_gained: number | null;
  best_grid_gain: number | null;
  comparable_finishes: number;
}

export interface RaceRecords {
  available_seasons: number[];
  seasons: number[];
  classified_races: number;
  qualifying_races: number;
  fastest_lap_races: number;
  rows: RecordRow[];
}

export interface AnalyticsEvent {
  lap: number | null;
  type: string;
  driver_id: string | null;
  label: string;
}

export interface AdvancedRaceAnalytics {
  drivers: {
    driver_id: string;
    code: string;
    name: string;
    grid: number | null;
    finish: number | null;
    qualifying: number | null;
    grid_gain: number | null;
    qualifying_gain: number | null;
    qualifying_improvement: number | null;
    median_seconds: number | null;
    consistency: number | null;
    peer_delta: number | null;
    clean_laps: number;
    matched_laps: number;
    excluded_laps: Record<string, number>;
    strategy: { score: number | null; pit_loss: number | null; pit_laps: number; matched_pit_laps: number; reason: string | null };
    stints: RacePace['drivers'][number]['stints'];
  }[];
  total_laps: number;
  missing_classified_laps: number | null;
  events: AnalyticsEvent[];
}

export interface DriverBattle {
  rows: { lap: number; gap: number | null }[];
  events: AnalyticsEvent[];
  samples?: number;
  within_one_second?: number;
  mean_absolute_gap?: number | null;
  reason: string | null;
}

export interface RaceOverview {
  race: RaceSummary;
  podium: RaceResult[];
  results: RaceResult[];
  stints: RaceStint[];
  pit_stops: PitStop[];
  weather?: Weather;
}

export interface DriverStanding {
  id: string;
  season_year: number;
  position: number;
  points: number;
  wins: number;
  podiums: number;
  driver: Driver;
  constructor: Constructor;
}

export interface ConstructorStanding {
  id: string;
  season_year: number;
  position: number;
  points: number;
  wins: number;
  podiums: number;
  constructor: Constructor;
}

export interface HealthCheck {
  status: string;
  version: string;
  database_connected: boolean;
  total_races_loaded: number;
  total_seasons_loaded: number;
}

// Phase 4 Analytics Interfaces

export interface LapChartEntry {
  lap: number;
  driver_code: string;
  driver_name: string;
  position: number;
  team_color: string;
  constructor_id: string;
}

export interface LapChart {
  race_id: string;
  total_laps: number;
  entries: LapChartEntry[];
}

export interface TyreUsageSummary {
  compound: string;
  total_stints: number;
  total_laps: number;
  drivers_count: number;
  pct_of_race: number;
}

export interface TyreUsage {
  race_id: string;
  total_driver_laps: number;
  compounds: TyreUsageSummary[];
}

export interface PointsProgressionEntry {
  round_number: number;
  race_name: string;
  race_date: string;
  driver_id?: string;
  driver_code?: string;
  constructor_id?: string;
  cumulative_points: number;
  team_color: string;
}

export interface PointsProgression {
  season_year: number;
  drivers: PointsProgressionEntry[][];
  constructors: PointsProgressionEntry[][];
}

export interface DriverComparisonStat {
  driver: Driver;
  constructor: Constructor;
  grid_position: number;
  finish_position?: number;
  position_text: string;
  points: number;
  laps_completed: number;
  fastest_lap_time?: string;
  fastest_lap_speed?: number;
  fastest_lap_rank?: number;
  pit_stops_count: number;
  stints: RaceStint[];
  pit_stops: PitStop[];
}

export interface DriverComparison {
  race_id: string;
  driver_a: DriverComparisonStat;
  driver_b: DriverComparisonStat;
}

export interface SeasonFastestLap {
  race_id: string;
  round_number: number;
  race_name: string;
  driver: Driver;
  constructor: Constructor;
  fastest_lap_time: string;
  fastest_lap_speed?: number;
}

// Phase 5 Telemetry Interfaces

export interface TelemetryDriver {
  driver_id: string;
  driver_code: string;
  driver_name: string;
  constructor_id: string;
  team_color: string;
}

export interface TelemetryStatus {
  race_id: string;
  is_ingested: boolean;
  driver_count: number;
  lap_count: number;
  position_driver_count?: number;
  coverage?: 'none' | 'metadata_only' | 'partial' | 'full_replay';
  status: 'not_ingested' | 'running' | 'ready' | 'failed' | 'not_found';
  message?: string | null;
  error?: string | null;
}

export interface TelemetryLap {
  lap_number: number;
  lap_time_sec?: number;
  lap_time_str?: string;
  compound?: string;
  tyre_life?: number;
  position?: number;
  is_valid: boolean;
  has_telemetry: boolean;
}

export interface TelemetryLapList {
  race_id: string;
  driver_id: string;
  driver_code: string;
  driver_name: string;
  constructor_id: string;
  team_color: string;
  total_laps: number;
  laps: TelemetryLap[];
}

export interface TelemetrySample {
  distance: number;
  speed: number;
  throttle: number;
  brake: number;
  rpm: number;
  gear: number;
  drs: number | null;
  drs_open: boolean | null;
  time: number;
}

export interface TelemetryTrace {
  race_id: string;
  driver_id: string;
  driver_code: string;
  driver_name: string;
  constructor_id: string;
  team_color: string;
  lap_number: number;
  lap_time_sec?: number;
  lap_time_str?: string;
  compound?: string;
  distance_unit: string;
  lap_distance: number;
  max_speed: number;
  drs_open_pct: number | null;
  samples: TelemetrySample[];
}

export interface TelemetryComparison {
  race_id: string;
  driver_a: TelemetryTrace;
  driver_b: TelemetryTrace;
}

// Phase 6 Circuit Analysis Interfaces

export interface CircuitPoint {
  x: number;
  y: number;
  distance: number;
  time?: number | null;
  speed: number;
  throttle: number;
  brake: number;
  rpm: number;
  gear: number;
  drs: number | null;
  drs_open: boolean | null;
}

export interface CircuitBounds {
  min_x: number;
  max_x: number;
  min_y: number;
  max_y: number;
}

export interface DerivedCorner {
  index: number;
  apex_x: number;
  apex_y: number;
  distance: number;
  severity: number;
}

export interface DrsRange {
  start_distance: number;
  end_distance: number;
}

export interface CircuitTrace {
  race_id: string;
  circuit: Circuit;
  driver: Driver;
  constructor: Constructor;
  lap_number: number;
  lap_time_sec?: number;
  lap_time_str?: string;
  compound?: string;
  lap_distance: number;
  max_speed: number;
  bounds: CircuitBounds;
  start_finish?: { x: number; y: number; distance: number };
  derived_corners: DerivedCorner[];
  drs_ranges: DrsRange[];
  points: CircuitPoint[];
}

// Phase 7 Driver / Team profile interfaces

export interface DriverSeasonStat {
  season_year: number;
  races: number;
  wins: number;
  podiums: number;
  poles: number;
  fastest_laps: number;
  dnfs: number;
  points: number;
  standings_points?: number;
  championship_position?: number;
  best_finish?: number;
  avg_finish?: number;
  avg_grid?: number;
  positions_gained: number;
  finish_rate: number;
}

export interface DriverRaceRow {
  race_id: string;
  season_year: number;
  round_number: number;
  race_name: string;
  circuit_name?: string;
  constructor_id: string;
  team_color: string;
  grid_position: number;
  qualifying_position?: number | null;
  finish_position?: number;
  position_text: string;
  status: string;
  points: number;
  laps_completed: number;
  positions_gained: number;
  fastest_lap_rank?: number;
  is_dnf: boolean;
}

export interface DriverProfile {
  driver: Driver;
  constructor?: Constructor;
  seasons: DriverSeasonStat[];
  races: DriverRaceRow[];
}

export interface DriverSummary {
  driver: Driver;
  constructor?: Constructor;
  season_year: number;
  championship_position?: number;
  points: number;
  wins: number;
  podiums: number;
}

export interface ConstructorDriverContribution {
  driver: Driver;
  points: number;
  wins: number;
  podiums: number;
  share_pct: number;
}

export interface ConstructorSeasonStat {
  season_year: number;
  races: number;
  wins: number;
  podiums: number;
  poles: number;
  fastest_laps: number;
  dnfs: number;
  points: number;
  standings_points?: number;
  championship_position?: number;
}

export interface ConstructorRaceRow {
  race_id: string;
  season_year: number;
  round_number: number;
  race_name: string;
  points: number;
  best_finish?: number;
  dnfs: number;
  fastest_lap: boolean;
}

export interface ConstructorProfile {
  constructor: Constructor;
  seasons: ConstructorSeasonStat[];
  drivers: ConstructorDriverContribution[];
  races: ConstructorRaceRow[];
}

export interface ConstructorSummary {
  constructor: Constructor;
  season_year: number;
  championship_position?: number;
  points: number;
  wins: number;
  podiums: number;
}



// ---------------------------------------------------------------------------
// Phase 8 - Race Replay
// ---------------------------------------------------------------------------

export interface ReplayTrack {
  /** Flat [x, y, x, y, ...] outline points in integer decimetres. */
  points: number[];
  min_x: number;
  max_x: number;
  min_y: number;
  max_y: number;
  start_finish: number[];
}

export interface ReplayLap {
  lap: number;
  compound?: string;
  tyre_life?: number;
  pos?: number;
  pit_in: boolean;
}

export interface ReplayDriver {
  driver_id: string;
  code: string;
  full_name: string;
  team_id: string;
  team_name: string;
  team_color: string;
  grid?: number;
  finish_position?: number;
  status: string;
  laps_completed: number;
  /** Replay-clock seconds to this driver's first stored sample. */
  t0: number;
  /** Flat [x, y, ...] samples on the shared 4 Hz replay clock, decimetres. */
  xy: number[];
  laps: ReplayLap[];
  /** Replay-clock start of each stored lap (aligned with laps[]). */
  lap_start: (number | null)[];
}

export interface ReplayOrderChange {
  t: number;
  /** Driver indices into RaceReplay.drivers, front of the field first. */
  order: number[];
}

export interface ReplayEvent {
  type: 'start' | 'pit' | 'lead' | 'retirement' | 'fastest_lap';
  t: number;
  lap?: number;
  driver_id?: string;
  label: string;
}

export interface RaceReplay {
  race_id: string;
  race_name: string;
  season_year: number;
  round_number: number;
  circuit_name?: string;
  laps_total: number;
  sample_dt: number;
  duration: number;
  track: ReplayTrack;
  drivers: ReplayDriver[];
  order_changes: ReplayOrderChange[];
  events: ReplayEvent[];
}
