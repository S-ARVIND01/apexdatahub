/**
 * useReplay - data fetching for the Phase 8 Race Replay view.
 *
 * Mirrors `useCircuit` for availability handling: a 404 means the race has no
 * ingested telemetry, which is shown as an ingest notice rather than an error.
 * Payloads are a few MB, so resolved replays are cached per race in a module
 * map to keep tab switches instant; the hook derives its return value during
 * render (fetch outcomes only arrive asynchronously) so no state is set inside
 * an effect.
 */
import { useEffect, useState } from 'react';
import { f1Api } from '../lib/api';
import type { RaceReplay } from '../types/f1';

export interface ReplayState {
  available: boolean;
  replay: RaceReplay | null;
  loading: boolean;
  error: string | null;
  reload: () => void;
}

interface FetchOutcome {
  key: string;
  replay?: RaceReplay;
  error?: string;
  unavailable?: boolean;
}

const replayCache = new Map<string, RaceReplay>();

export function useReplay(raceId: string): ReplayState {
  const [outcome, setOutcome] = useState<FetchOutcome | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  const reload = () => {
    replayCache.delete(raceId);
    setOutcome(null);
    setReloadTick((v) => v + 1);
  };

  useEffect(() => {
    if (replayCache.get(raceId)) return; // cache hit: nothing to fetch
    let cancelled = false;

    f1Api
      .getTelemetryStatus(raceId)
      .then((status) => {
        if (cancelled) return;
        if (status.coverage !== 'full_replay') {
          setOutcome({ key: raceId, unavailable: true });
          return;
        }
        return f1Api.getReplay(raceId).then((data) => {
          if (cancelled) return;
          replayCache.set(raceId, data);
          setOutcome({ key: raceId, replay: data });
        });
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        const message = err instanceof Error ? err.message : 'Failed to load replay.';
        if (message.includes('404')) {
          setOutcome({ key: raceId, unavailable: true });
        } else {
          setOutcome({ key: raceId, error: message });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [raceId, reloadTick]);

  const cached = replayCache.get(raceId) ?? null;
  const fresh = outcome && outcome.key === raceId ? outcome : null;
  const replay = fresh?.replay ?? cached;
  const error = fresh?.error ?? null;
  const available = !fresh?.unavailable;

  return {
    available,
    replay,
    loading: replay === null && error === null && available,
    error,
    reload,
  };
}
