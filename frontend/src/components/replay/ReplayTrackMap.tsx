import { forwardRef, useImperativeHandle, useMemo, useRef } from 'react';
import type { RaceReplay } from '../../types/f1';
import { driverSampleAt } from '../../lib/replay';

export interface ReplayMapHandle {
  /** Position every car for replay time ``t`` (called from the parent's animation loop). */
  setTime: (t: number) => void;
}

interface Props {
  replay: RaceReplay;
  selectedDriverId: string | null;
  onSelectDriver: (driverId: string | null) => void;
}

/**
 * Animated track map for the Phase 8 replay.
 *
 * Cars are positioned by writing SVG attributes directly from the parent's
 * requestAnimationFrame loop (`setTime`): the React tree only renders once,
 * so 20 interpolated cars animate at frame rate without re-render cost.
 * Coordinates are decimetres; SVG y is flipped (track y grows upwards).
 */
export const ReplayTrackMap = forwardRef<ReplayMapHandle, Props>(function ReplayTrackMap(
  { replay, selectedDriverId, onSelectDriver },
  ref,
) {
  const carRefs = useRef<Array<SVGGElement | null>>([]);
  const { min_x, max_x, min_y, max_y } = replay.track;
  const spanX = max_x - min_x;
  const spanY = max_y - min_y;
  const span = Math.max(spanX, spanY, 1);
  const pad = span * 0.05;

  const dotR = span * 0.0075;
  const fontSize = span * 0.017;

  const outline = useMemo(() => {
    const points: string[] = [];
    for (let i = 0; i < replay.track.points.length; i += 2) {
      const x = replay.track.points[i];
      const y = max_y - replay.track.points[i + 1];
      points.push(`${x},${y}`);
    }
    return points.join(' ');
  }, [replay, max_y]);

  const [sfx, sfy] = replay.track.start_finish;

  useImperativeHandle(
    ref,
    () => ({
      setTime(t: number) {
        for (let i = 0; i < replay.drivers.length; i += 1) {
          const group = carRefs.current[i];
          if (!group) continue;
          const sample = driverSampleAt(replay.drivers[i], t, replay.sample_dt);
          if (!sample.active) {
            if (group.getAttribute('visibility') !== 'hidden') {
              group.setAttribute('visibility', 'hidden');
            }
            continue;
          }
          if (group.getAttribute('visibility') !== 'visible') {
            group.setAttribute('visibility', 'visible');
          }
          group.setAttribute(
            'transform',
            `translate(${sample.x.toFixed(1)} ${(max_y - sample.y).toFixed(1)})`,
          );
        }
      },
    }),
    [replay, max_y],
  );

  return (
    <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3">
      <svg
        viewBox={`${min_x - pad} ${-pad} ${spanX + pad * 2} ${spanY + pad * 2}`}
        className="w-full track-viewport"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="Animated race replay: car positions per replay time"
        onClick={() => onSelectDriver(null)}
      >
        {/* Track ribbon: wide dark stroke with a lighter centre. */}
        <polyline
          points={outline}
          fill="none"
          stroke="var(--map-edge)"
          strokeWidth={span * 0.022}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        <polyline
          points={outline}
          fill="none"
          stroke="var(--map-track)"
          strokeWidth={span * 0.006}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {/* Start / finish */}
        <g>
          <circle
            cx={sfx}
            cy={max_y - sfy}
            r={span * 0.009}
            fill="var(--canvas)"
            stroke="var(--text)"
            strokeWidth={span * 0.0035}
          />
          <text
            x={sfx}
            y={max_y - sfy - span * 0.024}
            fill="var(--text)"
            fontSize={fontSize}
            fontFamily="monospace"
            textAnchor="middle"
          >
            S/F
          </text>
        </g>

        {/* Cars */}
        {replay.drivers.map((driver, index) => (
          <g
            key={driver.driver_id}
            ref={(element) => {
              carRefs.current[index] = element;
            }}
            visibility="hidden"
            className="cursor-pointer"
            onClick={(event) => {
              event.stopPropagation();
              onSelectDriver(selectedDriverId === driver.driver_id ? null : driver.driver_id);
            }}
          >
            {selectedDriverId === driver.driver_id && (
              <circle
                r={dotR * 2.1}
                fill="none"
                stroke="var(--text)"
                strokeWidth={dotR * 0.45}
                opacity={0.9}
              />
            )}
            <circle r={dotR} fill={driver.team_color} stroke="var(--border-strong)" strokeWidth={dotR * 0.4} />
            <text
              x={dotR * 1.6}
              y={dotR * 0.5}
              fontSize={fontSize}
              fontFamily="monospace"
              fill="var(--text)"
              stroke="var(--canvas)"
              strokeWidth={fontSize * 0.16}
              paintOrder="stroke"
            >
              {driver.code}
            </text>
          </g>
        ))}
      </svg>
      <div className="flex items-center justify-between px-1 pt-1 text-[10px] font-mono text-slate-500 uppercase tracking-wide">
        <span>Click a car to follow it</span>
        <span>Positions: stored {Math.round(1 / replay.sample_dt)} Hz telemetry, interpolated</span>
      </div>
    </div>
  );
});
