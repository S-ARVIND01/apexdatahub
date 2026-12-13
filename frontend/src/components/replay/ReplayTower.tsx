import React, { useMemo } from 'react';
import type { RaceReplay } from '../../types/f1';
import { currentLapIndex, driverLastTime, isFinishedStatus, orderAt } from '../../lib/replay';
import { TyreBadge } from '../f1/TyreBadge';

interface Props {
  replay: RaceReplay;
  time: number;
  selectedDriverId: string | null;
  onSelectDriver: (driverId: string | null) => void;
}

/**
 * Running order tower for the Phase 8 replay.
 *
 * Order comes from the backend's order timeline (derived by projecting stored
 * positions onto the racing line); tyre compound and pit laps come from the
 * stored per-lap classification, so they update as the replay crosses laps.
 */
export const ReplayTower: React.FC<Props> = ({ replay, time, selectedDriverId, onSelectDriver }) => {
  const order = useMemo(() => orderAt(replay.order_changes, time), [replay, time]);

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300">
          Running order
        </h3>
        <span className="text-[10px] font-mono text-slate-500 uppercase">{order.length} cars</span>
      </div>

      <ol className="space-y-1 overflow-y-auto max-h-[640px] pr-1">
        {order.map((driverIndex, position) => {
          const driver = replay.drivers[driverIndex];
          const ended = time > driverLastTime(driver, replay.sample_dt);
          const finished = ended && isFinishedStatus(driver.status);
          const retired = ended && !finished;
          const lapIndex = currentLapIndex(driver, time);
          const lap = lapIndex >= 0 && lapIndex < driver.laps.length ? driver.laps[lapIndex] : null;
          const selected = selectedDriverId === driver.driver_id;

          return (
            <li
              key={driver.driver_id}
              onClick={() => onSelectDriver(selected ? null : driver.driver_id)}
              className={`flex items-center gap-2 rounded-lg px-2 py-1.5 border cursor-pointer transition ${
                selected
                  ? 'border-red-500/60 bg-red-500/10'
                  : 'border-transparent hover:border-slate-700 hover:bg-slate-800/40'
              } ${retired ? 'opacity-45' : finished ? 'opacity-75' : ''}`}
            >
              <span className="w-5 text-right font-mono text-xs text-slate-400">{position + 1}</span>
              <span className="w-1 self-stretch rounded" style={{ backgroundColor: driver.team_color }} />
              <span className="w-9 font-mono text-xs font-bold text-ink">{driver.code}</span>
              <span className="flex-1 truncate text-[11px] text-slate-400">{driver.full_name || driver.team_name}</span>
              {!ended && lap && (
                <span className="flex items-center gap-1.5">
                  {lap.pit_in && (
                    <span
                      title="Pit stop on this lap"
                      className="text-[9px] font-mono text-amber-ink border border-amber-500/40 rounded px-1 py-px"
                    >
                      PIT
                    </span>
                  )}
                  {lap.compound && <TyreBadge compound={lap.compound} laps={lap.tyre_life ?? undefined} size="sm" />}
                </span>
              )}
              {finished && (
                <span title={driver.status} className="text-[9px] font-mono text-positive uppercase">
                  Fin
                </span>
              )}
              {retired && (
                <span title={driver.status} className="text-[9px] font-mono text-negative uppercase">
                  Out
                </span>
              )}
          </li>
          );
        })}
      </ol>

      <p className="mt-3 text-[10px] font-mono text-slate-500 leading-relaxed">
        Order derived from stored positions; compounds, tyre age and pit laps from per-lap tables.
      </p>
    </div>
  );
};
