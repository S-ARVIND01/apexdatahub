import React, { useCallback, useMemo, useRef, useState } from 'react';
import type { RaceReplay } from '../../types/f1';
import { formatReplayClock } from '../../lib/replay';
import { Pause, Play } from 'lucide-react';

const EVENT_STYLE: Record<string, { color: string; label: string }> = {
  start: { color: '#38BDF8', label: 'Race start' },
  lead: { color: '#EF4444', label: 'Lead change' },
  pit: { color: '#F59E0B', label: 'Pit stop' },
  retirement: { color: '#94A3B8', label: 'Retirement' },
  fastest_lap: { color: '#A855F7', label: 'Fastest lap' },
};

const SPEEDS = [1, 2, 4, 8, 16];

interface Props {
  replay: RaceReplay;
  time: number;
  playing: boolean;
  speed: number;
  currentLap: number | null;
  onSeek: (t: number) => void;
  onTogglePlay: () => void;
  onSpeedChange: (speed: number) => void;
}

/**
 * Playback controls + whole-race scrubber (the "lap slider") for Phase 8.
 *
 * The bar spans the full race; faint ticks mark lap starts (from the pole
 * sitter's stored lap times) and coloured markers are the derived events.
 * Click or drag anywhere to seek; event markers jump straight to their moment.
 */
export const ReplayTimeline: React.FC<Props> = ({
  replay,
  time,
  playing,
  speed,
  currentLap,
  onSeek,
  onTogglePlay,
  onSpeedChange,
}) => {
  const barRef = useRef<HTMLDivElement>(null);
  const [dragging, setDragging] = useState(false);
  const duration = replay.duration;

  const seekFromPointer = useCallback(
    (clientX: number) => {
      const element = barRef.current;
      if (!element) return;
      const rect = element.getBoundingClientRect();
      const fraction = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
      onSeek(fraction * duration);
    },
    [duration, onSeek],
  );

  const progress = duration > 0 ? Math.min(1, Math.max(0, time / duration)) : 0;

  const lapTicks = useMemo(() => {
    const reference = replay.drivers[0];
    if (!reference || duration <= 0) return null;
    return reference.lap_start.map((start, index) =>
      start == null || start <= 0 ? null : (
        <div
          key={`lap-${index}`}
          title={`Lap ${index + 1}`}
          className="absolute top-1/2 -translate-y-1/2 w-px h-4 bg-slate-700/70"
          style={{ left: `${(start / duration) * 100}%` }}
        />
      ),
    );
  }, [replay, duration]);

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={onTogglePlay}
          aria-label={playing ? 'Pause replay' : 'Play replay'}
          className="flex items-center justify-center w-10 h-10 rounded-full bg-red-700 hover:bg-red-800 text-on-accent shadow-lg shadow-red-900/30 transition"
        >
          {playing ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5 ml-0.5" />}
        </button>

        <div className="font-mono text-sm text-slate-200 tabular-nums">
          {formatReplayClock(time)} <span className="text-slate-500">/ {formatReplayClock(duration)}</span>
        </div>

        {currentLap != null && (
          <span className="font-mono text-xs text-slate-300 bg-slate-800/80 border border-slate-700 rounded-md px-2 py-1">
            LAP {currentLap} / {replay.laps_total}
          </span>
        )}

        <div className="ml-auto flex items-center gap-1">
          <span className="text-[10px] font-mono text-slate-500 uppercase mr-1">Replay speed</span>
          {SPEEDS.map((option) => (
            <button
              key={option}
              onClick={() => onSpeedChange(option)}
              className={`px-2 py-1 rounded-md text-xs font-mono border transition ${
                speed === option
                  ? 'bg-red-500/20 border-red-500/50 text-negative'
                  : 'border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
            >
              {option}x
            </button>
          ))}
        </div>
      </div>

      {/* Whole-race scrubber */}
      <div
        ref={barRef}
        className="relative h-10 cursor-pointer select-none touch-none"
        onPointerDown={(event) => {
          setDragging(true);
          event.currentTarget.setPointerCapture?.(event.pointerId);
          seekFromPointer(event.clientX);
        }}
        onPointerMove={(event) => {
          if (dragging) seekFromPointer(event.clientX);
        }}
        onPointerUp={() => setDragging(false)}
        onPointerCancel={() => setDragging(false)}
      >
        {lapTicks}

        <div className="absolute inset-x-0 top-1/2 -translate-y-1/2 h-2 rounded-full bg-slate-800" />
        <div
          className="absolute top-1/2 -translate-y-1/2 h-2 rounded-full bg-red-700"
          style={{ width: `${progress * 100}%` }}
        />

        {replay.events.map((event, index) => {
          const style = EVENT_STYLE[event.type] ?? EVENT_STYLE.pit;
          return (
            <button
              key={`event-${index}`}
              title={`${formatReplayClock(event.t)} - ${event.label}`}
              aria-label={event.label}
              className="absolute top-0 -translate-x-1/2 w-2.5 h-2.5 rounded-full border border-slate-950 hover:scale-125 transition-transform"
              style={{ left: `${duration > 0 ? (event.t / duration) * 100 : 0}%`, backgroundColor: style.color }}
              onPointerDown={(event_) => event_.stopPropagation()}
              onClick={(event_) => {
                event_.stopPropagation();
                onSeek(event.t);
              }}
            />
          );
        })}

        <div
          className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-3.5 h-3.5 rounded-full bg-ink shadow pointer-events-none"
          style={{ left: `${progress * 100}%` }}
        />
      </div>

      {/* Legend + shortcuts */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[10px] font-mono text-slate-500">
        {Object.entries(EVENT_STYLE).map(([type, style]) => (
          <span key={type} className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full" style={{ backgroundColor: style.color }} />
            {style.label}
          </span>
        ))}
        <span className="ml-auto hidden sm:block">Space: play/pause - Arrow keys: seek 10 s</span>
      </div>
    </div>
  );
};
