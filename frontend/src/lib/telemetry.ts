import type { TelemetrySample, TelemetryTrace } from '../types/f1';

export interface TelemetryRow {
  distance: number;
  [key: string]: number | null;
}

export type ChannelPicker = (sample: TelemetrySample) => number | null;

export const CHANNEL_PICKERS: Record<string, ChannelPicker> = {
  speed: (s) => s.speed,
  throttle: (s) => s.throttle,
  brake: (s) => s.brake,
  rpm: (s) => s.rpm,
  gear: (s) => s.gear,
  drs: (s) => (s.drs_open == null ? null : Number(s.drs_open)),
};

function valueAt(samples: TelemetrySample[], distance: number, pick: (sample: TelemetrySample) => number): number;
function valueAt(samples: TelemetrySample[], distance: number, pick: ChannelPicker): number | null;
function valueAt(samples: TelemetrySample[], distance: number, pick: ChannelPicker): number | null {
  const first = samples[0];
  const last = samples[samples.length - 1];
  if (distance <= first.distance) return pick(first);
  if (distance >= last.distance) return pick(last);

  let lo = 0;
  let hi = samples.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (samples[mid].distance < distance) lo = mid + 1;
    else hi = mid - 1;
  }
  const right = samples[lo];
  const left = samples[Math.max(0, lo - 1)];
  const rightValue = pick(right);
  if (right.distance === distance) return rightValue;
  const leftValue = pick(left);
  if (leftValue === null || rightValue === null) return null;
  const span = right.distance - left.distance;
  const t = span === 0 ? 0 : (distance - left.distance) / span;
  return leftValue + t * (rightValue - leftValue);
}

/** One chart row per telemetry sample (single-driver view). */
export function traceRows(trace: TelemetryTrace): TelemetryRow[] {
  return trace.samples.map((s) => ({
    distance: Math.round(s.distance),
    speed: s.speed,
    throttle: s.throttle,
    brake: s.brake,
    rpm: s.rpm,
    gear: s.gear,
    drs: s.drs_open == null ? null : Number(s.drs_open),
  }));
}

/**
 * Resample two traces onto a shared distance grid so both drivers are compared
 * at the same points along the lap ("linked to distance along the lap").
 */
export function compareRows(
  a: TelemetryTrace,
  b: TelemetryTrace,
  labelA = 'a',
  labelB = 'b',
  step = 25,
): TelemetryRow[] {
  const maxDistance = Math.max(
    a.samples[a.samples.length - 1]?.distance ?? 0,
    b.samples[b.samples.length - 1]?.distance ?? 0,
  );
  if (!Number.isFinite(maxDistance) || maxDistance <= 0) return [];

  const rows: TelemetryRow[] = [];
  for (let d = 0; d <= maxDistance; d += step) {
    const row: TelemetryRow = { distance: Math.round(d) };
    for (const [key, pick] of Object.entries(CHANNEL_PICKERS)) {
      row[`${labelA}_${key}`] = valueAt(a.samples, d, pick);
      row[`${labelB}_${key}`] = valueAt(b.samples, d, pick);
    }
    rows.push(row);
  }
  return rows;
}

/** Cumulative lap-time delta (seconds) between two traces at each distance. */
export function timeDeltaRows(
  a: TelemetryTrace,
  b: TelemetryTrace,
  step = 25,
): { distance: number; delta: number }[] {
  const maxDistance = Math.min(
    a.samples[a.samples.length - 1]?.distance ?? 0,
    b.samples[b.samples.length - 1]?.distance ?? 0,
  );
  if (!Number.isFinite(maxDistance) || maxDistance <= 0) return [];

  const rows: { distance: number; delta: number }[] = [];
  for (let d = 0; d <= maxDistance; d += step) {
    const timeA = valueAt(a.samples, d, (s) => s.time);
    const timeB = valueAt(b.samples, d, (s) => s.time);
    rows.push({ distance: Math.round(d), delta: Number((timeA - timeB).toFixed(3)) });
  }
  return rows;
}

/** Shared distance rows for race-to-race comparisons, with explicit gaps. */
export function crossRaceChannelRows(
  a: TelemetryTrace, b: TelemetryTrace, channel: string, sameCircuit: boolean,
): { distance: number; a: number | null; b: number | null }[] {
  const pick = CHANNEL_PICKERS[channel];
  const spanA = a.samples.at(-1)?.distance ?? 0;
  const spanB = b.samples.at(-1)?.distance ?? 0;
  if (!pick || spanA <= 0 || spanB <= 0) return [];

  const sample = (points: TelemetrySample[], distance: number) => {
    if (distance < points[0].distance || distance > points[points.length - 1].distance) return null;
    const index = points.findIndex((point) => point.distance >= distance);
    if (index < 0) return null;
    const right = points[index], left = points[index - 1];
    if (right.distance === distance) return pick(right);
    if (!left || right.distance - left.distance > 75 || right.time - left.time > 2 || right.time < left.time) return null;
    return valueAt(points, distance, pick);
  };
  const step = sameCircuit ? 25 : 1;
  const end = sameCircuit ? Math.max(spanA, spanB) : 100;
  const distances = new Set(Array.from({ length: Math.ceil(end / step) + 1 }, (_, index) => Math.min(end, index * step)));
  for (const [points, span] of [[a.samples, spanA], [b.samples, spanB]] as const) {
    for (let index = 1; index < points.length; index++) {
      const earlier = points[index - 1], later = points[index];
      const elapsed = later.time - earlier.time;
      if (earlier.distance < later.distance && (later.distance - earlier.distance > 75 || elapsed > 2 || elapsed < 0)) {
        const middle = (earlier.distance + later.distance) / 2;
        distances.add(sameCircuit ? middle : middle / span * 100);
      }
    }
  }
  return [...distances].sort((x, y) => x - y).map((distance) => {
    return {
      distance,
      a: sample(a.samples, sameCircuit ? distance : distance / 100 * spanA),
      b: sample(b.samples, sameCircuit ? distance : distance / 100 * spanB),
    };
  });
}

export function formatLapTime(seconds?: number | null): string {
  if (seconds == null || seconds <= 0) return '--:--.---';
  const minutes = Math.floor(seconds / 60);
  const rest = seconds - minutes * 60;
  return `${minutes}:${rest.toFixed(3).padStart(6, '0')}`;
}
