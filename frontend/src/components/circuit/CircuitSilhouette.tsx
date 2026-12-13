import outlines from '../../assets/circuit-outlines.json';

const circuits: Record<string, { points: string }> = outlines;

/** Decorative silhouettes sampled from stored race-lap position data. */
export function CircuitSilhouette({ circuitId }: { circuitId?: string }) {
  const outline = circuitId && circuits[circuitId];
  if (!outline) return null;

  return <svg className="circuit-silhouette" viewBox="0 0 480 330" aria-hidden="true">
    <polyline points={outline.points} />
  </svg>;
}
