import { PageHeader } from '../layout/PageHeader';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useReplay } from '../../hooks/useReplay';
import { ReplayTrackMap } from './ReplayTrackMap';
import type { ReplayMapHandle } from './ReplayTrackMap';
import { ReplayTower } from './ReplayTower';
import { ReplayTimeline } from './ReplayTimeline';
import { formatReplayClock, leaderLapAt } from '../../lib/replay';
import { AlertCircle, Loader2 } from 'lucide-react';
import { TelemetryIngestionCard } from '../f1/TelemetryIngestionCard';

interface Props {
  raceId: string;
  raceName: string;
}

const DEFAULT_SPEED = 8;

/**
 * Phase 8 - Race Replay.
 *
 * Replays a stored Grand Prix end to end: cars animate around the circuit
 * from the stored position telemetry (4 Hz samples interpolated at frame
 * rate), while the running order, tyre state and pit markers update as the
 * clock advances. Nothing here needs live data or a network call to FastF1.
 */
export const ReplayPage: React.FC<Props> = ({ raceId, raceName }) => {
  const { available, replay, loading, error, reload: reloadReplay } = useReplay(raceId);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(DEFAULT_SPEED);
  const [viewTime, setViewTime] = useState(0);
  const [selectedDriverId, setSelectedDriverId] = useState<string | null>(null);

  const playback = useRef({ t: 0, playing: false, speed: DEFAULT_SPEED });
  const mapRef = useRef<ReplayMapHandle | null>(null);

  // Mirror UI controls into the animation clock.
  useEffect(() => {
    playback.current.playing = playing;
  }, [playing]);
  useEffect(() => {
    playback.current.speed = speed;
  }, [speed]);

  // Animation loop: advances the clock, drives the map imperatively, and
  // refreshes the readouts at ~5 Hz instead of once per frame.
  useEffect(() => {
    if (!replay) return;
    let raf = 0;
    let last = performance.now();
    let lastUi = 0;
    const tick = (now: number) => {
      const clock = playback.current;
      const realDt = Math.min(0.25, (now - last) / 1000);
      last = now;
      if (clock.playing) {
        clock.t += realDt * clock.speed;
        if (clock.t >= replay.duration) {
          clock.t = replay.duration;
          clock.playing = false;
          setPlaying(false);
        }
      }
      mapRef.current?.setTime(clock.t);
      if (now - lastUi > 200) {
        lastUi = now;
        setViewTime(clock.t);
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [replay]);

  const seek = useCallback(
    (t: number) => {
      const clamped = Math.min(Math.max(0, t), replay?.duration ?? 0);
      playback.current.t = clamped;
      mapRef.current?.setTime(clamped);
      setViewTime(clamped);
    },
    [replay],
  );

  const togglePlay = useCallback(() => {
    if (!replay) return;
    const clock = playback.current;
    if (!clock.playing && clock.t >= replay.duration - 0.01) {
      clock.t = 0; // restart from the beginning
    }
    clock.playing = !clock.playing;
    setPlaying(clock.playing);
  }, [replay]);

  // Keyboard shortcuts: space = play/pause, arrows = seek.
  useEffect(() => {
    if (!replay) return;
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      if (target && ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)) return;
      if (event.code === 'Space') {
        event.preventDefault();
        togglePlay();
      } else if (event.code === 'ArrowLeft') {
        event.preventDefault();
        seek(playback.current.t - 10);
      } else if (event.code === 'ArrowRight') {
        event.preventDefault();
        seek(playback.current.t + 10);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [replay, togglePlay, seek]);

  const currentLap = useMemo(
    () => (replay ? leaderLapAt(replay, viewTime) : null),
    [replay, viewTime],
  );

  return (
    <div className="space-y-6">
      <PageHeader title="Full-race replay" context={replay?.race_name || raceName || raceId}
        description={replay?.circuit_name ? `Historical session at ${replay.circuit_name}. Positions use stored telemetry.`
          : 'Play back a historical Grand Prix using stored position data.'} />
      {replay && <dl className="instrument-strip replay-summary">
        <div><dt>Cars</dt><dd>{replay.drivers.length}</dd></div>
        <div><dt>Laps</dt><dd>{replay.laps_total}</dd></div>
        <div><dt>Duration</dt><dd>{formatReplayClock(replay.duration)}</dd></div>
      </dl>}

      {/* No telemetry ingested */}
      {!available && !loading && (
        <TelemetryIngestionCard
          raceId={raceId}
          raceName={raceName}
          requires="replay"
          featureName="Full Race Replay"
          onIngested={reloadReplay}
        />
      )}

      {available && loading && (
        <div className="flex flex-col items-center justify-center py-20 text-slate-400 gap-3 font-mono text-xs">
          <Loader2 className="w-8 h-8 animate-spin text-negative" />
          Building replay from stored telemetry...
        </div>
      )}

      {available && error && !replay && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          {error}
        </div>
      )}

      {replay && (
        <>
          <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_340px] gap-4">
            <div className="space-y-4">
              <ReplayTrackMap
                ref={mapRef}
                replay={replay}
                selectedDriverId={selectedDriverId}
                onSelectDriver={setSelectedDriverId}
              />
              <ReplayTimeline
                replay={replay}
                time={viewTime}
                playing={playing}
                speed={speed}
                currentLap={currentLap}
                onSeek={seek}
                onTogglePlay={togglePlay}
                onSpeedChange={setSpeed}
              />
            </div>
            <ReplayTower
              replay={replay}
              time={viewTime}
              selectedDriverId={selectedDriverId}
              onSelectDriver={setSelectedDriverId}
            />
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 text-[11px] font-mono text-slate-500 space-y-1">
            <p>
              <span className="text-slate-300">Method:</span> positions are decimated to 4 Hz from the
              stored telemetry and interpolated in the browser; the running order is derived by
              projecting each car's stored position onto the racing line.
            </p>
            <p>
              <span className="text-slate-300">Events:</span> pit stops (box time detected from
              stationary telemetry), lead changes, retirements and the fastest lap all come from the
              stored data. Safety-car and flag periods are not available in this dataset.
            </p>
          </div>
        </>
      )}
    </div>
  );
};
