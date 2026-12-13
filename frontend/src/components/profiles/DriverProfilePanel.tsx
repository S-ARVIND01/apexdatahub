import React from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { DriverProfile } from '../../types/f1';
import { StatTile } from './StatTile';
import { DriverBadge } from '../f1/DriverBadge';
import { TeamBadge } from '../f1/TeamBadge';
import { PositionDeltaBadge } from '../f1/PositionDeltaBadge';
import { Award, Gauge } from 'lucide-react';

interface Props {
  profile: DriverProfile;
}

/**
 * Phase 7 - driver profile.
 *
 * Season statistics plus a race-by-race log.
 */
export const DriverProfilePanel: React.FC<Props> = ({ profile }) => {
  const season = profile.seasons[profile.seasons.length - 1];
  const qualifyingDeltas = profile.races.flatMap((race) =>
    race.qualifying_position != null && race.finish_position != null
      ? [race.qualifying_position - race.finish_position] : []);
  const qualifyingDelta = qualifyingDeltas.length
    ? qualifyingDeltas.reduce((total, delta) => total + delta, 0) / qualifyingDeltas.length : null;
  const chartData = profile.races.map((race) => ({
    round: race.round_number,
    points: race.points,
    name: race.race_name,
  }));

  return (
    <div className="space-y-5">
      {/* Identity */}
      <div
        className="apex-panel profile-identity p-5 flex flex-wrap items-center justify-between gap-4"
        style={{ borderLeftWidth: 3, borderLeftColor: profile.constructor?.color_hex ?? '#E8002D' }}
      >
        <div className="space-y-2">
          <DriverBadge driver={profile.driver} />
          <div className="flex items-center gap-3 text-xs font-mono text-slate-400">
            <span className="text-slate-200 font-bold">#{profile.driver.driver_number ?? '—'}</span>
            <span>{profile.driver.nationality}</span>
          </div>
        </div>
        {profile.constructor && <TeamBadge constructor={profile.constructor} size="sm" />}
      </div>

      {/* Season tiles */}
      {season && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <StatTile
            label={`${season.season_year} position`}
            value={season.championship_position != null ? `P${season.championship_position}` : '—'}
            sub="championship"
          />
          <StatTile
            label="Championship points"
            value={
              season.standings_points != null
                ? season.standings_points.toFixed(1)
                : season.points.toFixed(1)
            }
            sub="official total"
          />
          <StatTile label="Wins" value={season.wins} sub={`${season.podiums} podiums`} />
          <StatTile label="Poles" value={season.poles} />
          <StatTile label="Fastest laps" value={season.fastest_laps} />
          <StatTile
            label="DNFs"
            value={season.dnfs}
            sub={`${season.finish_rate.toFixed(0)}% finish rate`}
          />
          <StatTile
            label="Avg grid"
            value={season.avg_grid != null ? season.avg_grid.toFixed(1) : '—'}
            sub="mean start"
          />
          <StatTile
            label="Avg finish"
            value={season.avg_finish != null ? season.avg_finish.toFixed(1) : '—'}
            sub="classified only"
          />
          <StatTile
            label="Positions gained"
            value={`${season.positions_gained > 0 ? '+' : ''}${season.positions_gained}`}
            sub="grid vs finish"
          />
          <StatTile
            label="Best finish"
            value={season.best_finish != null ? `P${season.best_finish}` : '—'}
          />
          <StatTile label="Race points" value={season.points.toFixed(1)} sub="excl. sprints" />
          <StatTile
            label="Qualifying vs race"
            value={
              qualifyingDelta != null
                ? `${qualifyingDelta > 0 ? '+' : ''}${qualifyingDelta.toFixed(2)}`
                : '—'
            }
            sub="avg change on paired results"
          />
        </div>
      )}

      {season && (
        <p className="text-[11px] font-mono text-slate-500 -mt-1">
          Championship points come from the official standings; the race-point total is the sum of
          this season's race results and excludes sprint sessions.
        </p>
      )}

      {/* Points per round */}
      {chartData.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-bold text-ink uppercase tracking-wider mb-3 flex items-center gap-2">
            <Award className="w-4 h-4 text-warning" />
            Points per round
          </h3>
          <div className="h-[180px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 6, right: 12, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--divider)" opacity={0.5} />
                <XAxis
                  dataKey="round"
                  stroke="var(--border-strong)"
                  tick={{ fill: 'var(--muted)', fontSize: 10, fontFamily: 'monospace' }}
                  tickLine={false}
                />
                <YAxis
                  stroke="var(--border-strong)"
                  tick={{ fill: 'var(--muted)', fontSize: 10, fontFamily: 'monospace' }}
                  tickLine={false}
                  width={40}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--panel)',
                    borderColor: 'var(--border)',
                    borderRadius: '0.5rem',
                    color: 'var(--text)',
                    fontFamily: 'monospace',
                    fontSize: '11px',
                  }}
                  labelFormatter={(label: any, payload: any) =>
                    `Round ${label}: ${payload?.[0]?.payload?.name ?? ''}`
                  }
                  formatter={(value: any) => [`${value} pts`, 'Points']}
                />
                <Bar dataKey="points" fill={profile.constructor?.color_hex ?? '#E8002D'} radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Race-by-race */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800/80">
          <h3 className="text-sm font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <Gauge className="w-4 h-4 text-negative" />
            Race by race
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse font-mono">
            <thead>
              <tr className="bg-slate-950/60 text-slate-400 text-[10px] uppercase tracking-wider border-b border-slate-800">
                <th className="py-2.5 px-4 w-12 text-center">R</th>
                <th className="py-2.5 px-4">Grand Prix</th>
                <th className="py-2.5 px-3 text-center">Grid</th>
                <th className="py-2.5 px-3 text-center">Qualifying</th>
                <th className="py-2.5 px-3 text-center">Finish</th>
                <th className="py-2.5 px-3 text-center">+/−</th>
                <th className="py-2.5 px-3 text-right">Pts</th>
                <th className="py-2.5 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50 text-xs">
              {profile.races.map((race) => (
                <tr key={race.race_id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-2.5 px-4 text-center text-slate-500">{race.round_number}</td>
                  <td className="py-2.5 px-4">
                    <span className="text-slate-200">{race.race_name}</span>
                    {race.fastest_lap_rank === 1 && (
                      <span className="ml-2 text-[10px] text-fastest border border-purple-500/40 rounded px-1">
                        FL
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-center text-slate-300">{race.grid_position}</td>
                  <td className="py-2.5 px-3 text-center text-slate-300">{race.qualifying_position ?? '—'}</td>
                  <td className="py-2.5 px-3 text-center text-slate-100 font-bold">
                    {race.is_dnf ? '—' : race.position_text}
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <PositionDeltaBadge delta={race.positions_gained} />
                  </td>
                  <td className="py-2.5 px-3 text-right text-slate-200">{race.points}</td>
                  <td className="py-2.5 px-4 text-slate-400 truncate max-w-[200px]">{race.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
