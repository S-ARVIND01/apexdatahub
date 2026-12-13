import { dataColor } from '../../lib/f1-theme';
import React, { useMemo, useRef } from 'react';
import type { CircuitBounds, CircuitPoint, DerivedCorner, DrsRange } from '../../types/f1';
import {
  bucketPaths,
  indexAtDistance,
  nearestIndex,
  pathBetweenDistances,
  pointerToSvg,
  projectPoints,
} from '../../lib/circuit';
import type { CircuitChannel } from '../../lib/circuit';
import { deltaColor } from '../../lib/circuitDelta';

interface Props {
  points: CircuitPoint[];
  bounds: CircuitBounds;
  channel: CircuitChannel;
  corners: DerivedCorner[];
  drsRanges: DrsRange[];
  startFinish?: { x: number; y: number; distance: number };
  hoverDistance: number | null;
  onHoverDistance: (distance: number | null) => void;
  ghostPoints?: CircuitPoint[];
  ghostColor?: string;
  accentColor: string;
  sectionDelta?: (distance: number) => number | null;
}

/**
 * SVG rendering of a lap on its circuit.
 *
 * The racing line is drawn as a small number of <path> elements grouped by
 * channel colour bucket (one element per bucket rather than per segment), with
 * derived corner markers, observed DRS zones and a hover marker that reports
 * the distance along the lap.
 */
export const CircuitMap: React.FC<Props> = ({
  points,
  bounds,
  channel,
  corners,
  drsRanges,
  startFinish,
  hoverDistance,
  onHoverDistance,
  ghostPoints,
  ghostColor = '#94A3B8',
  accentColor,
  sectionDelta,
}) => {
  const svgRef = useRef<SVGSVGElement>(null);

  const { projected, viewBox } = useMemo(
    () => projectPoints(points, bounds.min_x, bounds.max_x, bounds.min_y, bounds.max_y),
    [points, bounds],
  );

  const ghost = useMemo(() => {
    if (!ghostPoints || ghostPoints.length < 2) return null;
    return projectPoints(ghostPoints, bounds.min_x, bounds.max_x, bounds.min_y, bounds.max_y).projected;
  }, [ghostPoints, bounds]);

  const buckets = useMemo(() => {
    if (!sectionDelta) return bucketPaths(projected, channel);
    const groups = new Map<string, string[]>();
    for (let i = 1; i < projected.length; i++) {
      const a = projected[i - 1];
      const b = projected[i];
      const color = deltaColor(sectionDelta((a.distance + b.distance) / 2));
      const segments = groups.get(color) ?? [];
      segments.push(`M ${a.sx} ${a.sy} L ${b.sx} ${b.sy}`);
      groups.set(color, segments);
    }
    return [...groups].map(([color, segments]) => ({ color, d: segments.join(' ') }));
  }, [projected, channel, sectionDelta]);
  const unit = Math.max(viewBox.w, viewBox.h);

  const hoverIndex = hoverDistance != null && projected.length > 0 ? indexAtDistance(projected, hoverDistance) : null;
  const hoverPoint = hoverIndex != null ? projected[hoverIndex] : null;

  const handleMove = (event: React.MouseEvent<SVGSVGElement>) => {
    const svg = svgRef.current;
    if (!svg || projected.length === 0) return;
    const rect = svg.getBoundingClientRect();
    const { sx, sy } = pointerToSvg(rect, viewBox, event.clientX, event.clientY);
    const index = nearestIndex(projected, sx, sy);
    onHoverDistance(projected[index].distance);
  };

  return (
    <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3">
      <svg
        ref={svgRef}
        viewBox={`${viewBox.x} ${viewBox.y} ${viewBox.w} ${viewBox.h}`}
        className="w-full track-viewport cursor-crosshair"
        onMouseMove={handleMove}
        onMouseLeave={() => onHoverDistance(null)}
        role="img"
        aria-label={sectionDelta ? 'Circuit map showing local time gains and losses' : 'Circuit racing line coloured by telemetry channel'}
      >
        {/* Ghost comparison line */}
        {ghost && (
          <polyline
            points={ghost.map((p) => `${p.sx},${p.sy}`).join(' ')}
            fill="none"
            stroke={dataColor(ghostColor)}
            strokeWidth={unit * 0.0035}
            strokeOpacity={0.55}
            strokeDasharray={`${unit * 0.012} ${unit * 0.008}`}
          />
        )}

        {/* Main racing line, coloured by channel bucket */}
        {buckets.map((bucket) => (
          <path
            key={bucket.color}
            d={bucket.d}
            fill="none"
            stroke={dataColor(bucket.color)}
            strokeWidth={unit * 0.009}
            strokeLinecap="round"
          />
        ))}

        {/* Observed DRS zones */}
        {!sectionDelta && drsRanges.map((range, index) => {
          const d = pathBetweenDistances(projected, range.start_distance, range.end_distance);
          if (!d) return null;
          return (
            <path
              key={`drs-${index}`}
              d={d}
              fill="none"
              stroke="var(--fastest)"
              strokeWidth={unit * 0.022}
              strokeOpacity={0.28}
              strokeLinecap="round"
            />
          );
        })}

        {/* Start / finish */}
        {startFinish && (
          <g>
            <circle
              cx={startFinish.x}
              cy={bounds.max_y - startFinish.y}
              r={unit * 0.011}
              fill="var(--canvas)"
              stroke="var(--text)"
              strokeWidth={unit * 0.004}
            />
            <text
              x={startFinish.x}
              y={bounds.max_y - startFinish.y - unit * 0.025}
              fill="var(--text)"
              fontSize={unit * 0.028}
              fontFamily="monospace"
              textAnchor="middle"
            >
              S/F
            </text>
          </g>
        )}

        {/* Derived corners */}
        {corners.map((corner) => (
          <g key={`corner-${corner.index}`}>
            <circle
              cx={corner.apex_x}
              cy={bounds.max_y - corner.apex_y}
              r={unit * (0.009 + 0.012 * corner.severity)}
              fill="none"
              stroke={dataColor(accentColor)}
              strokeWidth={unit * 0.0035}
              strokeOpacity={0.9}
            />
            <text
              x={corner.apex_x}
              y={bounds.max_y - corner.apex_y - unit * 0.026}
              fill={dataColor(accentColor, "label")}
              fontSize={unit * 0.026}
              fontFamily="monospace"
              textAnchor="middle"
            >
              {corner.index}
            </text>
          </g>
        ))}

        {/* Hover marker */}
        {hoverPoint && (
          <g>
            <circle
              cx={hoverPoint.sx}
              cy={hoverPoint.sy}
              r={unit * 0.016}
              fill="var(--text)"
              stroke="var(--canvas)"
              strokeWidth={unit * 0.005}
            />
          </g>
        )}
      </svg>
    </div>
  );
};
