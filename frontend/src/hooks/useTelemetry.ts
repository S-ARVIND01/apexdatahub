/**
 * useTelemetry - owns all telemetry data fetching for the Phase 5 view.
 *
 * Keeps `App.tsx` thin and lives beside `useF1Data.ts`. Every remote call is
 * guarded with a cancellation flag so quick driver/lap switches cannot land
 * stale data. Selection changes are issued from event handlers (not effects),
 * which keeps React's "no synchronous setState in an effect" rule satisfied.
 */
import { useCallback, useEffect, useState } from 'react';
import { f1Api } from '../lib/api';
import type {
  TelemetryComparison,
  TelemetryDriver,
  TelemetryLapList,
  TelemetryTrace,
} from '../types/f1';

export interface TelemetryState {
  fetchingDriver: boolean;
  drivers: TelemetryDriver[];
  driverId: string;
  lapList: TelemetryLapList | null;
  lapNumber: number | null;
  trace: TelemetryTrace | null;
  compareEnabled: boolean;
  compareDriverId: string;
  compareLapList: TelemetryLapList | null;
  compareLapNumber: number | null;
  comparison: TelemetryComparison | null;
  loading: boolean;
  compareLoading: boolean;
  error: string | null;
  selectDriver: (id: string) => void;
  selectLap: (lap: number) => void;
  selectCompareDriver: (id: string) => void;
  selectCompareLap: (lap: number) => void;
  toggleCompare: () => void;
  reload: () => void;
}

function selectedLap(list: TelemetryLapList | null, override: number | null, preferFastest: boolean): number | null {
  const available = list?.laps.filter((lap) => lap.has_telemetry) ?? [];
  if (available.some((lap) => lap.lap_number === override)) return override;

  let fastest = available[0];
  if (preferFastest) {
    let bestTime = Infinity;
    for (const lap of available) {
      const time = lap.lap_time_sec;
      if (lap.is_valid && time != null && Number.isFinite(time) && time > 0 && time < bestTime) {
        fastest = lap;
        bestTime = time;
      }
    }
  }
  return fastest?.lap_number ?? null;
}

async function loadDriverLaps(raceId: string, driverId: string, cancelled: () => boolean, onFetch?: () => void) {
  let status = await f1Api.triggerTelemetryIngest(raceId, true, driverId);
  if (!cancelled() && status.status === 'running') onFetch?.();
  while (!cancelled() && status.status === 'running') {
    await new Promise((resolve) => window.setTimeout(resolve, 1000));
    if (cancelled()) return null;
    status = await f1Api.getTelemetryStatus(raceId, driverId);
  }
  if (cancelled()) return null;
  if (!status.is_ingested) throw new Error(status.error || status.message || 'Driver telemetry is unavailable.');
  return f1Api.getTelemetryLaps(raceId, driverId);
}

export function useTelemetry(raceId: string): TelemetryState {
  const [fetchingDriver, setFetchingDriver] = useState(false);
  const [drivers, setDrivers] = useState<TelemetryDriver[]>([]);
  const [driverId, setDriverId] = useState('');
  const [lapList, setLapList] = useState<TelemetryLapList | null>(null);
  const [lapOverride, setLapOverride] = useState<number | null>(null);
  const [trace, setTrace] = useState<TelemetryTrace | null>(null);

  const [compareEnabled, setCompareEnabled] = useState(false);
  const [compareDriverId, setCompareDriverId] = useState('');
  const [compareLapList, setCompareLapList] = useState<TelemetryLapList | null>(null);
  const [compareLapOverride, setCompareLapOverride] = useState<number | null>(null);
  const [comparison, setComparison] = useState<TelemetryComparison | null>(null);

  const [loading, setLoading] = useState(true);
  const [compareLoading, setCompareLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const lapNumber = selectedLap(lapList, lapOverride, compareEnabled);
  const compareLapNumber = selectedLap(compareLapList, compareLapOverride, true);

  const reload = useCallback(() => {
    setError(null);
    setLoading(true);
    setReloadTick((v) => v + 1);
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function loadDrivers() {
      try {
        let list = await f1Api.getTelemetryDrivers(raceId, false, true);
        if (cancelled) return;
        if (!list.length) list = await f1Api.getTelemetryDrivers(raceId);
        if (cancelled) return;
        if (!list.length) throw new Error('Race results and driver telemetry are unavailable.');
        setDrivers(list);
        setDriverId((prev) => (list.some((d) => d.driver_id === prev) ? prev : list[0].driver_id));
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Could not load race drivers.');
        setLoading(false);
      }
    }
    void loadDrivers();
    return () => { cancelled = true; };
  }, [raceId, reloadTick]);

  // --- 2. Laps for the selected driver ------------------------------------
  useEffect(() => {
    if (!driverId) return;
    let cancelled = false;
    loadDriverLaps(raceId, driverId, () => cancelled, () => setFetchingDriver(true))
      .then((list) => {
        if (cancelled || !list) return;
        setLapList(list);
        if (!list.laps.some((lap) => lap.has_telemetry)) {
          setLoading(false);
          setError('No telemetry laps are available for this driver.');
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setLapList(null);
        setLapOverride(null);
        setLoading(false);
        setError(err instanceof Error ? err.message : 'Failed to load telemetry laps.');
      })
      .finally(() => {
        if (!cancelled) setFetchingDriver(false);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, driverId, reloadTick]);

  // --- 3. Trace for the selected driver + lap -----------------------------
  useEffect(() => {
    if (!driverId || lapNumber == null) return;
    let cancelled = false;
    f1Api
      .getTelemetryTrace(raceId, driverId, lapNumber)
      .then((data) => {
        if (cancelled) return;
        setTrace(data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setTrace(null);
        setError(err instanceof Error ? err.message : 'Failed to load telemetry.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, driverId, lapNumber, reloadTick]);

  // --- 4. Laps for the comparison driver ----------------------------------
  useEffect(() => {
    if (!compareEnabled || !compareDriverId) return;
    let cancelled = false;
    loadDriverLaps(raceId, compareDriverId, () => cancelled)
      .then((list) => {
        if (cancelled || !list) return;
        setCompareLapList(list);
        if (!list.laps.some((lap) => lap.has_telemetry)) setCompareLoading(false);
      })
      .catch(() => {
        if (cancelled) return;
        setCompareLapList(null);
        setCompareLapOverride(null);
        setCompareLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [compareEnabled, raceId, compareDriverId]);

  // --- 5. Comparison payload ---------------------------------------------
  useEffect(() => {
    if (!compareEnabled || !driverId || lapNumber == null || !compareDriverId || compareLapNumber == null) {
      return;
    }
    let cancelled = false;
    f1Api
      .getTelemetryComparison(raceId, driverId, lapNumber, compareDriverId, compareLapNumber)
      .then((data) => {
        if (!cancelled) setComparison(data);
      })
      .catch(() => {
        if (!cancelled) setComparison(null);
      })
      .finally(() => {
        if (!cancelled) setCompareLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [compareEnabled, raceId, driverId, lapNumber, compareDriverId, compareLapNumber]);

  // --- Handlers (selection happens here, so effects stay setState-free) ---
  const selectCompareDriver = useCallback((id: string) => {
    if (id === compareDriverId) return;
    setCompareLoading(true);
    setComparison(null);
    setCompareLapList(null);
    setCompareLapOverride(null);
    setCompareDriverId(id);
  }, [compareDriverId]);

  const selectDriver = useCallback((id: string) => {
    if (id === driverId) return;
    if (id === compareDriverId) selectCompareDriver(driverId);
    setLoading(true);
    setTrace(null);
    setComparison(null);
    setFetchingDriver(false);
    setError(null);
    setLapList(null);
    setLapOverride(null);
    setDriverId(id);
  }, [driverId, compareDriverId, selectCompareDriver]);

  const selectLap = useCallback((lap: number) => {
    if (lap === lapNumber) return;
    setLoading(true);
    setTrace(null);
    setComparison(null);
    setError(null);
    setLapOverride(lap);
  }, [lapNumber]);

  const selectCompareLap = useCallback((lap: number) => {
    if (lap === compareLapNumber) return;
    setCompareLoading(true);
    setComparison(null);
    setCompareLapOverride(lap);
  }, [compareLapNumber]);

  const toggleCompare = useCallback(() => {
    setComparison(null);
    if (!compareEnabled) {
      setLapOverride(null);
      setCompareLapOverride(null);
      setCompareLoading(true);
      if (!compareDriverId || compareDriverId === driverId) {
        const other = drivers.find((driver) => driver.driver_id !== driverId);
        if (other) selectCompareDriver(other.driver_id);
      }
    } else {
      setLapOverride(lapNumber);
    }
    setCompareEnabled(!compareEnabled);
  }, [compareEnabled, compareDriverId, driverId, drivers, lapNumber, selectCompareDriver]);

  return {
    fetchingDriver,
    drivers,
    driverId,
    lapList,
    lapNumber,
    trace,
    compareEnabled,
    compareDriverId,
    compareLapList,
    compareLapNumber,
    comparison,
    loading,
    compareLoading,
    error,
    selectDriver,
    selectLap,
    selectCompareDriver,
    selectCompareLap,
    toggleCompare,
    reload,
  };
}
