import type { RaceStint } from '../../types/f1';
import { TyreBadge } from '../f1/TyreBadge';
import { useState } from 'react';
import type { RaceResult } from '../../types/f1';
import { DriverBadge } from '../f1/DriverBadge';
import { TeamBadge } from '../f1/TeamBadge';
import { PositionDeltaBadge } from '../f1/PositionDeltaBadge';
import { Zap, ArrowUpDown } from 'lucide-react';

interface Props {
  results: RaceResult[];
  stints?: RaceStint[];
  onOpenDriver?: (driverId: string) => void;
  onOpenTeam?: (teamId: string) => void;
}

export const ClassificationTable = ({ results, stints = [], onOpenDriver, onOpenTeam }: Props) => {
  const [sortBy, setSortBy] = useState<'pos' | 'grid' | 'pts' | 'laps'>('pos');
  const [sortAsc, setSortAsc] = useState(true);

  const sortedResults = [...results].sort((a, b) => {
    let diff = 0;
    if (sortBy === 'pos') {
      const posA = a.finish_position ?? 999;
      const posB = b.finish_position ?? 999;
      diff = posA - posB;
    } else if (sortBy === 'grid') {
      diff = a.grid_position - b.grid_position;
    } else if (sortBy === 'pts') {
      diff = b.points - a.points;
    } else if (sortBy === 'laps') {
      diff = b.laps_completed - a.laps_completed;
    }
    return sortAsc ? diff : -diff;
  });

  const toggleSort = (field: 'pos' | 'grid' | 'pts' | 'laps') => {
    if (sortBy === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortBy(field);
      setSortAsc(true);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
      <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider">
            Official Race Classification
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            {results.length} Race entries
          </p>
        </div>
      </div>

      <div className="timing-scroll" tabIndex={0} role="region" aria-label="Official race classification">
        <table className="w-full text-left text-sm border-collapse">
          <thead>
            <tr className="text-slate-400 font-mono text-xs uppercase tracking-wider border-b border-slate-800">
              {([
                ['Position', 'pos'], ['Grid', 'grid'], ['Delta', null], ['Driver', null], ['Team', null],
                ['Laps', 'laps'], ['Time / gap', null], ['Status', null], ['Fastest lap', null],
                ['Tyres', null], ['Pits', null], ['Points', 'pts'],
              ] as const).map(([label, field]) => (
                <th key={label} scope="col" className="px-3 py-2 whitespace-nowrap"
                  aria-sort={sortBy === field ? (sortAsc === (field !== 'pts') ? 'ascending' : 'descending') : undefined}>
                  {field ? <button type="button" className="flex items-center gap-1 py-1 hover:text-ink" onClick={() => toggleSort(field)}>
                    {label}<ArrowUpDown className="w-3 h-3" aria-hidden="true" />
                  </button> : label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-sans">
            {sortedResults.map((r) => {
              const isFastestLap = r.fastest_lap_rank === 1;
              const isPodium = r.finish_position && r.finish_position <= 3;
              const isPointScorer = r.points > 0;

              return (
                <tr
                  key={r.result_id}
                  className={`hover:bg-slate-800/40 transition-colors ${
                    isPodium ? 'bg-slate-800/20' : ''
                  }`}
                >
                  <td className="py-2 px-3 font-mono font-bold">
                    {r.finish_position ? (
                      <span className={`inline-flex items-center justify-center w-6 h-6 rounded-md ${
                        r.finish_position === 1 ? 'bg-yellow-500/20 text-warning font-black' :
                        r.finish_position === 2 ? 'bg-slate-400/20 text-slate-200' :
                        r.finish_position === 3 ? 'bg-amber-600/20 text-amber-ink' :
                        isPointScorer ? 'text-slate-200' : 'text-slate-500'
                      }`}>
                        {r.finish_position}
                      </span>
                    ) : (
                      <span className="text-negative text-xs px-2 py-0.5 rounded bg-rose-500/10 font-mono">
                        {r.position_text}
                      </span>
                    )}
                  </td>

                  <td className="py-2 px-3 font-mono text-slate-400 text-xs">
                    {r.grid_position > 0 ? `P${r.grid_position}` : '\u2014'}
                  </td>

                  <td className="py-2 px-3">
                    <PositionDeltaBadge delta={r.position_delta} />
                  </td>

                  <td className="py-2 px-3">
                    {onOpenDriver ? (
                      <button
                        type="button"
                        onClick={() => onOpenDriver(r.driver.driver_id)}
                        className="text-left hover:opacity-75 transition"
                        title={`Open ${r.driver.full_name} profile`}
                      >
                        <DriverBadge driver={r.driver} />
                      </button>
                    ) : (
                      <DriverBadge driver={r.driver} />
                    )}
                  </td>

                  <td className="py-2 px-3">
                    {onOpenTeam ? (
                      <button
                        type="button"
                        onClick={() => onOpenTeam(r.constructor.constructor_id)}
                        className="hover:opacity-75 transition"
                        title={`Open ${r.constructor.name} profile`}
                      >
                        <TeamBadge constructor={r.constructor} size="sm" />
                      </button>
                    ) : (
                      <TeamBadge constructor={r.constructor} size="sm" />
                    )}
                  </td>

                  <td className="py-2 px-3 font-mono text-slate-300 text-xs">
                    {r.laps_completed}
                  </td>

                  <td className="py-2 px-3 font-mono text-xs">
                    {(r.finish_position === 1 ? r.time_string : r.gap_to_leader || r.time_string) || '\u2014'}
                  </td>
                  <td className="py-2 px-3 text-xs">
                    <span className={r.status !== 'Finished' && !/^\+?\d+ Laps?$/i.test(r.status) ? 'text-negative' : 'text-slate-400'}>{r.status || '\u2014'}</span>
                  </td>

                  <td className="py-2 px-3 font-mono text-xs">
                    {r.fastest_lap_time ? (
                      <div className="flex items-center gap-1.5">
                        {isFastestLap && (
                          <span className="px-1 py-0.5 rounded bg-purple-500/20 text-fastest border border-purple-500/30 text-[10px] font-bold flex items-center gap-0.5" title="Fastest Lap of the Race">
                            <Zap className="w-3 h-3 text-fastest fill-purple-400" />
                            FL
                          </span>
                        )}
                        <span className={isFastestLap ? 'text-fastest font-bold' : 'text-slate-400'}>
                          {r.fastest_lap_time}
                        </span>
                      </div>
                    ) : (
                      <span className="text-slate-600">-</span>
                    )}
                  </td>

                  <td className="py-2 px-3">
                    {stints.some((stint) => stint.driver_id === r.driver.driver_id)
                      ? <div className="flex items-center gap-1">{stints.filter((stint) => stint.driver_id === r.driver.driver_id)
                        .sort((first, second) => first.start_lap - second.start_lap).map((stint) =>
                          <TyreBadge key={stint.stint_id} compound={stint.compound} size="sm" />)}</div>
                      : <span className="text-slate-400">{'\u2014'}</span>}
                  </td>

                  <td className="py-2 px-3 font-mono text-xs text-slate-400">
                    {r.pit_stops_count}
                  </td>

                  <td className="py-2 px-3 text-right font-mono font-bold">
                    {r.points > 0 ? (
                      <span className="text-positive">+{r.points}</span>
                    ) : (
                      <span className="text-slate-600">0</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
