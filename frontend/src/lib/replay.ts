/**
 * Race Replay helpers (Phase 8).
 *
 * The backend serves replay samples on a uniform clock (``sample_dt``) in
 * integer decimetres; this module turns them into SVG-ready geometry and
 * provides the time -> sample interpolation / running-order lookups used by
 * the replay view.
 */
import type { RaceReplay, ReplayDriver, ReplayOrderChange } from '../types/f1';

export interface InterpolatedSample {
  x: number;
  y: number;
  active: boolean;
}

/** Linear interpolation between the two nearest replay samples (decimetres). */
export function driverSampleAt(driver: ReplayDriver, t: number, dt: number): InterpolatedSample {
  const count = Math.floor(driver.xy.length / 2);
  if (count === 0) return { x: 0, y: 0, active: false };

  const pos = (t - driver.t0) / dt;
  if (pos < 0 || pos > count - 1) return { x: 0, y: 0, active: false };

  const index = Math.floor(pos);
  const next = Math.min(index + 1, count - 1);
  const frac = pos - index;
  const x0 = driver.xy[2 * index];
  const y0 = driver.xy[2 * index + 1];
  const x1 = driver.xy[2 * next];
  const y1 = driver.xy[2 * next + 1];
  return { x: x0 + (x1 - x0) * frac, y: y0 + (y1 - y0) * frac, active: true };
}

/** Last replay-clock time with a stored sample for this driver. */
export function driverLastTime(driver: ReplayDriver, dt: number): number {
  const count = Math.floor(driver.xy.length / 2);
  return driver.t0 + Math.max(0, count - 1) * dt;
}

/** Index into ``driver.laps`` for the lap in progress at time ``t`` (-1 before data starts). */
export function currentLapIndex(driver: ReplayDriver, t: number): number {
  let best = -1;
  for (let i = 0; i < driver.lap_start.length; i += 1) {
    const start = driver.lap_start[i];
    if (start == null) continue;
    if (start <= t + 1e-6) best = i;
    else break;
  }
  return best;
}

/** Running order (driver indices into ``replay.drivers``) at replay time ``t``. */
export function orderAt(changes: ReplayOrderChange[], t: number): number[] {
  if (changes.length === 0) return [];
  let lo = 0;
  let hi = changes.length - 1;
  let best = 0;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (changes[mid].t <= t) {
      best = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  return changes[best].order;
}

/** ``m:ss`` clock for replay times. */
export function formatReplayClock(t: number): string {
  const total = Math.max(0, Math.floor(t));
  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  return `${minutes}:${String(seconds).padStart(2, '0')}`;
}

/** True when a driver's stored status means "classified finisher" (incl. lapped). */
export function isFinishedStatus(status: string): boolean {
  return status === 'Finished' || /^\+\d+ Laps?$/.test(status);
}

/** The lap number the current on-track leader is on at time ``t``. */
export function leaderLapAt(replay: RaceReplay, t: number): number | null {
  const order = orderAt(replay.order_changes, t);
  for (const driverIndex of order) {
    const driver = replay.drivers[driverIndex];
    const lapIndex = currentLapIndex(driver, t);
    if (lapIndex >= 0) return driver.laps[lapIndex].lap;
  }
  return null;
}
