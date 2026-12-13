import React from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { ConstructorProfile } from '../../types/f1';
import { StatTile } from './StatTile';
import { DriverBadge } from '../f1/DriverBadge';
import { Shield, Users, Wrench } from 'lucide-react';

interface Props {
  profile: ConstructorProfile;
}

/** Phase 7 - constructor profile: season totals, driver contribution, race log. */
export const ConstructorProfilePanel: React.FC<Props> = ({ profile }) => {
  const season = profile.seasons[profile.seasons.length - 1];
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
        style={{ borderLeftWidth: 3, borderLeftColor: profile.constructor.color_hex }}
      >
        <div>
          <h2 className="text-xl font-black text-ink uppercase tracking-wide">
            {profile.constructor.full_name || profile.constructor.name}
          </h2>
          <p className="text-xs font-mono text-slate-400 mt-1">{profile.constructor.nationality}</p>
        </div>
        <span
          className="font-mono text-xs px-3 py-1 rounded-full border"
          style={{
            color: profile.constructor.color_hex,
            borderColor: `${profile.constructor.color_hex}55`,
            backgroundColor: `${profile.constructor.color_hex}15`,
          }}
        >
          {profile.constructor.constructor_id}
        </span>
      </div>

      {/* Season tiles */}
      {season && (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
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
          <StatTile label="Race points" value={season.points.toFixed(1)} sub="excl. sprints" />
          <StatTile label="Wins" value={season.wins} />
          <StatTile label="Podiums" value={season.podiums} />
          <StatTile label="Poles" value={season.poles} />
          <StatTile label="Fastest laps" value={season.fastest_laps} />
          <StatTile label="DNFs" value={season.dnfs} sub="both cars" />
        </div>
      )}

      {/* Driver contribution */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <h3 className="text-sm font-bold text-ink uppercase tracking-wider mb-4 flex items-center gap-2">
          <Users className="w-4 h-4 text-negative" />
          Driver contribution
        </h3>
        <div className="space-y-3">
          {profile.drivers.map((entry) => (
            <div key={entry.driver.driver_id} className="space-y-1.5">
              <div className="flex items-center justify-between gap-3 text-xs font-mono">
                <DriverBadge driver={entry.driver} size="sm" />
                <span className="text-slate-300 whitespace-nowrap">
                  {entry.points} pts · {entry.wins}W · {entry.podiums}P ·{' '}
                  <span className="text-slate-400">{entry.share_pct}%</span>
                </span>
              </div>
              <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800/80">
                <div
                  className="h-full rounded-full"
                  style={{
                    width: `${Math.max(1, entry.share_pct)}%`,
                    backgroundColor: profile.constructor.color_hex,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
        <p className="text-[11px] font-mono text-slate-500 mt-4">
          Share is the driver's percentage of the team's total race points for the season (sprint
          sessions are excluded, so this total is lower than the official championship points).
        </p>
      </div>

      {/* Points per round */}
      {chartData.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <h3 className="text-sm font-bold text-ink uppercase tracking-wider mb-3 flex items-center gap-2">
            <Shield className="w-4 h-4 text-positive" />
            Team points per round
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
                  formatter={(value: any) => [`${value} pts`, 'Team points']}
                />
                <Bar
                  dataKey="points"
                  fill={profile.constructor.color_hex}
                  radius={[2, 2, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Race by race */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800/80">
          <h3 className="text-sm font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <Wrench className="w-4 h-4 text-slate-400" />
            Race by race
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm border-collapse font-mono">
            <thead>
              <tr className="bg-slate-950/60 text-slate-400 text-[10px] uppercase tracking-wider border-b border-slate-800">
                <th className="py-2.5 px-4 w-12 text-center">R</th>
                <th className="py-2.5 px-4">Grand Prix</th>
                <th className="py-2.5 px-3 text-center">Best</th>
                <th className="py-2.5 px-3 text-center">DNFs</th>
                <th className="py-2.5 px-3 text-center">FL</th>
                <th className="py-2.5 px-3 text-right">Pts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50 text-xs">
              {profile.races.map((race) => (
                <tr key={race.race_id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-2.5 px-4 text-center text-slate-500">{race.round_number}</td>
                  <td className="py-2.5 px-4 text-slate-200">{race.race_name}</td>
                  <td className="py-2.5 px-3 text-center text-slate-100 font-bold">
                    {race.best_finish != null ? `P${race.best_finish}` : '—'}
                  </td>
                  <td className="py-2.5 px-3 text-center text-slate-300">{race.dnfs}</td>
                  <td className="py-2.5 px-3 text-center text-fastest">{race.fastest_lap ? '●' : ''}</td>
                  <td className="py-2.5 px-3 text-right text-slate-200">{race.points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
