/**
 * Circuit Analysis helpers (Phase 6).
 *
 * The backend serves the driven racing line in metres (FastF1 position data is
 * decimetres at source and is normalised on ingestion). This module turns those
 * points into SVG geometry, colours them by a chosen channel, and provides the
 * nearest-point lookup used for hover.
 */
import type { CircuitPoint } from '../types/f1';

export type CircuitChannel = 'speed' | 'throttle' | 'brake' | 'gear' | 'drs';

export interface ChannelMeta {
  label: string;
  unit: string;
  min: number;
  max: number;
}

/**
 * Fixed domains per channel: the colour ramp is then comparable between drivers
 * and laps instead of rescaling to whatever happens to be loaded.
 */
export const CHANNEL_META: Record<CircuitChannel, ChannelMeta> = {
  speed: { label: 'Speed', unit: 'km/h', min: 0, max: 360 },
  throttle: { label: 'Throttle', unit: '%', min: 0, max: 100 },
  brake: { label: 'Brake', unit: '%', min: 0, max: 100 },
  gear: { label: 'Gear', unit: '', min: 1, max: 8 },
  drs: { label: 'DRS', unit: '', min: 0, max: 1 },
};

export const CIRCUIT_CHANNELS: CircuitChannel[] = ['speed', 'throttle', 'brake', 'gear', 'drs'];

export function channelValue(point: CircuitPoint, channel: CircuitChannel): number | null {
  switch (channel) {
    case 'speed':
      return point.speed;
    case 'throttle':
      return point.throttle;
    case 'brake':
      return point.brake;
    case 'gear':
      return point.gear;
    case 'drs':
      return point.drs_open == null ? null : Number(point.drs_open);
    default:
      return 0;
  }
}

export function channelT(point: CircuitPoint, channel: CircuitChannel): number | null {
  const meta = CHANNEL_META[channel];
  const span = meta.max - meta.min || 1;
  const raw = channelValue(point, channel);
  return raw === null ? null : Math.max(0, Math.min(1, (raw - meta.min) / span));
}

/** Blue -> cyan -> green -> amber -> red velocity ramp. */
const RAMP: Array<[number, number, number]> = [
  [56, 89, 168],
  [45, 158, 194],
  [62, 187, 118],
  [230, 178, 32],
  [229, 72, 66],
];

export function rampColor(t: number): string {
  const clamped = Math.max(0, Math.min(1, Number.isFinite(t) ? t : 0));
  const scaled = clamped * (RAMP.length - 1);
  const idx = Math.min(RAMP.length - 2, Math.floor(scaled));
  const f = scaled - idx;
  const a = RAMP[idx];
  const b = RAMP[idx + 1];
  const mix = (i: number) => Math.round(a[i] + f * (b[i] - a[i]));
  return `rgb(${mix(0)}, ${mix(1)}, ${mix(2)})`;
}

export function rampStops(steps = 5): string[] {
  return Array.from({ length: steps + 1 }, (_, i) => rampColor(i / steps));
}

export interface ProjectedPoint extends CircuitPoint {
  sx: number;
  sy: number;
}

/**
 * Project data coordinates into SVG space.
 *
 * `y` is flipped because SVG y grows downward while track coordinates grow
 * upward. Returns the projected points plus the viewBox to use.
 */
export function projectPoints(
  points: CircuitPoint[],
  minX: number,
  maxX: number,
  minY: number,
  maxY: number,
  padRatio = 0.05,
): { projected: ProjectedPoint[]; viewBox: { x: number; y: number; w: number; h: number } } {
  const width = Math.max(1, maxX - minX);
  const height = Math.max(1, maxY - minY);
  const pad = Math.max(width, height) * padRatio;

  const projected: ProjectedPoint[] = points.map((p) => ({
    ...p,
    sx: p.x,
    sy: maxY - p.y,
  }));

  return {
    projected,
    viewBox: {
      x: minX - pad,
      y: 0 - pad,
      w: width + pad * 2,
      h: height + pad * 2,
    },
  };
}

/** Index of the projected point nearest to an SVG-space coordinate. */
export function nearestIndex(projected: ProjectedPoint[], sx: number, sy: number): number {
  let best = 0;
  let bestDist = Number.POSITIVE_INFINITY;
  for (let i = 0; i < projected.length; i += 1) {
    const dx = projected[i].sx - sx;
    const dy = projected[i].sy - sy;
    const d = dx * dx + dy * dy;
    if (d < bestDist) {
      bestDist = d;
      best = i;
    }
  }
  return best;
}

/** Convert a pointer event position into SVG user coordinates (meet scaling). */
export function pointerToSvg(
  rect: { left: number; top: number; width: number; height: number },
  viewBox: { x: number; y: number; w: number; h: number },
  clientX: number,
  clientY: number,
): { sx: number; sy: number } {
  const scale = Math.min(rect.width / viewBox.w, rect.height / viewBox.h) || 1;
  const offsetX = (rect.width - viewBox.w * scale) / 2;
  const offsetY = (rect.height - viewBox.h * scale) / 2;
  return {
    sx: (clientX - rect.left - offsetX) / scale + viewBox.x,
    sy: (clientY - rect.top - offsetY) / scale + viewBox.y,
  };
}

/**
 * Group consecutive segments into colour buckets so the whole lap renders as a
 * handful of <path> elements instead of one element per segment.
 */
export function bucketPaths(
  projected: ProjectedPoint[],
  channel: CircuitChannel,
  buckets = 12,
): Array<{ t: number; color: string; d: string }> {
  const groups: Array<{ t: number; d: string[] }> = Array.from({ length: buckets }, (_, i) => ({
    t: i / (buckets - 1),
    d: [],
  }));

  const unknown: string[] = [];
  for (let i = 1; i < projected.length; i += 1) {
    const a = projected[i - 1];
    const b = projected[i];
    const start = channelT(a, channel);
    const end = channelT(b, channel);
    const segments = start === null || end === null
      ? unknown
      : groups[Math.round((start + end) / 2 * (buckets - 1))].d;
    segments.push(`M ${a.sx.toFixed(2)} ${a.sy.toFixed(2)} L ${b.sx.toFixed(2)} ${b.sy.toFixed(2)}`);
  }

  return [...groups, { t: -1, d: unknown }]
    .filter((g) => g.d.length > 0)
    .map((g) => ({ t: g.t, color: g.t < 0 ? '#64748B' : rampColor(g.t), d: g.d.join(' ') }));
}

/** Path string for the segment of the lap between two distances (e.g. a DRS zone). */
export function pathBetweenDistances(projected: ProjectedPoint[], from: number, to: number): string {
  const parts: string[] = [];
  let started = false;
  for (let i = 1; i < projected.length; i += 1) {
    const a = projected[i - 1];
    const b = projected[i];
    if (b.distance < from || a.distance > to) continue;
    if (!started) {
      parts.push(`M ${a.sx.toFixed(2)} ${a.sy.toFixed(2)}`);
      started = true;
    }
    parts.push(`L ${b.sx.toFixed(2)} ${b.sy.toFixed(2)}`);
  }
  return parts.join(' ');
}

/** Index of the projected point closest to a given lap distance. */
export function indexAtDistance(points: Array<{ distance: number }>, distance: number): number {
  let best = 0;
  let bestDelta = Number.POSITIVE_INFINITY;
  for (let i = 0; i < points.length; i += 1) {
    const delta = Math.abs(points[i].distance - distance);
    if (delta < bestDelta) {
      bestDelta = delta;
      best = i;
    }
  }
  return best;
}
