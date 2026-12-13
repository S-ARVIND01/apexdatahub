import type { CircuitPoint } from '../types/f1';

const SECTION_METRES = 100;
const PLOT_METRES = 25;
const MAX_DISTANCE_GAP = 75;
const MAX_TIME_GAP = 2;

export const DELTA_GAIN = '#2dd4bf';
export const DELTA_LOSS = '#fb923c';
export const DELTA_EVEN = '#cbd5e1';
export const DELTA_MISSING = '#475569';

interface TimingPoint { distance: number; time: number }

function timing(points: CircuitPoint[]) {
  const samples: TimingPoint[] = [];
  for (const point of points) {
    if (point.time == null || !Number.isFinite(point.time) || !Number.isFinite(point.distance)) continue;
    if (samples.at(-1)?.distance === point.distance) continue;
    samples.push({ distance: point.distance, time: point.time });
  }
  const gaps = samples.slice(1).flatMap((point, index) => {
    const previous = samples[index];
    const elapsed = point.time - previous.time;
    return point.distance - previous.distance > MAX_DISTANCE_GAP || elapsed > MAX_TIME_GAP || elapsed < 0
      ? [{ from: previous.distance, to: point.distance }]
      : [];
  });
  return { samples, gaps };
}

function timeAt(samples: TimingPoint[], distance: number): number | null {
  let left = 0;
  let right = samples.length;
  while (left < right) {
    const mid = (left + right) >>> 1;
    if (samples[mid].distance < distance) left = mid + 1;
    else right = mid;
  }
  const end = samples[left];
  if (end?.distance === distance) return end.time;
  const start = samples[left - 1];
  if (!start || !end) return null;
  return start.time + (end.time - start.time) * (distance - start.distance) / (end.distance - start.distance);
}

export function circuitDelta(reference: CircuitPoint[], comparison: CircuitPoint[]) {
  const a = timing(reference);
  const b = timing(comparison);
  const start = Math.max(a.samples[0]?.distance ?? Infinity, b.samples[0]?.distance ?? Infinity);
  const end = Math.min(a.samples.at(-1)?.distance ?? -Infinity, b.samples.at(-1)?.distance ?? -Infinity);
  const gaps = [...a.gaps, ...b.gaps];
  const raw = (distance: number) => {
    if (distance < start || distance > end || gaps.some((gap) => distance > gap.from && distance < gap.to)) return null;
    const refTime = timeAt(a.samples, distance);
    const comparisonTime = timeAt(b.samples, distance);
    return refTime == null || comparisonTime == null ? null : comparisonTime - refTime;
  };
  const first = [start, ...gaps.map((gap) => gap.to)].sort((x, y) => x - y)
    .find((distance) => Number.isFinite(distance) && raw(distance) != null);
  const origin = first == null ? null : raw(first);
  const deltaAt = (distance: number) => {
    const value = raw(distance);
    return origin == null || value == null ? null : value - origin;
  };

  const extent = reference.at(-1)?.distance ?? 0;
  const sections = Array.from({ length: Math.max(0, Math.ceil(extent / SECTION_METRES)) }, (_, index) => {
    const from = Math.max(start, index * SECTION_METRES);
    const to = Math.min(end, (index + 1) * SECTION_METRES);
    const begin = raw(from);
    const finish = raw(to);
    const change = from < to && begin != null && finish != null
      && !gaps.some((gap) => gap.from < to && gap.to > from) ? finish - begin : null;
    return { from, to, change };
  });
  const rowDistances = new Set(Array.from(
    { length: Math.max(0, Math.floor(extent / PLOT_METRES) + 1) }, (_, i) => i * PLOT_METRES,
  ));
  if (Number.isFinite(start) && start < end) {
    rowDistances.add(start);
    rowDistances.add(end);
    for (const gap of gaps) {
      const from = Math.max(gap.from, start);
      const to = Math.min(gap.to, end);
      if (from < to) rowDistances.add((from + to) / 2);
    }
  }
  const rows = [...rowDistances].sort((x, y) => x - y)
    .map((distance) => ({ distance, value: deltaAt(distance) }));
  const sectionAt = (distance: number) => {
    const section = sections[Math.floor(distance / SECTION_METRES)];
    return section && distance >= section.from && distance <= section.to ? section.change : null;
  };
  return { rows, deltaAt, sectionAt, hasData: sections.some((section) => section.change != null) };
}

export function deltaColor(change: number | null): string {
  if (change == null) return DELTA_MISSING;
  if (change < -0.01) return DELTA_GAIN;
  if (change > 0.01) return DELTA_LOSS;
  return DELTA_EVEN;
}

export function formatCircuitDelta(value: number | null): string {
  if (value == null) return 'No shared timing';
  const rounded = Number(value.toFixed(3));
  return `${rounded > 0 ? '+' : ''}${rounded.toFixed(3)} s`;
}
