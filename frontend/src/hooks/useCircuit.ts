/**
 * useCircuit - data fetching for the Phase 6 Circuit Analysis view.
 *
 * Mirrors `useTelemetry` (same selection UX and cancellation guards) but reads
 * the circuit-mapped trace, which additionally carries the position channels.
 */
import { useCallback, useEffect, useState } from 'react';
import { f1Api } from '../lib/api';
import type { CircuitTrace, TelemetryDriver, TelemetryLapList } from '../types/f1';

export interface CircuitState {
  available: boolean;
  drivers: TelemetryDriver[];
  driverId: string;
  lapList: TelemetryLapList | null;
  lapNumber: number | null;
  trace: CircuitTrace | null;
  compareEnabled: boolean;
  compareDriverId: string;
  compareLapList: TelemetryLapList | null;
  compareLapNumber: number | null;
  ghostTrace: CircuitTrace | null;
  loading: boolean;
  error: string | null;
  selectDriver: (id: string) => void;
  selectLap: (lap: number) => void;
  selectCompareDriver: (id: string) => void;
  selectCompareLap: (lap: number) => void;
  toggleCompare: () => void;
  reload: () => void;
}

function firstLapWithTelemetry(list: TelemetryLapList | null): number | null {
  const lap = list?.laps.find((l) => l.has_telemetry);
  return lap ? lap.lap_number : null;
}

export function useCircuit(raceId: string): CircuitState {
  const [available, setAvailable] = useState(true);
  const [drivers, setDrivers] = useState<TelemetryDriver[]>([]);
  const [driverId, setDriverId] = useState('');
  const [lapList, setLapList] = useState<TelemetryLapList | null>(null);
  const [lapNumber, setLapNumber] = useState<number | null>(null);
  const [trace, setTrace] = useState<CircuitTrace | null>(null);

  const [compareEnabled, setCompareEnabled] = useState(false);
  const [compareDriverId, setCompareDriverId] = useState('');
  const [compareLapList, setCompareLapList] = useState<TelemetryLapList | null>(null);
  const [compareLapNumber, setCompareLapNumber] = useState<number | null>(null);
  const [ghostTrace, setGhostTrace] = useState<CircuitTrace | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const reload = useCallback(() => {
    setReloadTick((v) => v + 1);
  }, []);

  // --- 1. Drivers ---------------------------------------------------------
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    f1Api
      .getTelemetryDrivers(raceId, true)
      .then((list) => {
        if (cancelled) return;
        setDrivers(list);
        setAvailable(list.length > 0);
        setDriverId((prev) => (list.some((d) => d.driver_id === prev) ? prev : list[0]?.driver_id ?? ''));
        setError(null);
      })
      .catch(() => {
        if (cancelled) return;
        setDrivers([]);
        setAvailable(false);
        setTrace(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, reloadTick]);

  // --- 2. Laps for the main driver ---------------------------------------
  useEffect(() => {
    if (!driverId) return;
    let cancelled = false;
    f1Api
      .getTelemetryLaps(raceId, driverId, true)
      .then((list) => {
        if (cancelled) return;
        setLapList(list);
        setLapNumber((prev) =>
          prev != null && list.laps.some((l) => l.lap_number === prev && l.has_telemetry)
            ? prev
            : firstLapWithTelemetry(list),
        );
      })
      .catch(() => {
        if (cancelled) return;
        setLapList(null);
        setLapNumber(null);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, driverId]);

  // --- 3. Circuit trace ---------------------------------------------------
  useEffect(() => {
    if (!driverId || lapNumber == null) return;
    let cancelled = false;
    f1Api
      .getCircuitTrace(raceId, driverId, lapNumber)
      .then((data) => {
        if (cancelled) return;
        setTrace(data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setTrace(null);
        setError(err instanceof Error ? err.message : 'Failed to load circuit trace.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, driverId, lapNumber]);

  // --- 4. Comparison driver laps -----------------------------------------
  useEffect(() => {
    if (!compareDriverId) return;
    let cancelled = false;
    f1Api
      .getTelemetryLaps(raceId, compareDriverId, true)
      .then((list) => {
        if (cancelled) return;
        setCompareLapList(list);
        setCompareLapNumber((prev) =>
          prev != null && list.laps.some((l) => l.lap_number === prev && l.has_telemetry)
            ? prev
            : firstLapWithTelemetry(list),
        );
      })
      .catch(() => {
        if (cancelled) return;
        setCompareLapList(null);
        setCompareLapNumber(null);
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, compareDriverId]);

  // --- 5. Ghost trace -----------------------------------------------------
  useEffect(() => {
    if (!compareEnabled || !compareDriverId || compareLapNumber == null) return;
    let cancelled = false;
    f1Api
      .getCircuitTrace(raceId, compareDriverId, compareLapNumber)
      .then((data) => {
        if (!cancelled) setGhostTrace(data);
      })
      .catch(() => {
        if (!cancelled) setGhostTrace(null);
      });
    return () => {
      cancelled = true;
    };
  }, [compareEnabled, raceId, compareDriverId, compareLapNumber]);

  // --- Handlers -----------------------------------------------------------
  const selectDriver = useCallback((id: string) => {
    setLoading(true);
    setDriverId(id);
  }, []);

  const selectLap = useCallback((lap: number) => {
    setLoading(true);
    setLapNumber(lap);
  }, []);

  const selectCompareDriver = useCallback((id: string) => {
    setCompareDriverId(id);
  }, []);

  const selectCompareLap = useCallback((lap: number) => {
    setCompareLapNumber(lap);
  }, []);

  const toggleCompare = useCallback(() => {
    setCompareEnabled((enabled) => {
      if (enabled) return false;
      setCompareDriverId((current) => {
        if (current) return current;
        const other = drivers.find((d) => d.driver_id !== driverId);
        return other?.driver_id ?? driverId;
      });
      return true;
    });
  }, [drivers, driverId]);

  return {
    available,
    drivers,
    driverId,
    lapList,
    lapNumber,
    trace,
    compareEnabled,
    compareDriverId,
    compareLapList,
    compareLapNumber,
    ghostTrace,
    loading,
    error,
    selectDriver,
    selectLap,
    selectCompareDriver,
    selectCompareLap,
    toggleCompare,
    reload,
  };
}
