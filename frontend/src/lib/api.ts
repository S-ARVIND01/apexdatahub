/**
 * ApexDataHub API client.
 *
 * Fetch strategy:
 *   1. Try the Vite dev-server proxy at /api/v1.
 *      Only fall through on network-level failures (fetch() throws) or
 *      502/503/504 gateway errors — i.e. the proxy itself is broken.
 *      Real API errors (404, 500, …) are surfaced immediately.
 *   2. Fall back to direct http://127.0.0.1:8000/api/v1 for cases where
 *      the Vite proxy is unavailable (e.g. backend running standalone).
 */
import type {
  RaceRecords,
  AdvancedRaceAnalytics,
  DriverBattle,
  CircuitTrace,
  ConstructorProfile,
  ConstructorStanding,
  ConstructorSummary,
  DriverComparison,
  DriverProfile,
  DriverStanding,
  DriverSummary,
  HealthCheck,
  LapChart,
  PointsProgression,
  RaceOverview,
  RacePace,
  RaceReplay,
  RaceSummary,
  Season,
  SeasonFastestLap,
  TelemetryComparison,
  TelemetryDriver,
  TelemetryLapList,
  TelemetryStatus,
  TelemetryTrace,
  TyreUsage,
} from '../types/f1';


const PROXY_BASE = import.meta.env.VITE_API_BASE ?? '/api/v1';
const DIRECT_BASE = 'http://127.0.0.1:8000/api/v1';

/** Status codes that indicate the proxy/gateway itself failed, not the API. */
const GATEWAY_ERROR_CODES = new Set([502, 503, 504]);

async function fetchJson<T>(endpoint: string, init?: RequestInit): Promise<T> {
  // 1. Try via proxy
  let proxyFailed = false;
  try {
    const res = await fetch(`${PROXY_BASE}${endpoint}`, init);
    if (res.ok) {
      return await res.json() as T;
    }
    // Real API error (404, 422, 500…) — only fall through on gateway errors.
    if (!GATEWAY_ERROR_CODES.has(res.status)) {
      throw new Error(`API Error [${res.status}] ${res.statusText} at ${endpoint}`);
    }
    proxyFailed = true;
  } catch (err: unknown) {
    // TypeError = network failure (proxy unreachable); rethrow real API errors.
    if (err instanceof TypeError) {
      proxyFailed = true;
    } else {
      throw err;
    }
  }

  if (!proxyFailed) {
    // Should not reach here, but guard for safety.
    throw new Error(`Unexpected state for ${endpoint}`);
  }

  // 2. Direct connection fallback
  try {
    const res = await fetch(`${DIRECT_BASE}${endpoint}`, init);
    if (res.ok) {
      return await res.json() as T;
    }
    throw new Error(`API Error [${res.status}] ${res.statusText} at ${endpoint}`);
  } catch (err: unknown) {
    if (err instanceof TypeError) {
      throw new Error(
        `Cannot reach the backend API. Please start the server with:\n  python run.py --reload`
      );
    }
    throw err;
  }
}

export const f1Api = {
  getHealth:                () => fetchJson<HealthCheck>('/health'),
  getSeasons:               () => fetchJson<Season[]>('/seasons'),
  getSeasonRefreshStatus: () => fetchJson<{
    status: 'never_run' | 'running' | 'success' | 'failed';
    last_success_at: string | null;
    last_success_year: number | null;
  }>('/seasons/refresh-status'),
  getSeasonCalendar:   (year: number) => fetchJson<RaceSummary[]>(`/seasons/${year}/races`),
  getRaceOverview:   (raceId: string) => fetchJson<RaceOverview>(`/races/${raceId}/overview`),
  getRacePace: (raceId: string) => fetchJson<RacePace>(`/races/${raceId}/pace`),
  getRecords: (entity: 'driver' | 'team', start?: number, end?: number) => {
    const query = new URLSearchParams({ entity });
    if (start != null) query.set('start', String(start));
    if (end != null) query.set('end', String(end));
    return fetchJson<RaceRecords>(`/analytics/records?${query}`);
  },
  getAdvancedAnalytics: (raceId: string) =>
    fetchJson<AdvancedRaceAnalytics>(`/races/${raceId}/advanced-analytics`),
  getDriverBattle: (raceId: string, reference: string, comparison: string) =>
    fetchJson<DriverBattle>(`/races/${raceId}/battle?${new URLSearchParams({ reference, comparison })}`),
  getDriverStandings:  (year: number) => fetchJson<DriverStanding[]>(`/standings/${year}/drivers`),
  getConstructorStandings: (year: number) => fetchJson<ConstructorStanding[]>(`/standings/${year}/constructors`),
  getLapChart:       (raceId: string) => fetchJson<LapChart>(`/races/${raceId}/lap-chart`),
  getTyreUsage:      (raceId: string) => fetchJson<TyreUsage>(`/races/${raceId}/tyre-usage`),
  getDriverComparison: (raceId: string, driverA: string, driverB: string) =>
    fetchJson<DriverComparison>(`/races/${raceId}/comparison?driver_a=${encodeURIComponent(driverA)}&driver_b=${encodeURIComponent(driverB)}`),
  getPointsProgression: (year: number) => fetchJson<PointsProgression>(`/analytics/${year}/points-progression`),
  getSeasonFastestLaps: (year: number) => fetchJson<SeasonFastestLap[]>(`/analytics/${year}/fastest-laps`),
  getTelemetryDrivers: (raceId: string, position = false, includeClassified = false) =>
    fetchJson<TelemetryDriver[]>(`/races/${raceId}/telemetry/drivers?position=${position}&include_classified=${includeClassified}`),
  getTelemetryLaps: (raceId: string, driverId: string, position = false) =>
    fetchJson<TelemetryLapList>(`/races/${raceId}/telemetry/laps?driver_id=${encodeURIComponent(driverId)}&position=${position}`),
  getTelemetryTrace: (raceId: string, driverId: string, lap: number) =>
    fetchJson<TelemetryTrace>(
      `/races/${raceId}/telemetry?driver_id=${encodeURIComponent(driverId)}&lap=${lap}`,
    ),
  getTelemetryComparison: (
    raceId: string,
    driverA: string,
    lapA: number,
    driverB: string,
    lapB: number,
  ) =>
    fetchJson<TelemetryComparison>(
      `/races/${raceId}/telemetry/compare?driver_a=${encodeURIComponent(driverA)}&lap_a=${lapA}` +
        `&driver_b=${encodeURIComponent(driverB)}&lap_b=${lapB}`,
    ),
  getCircuitTrace: (raceId: string, driverId: string, lap: number) =>
    fetchJson<CircuitTrace>(
      `/races/${raceId}/circuit?driver_id=${encodeURIComponent(driverId)}&lap=${lap}`,
    ),
  getReplay: (raceId: string) => fetchJson<RaceReplay>(`/races/${raceId}/replay`),
  getDrivers: (year: number) => fetchJson<DriverSummary[]>(`/drivers?year=${year}`),
  getDriverProfile: (driverId: string, year: number) =>
    fetchJson<DriverProfile>(`/drivers/${encodeURIComponent(driverId)}?year=${year}`),
  getTelemetryStatus: (raceId: string, driverId?: string) =>
    fetchJson<TelemetryStatus>(`/races/${raceId}/telemetry/status${driverId ? `?driver_id=${encodeURIComponent(driverId)}` : ""}`),
  triggerTelemetryIngest: (raceId: string, onlyIfMissing = false, driverId?: string) => {
    const params = new URLSearchParams();
    if (onlyIfMissing) params.set('only_if_missing', 'true');
    if (driverId) params.set('driver_id', driverId);
    return fetchJson<TelemetryStatus>(
      `/races/${raceId}/telemetry/ingest${params.size ? `?${params}` : ''}`,
      { method: 'POST' },
    );
  },
  getConstructors: (year: number) => fetchJson<ConstructorSummary[]>(`/constructors?year=${year}`),
  getConstructorProfile: (constructorId: string, year: number) =>
    fetchJson<ConstructorProfile>(`/constructors/${encodeURIComponent(constructorId)}?year=${year}`),
};

