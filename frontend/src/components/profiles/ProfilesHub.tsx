import { PageHeader } from '../layout/PageHeader';
import React from 'react';
import { useProfiles } from '../../hooks/useProfiles';
import { DriverProfilePanel } from './DriverProfilePanel';
import { ConstructorProfilePanel } from './ConstructorProfilePanel';
import { getTeamColor } from '../../lib/f1-theme';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';

interface DriversPageProps {
  year: number;
  focusDriverId: string | null;
  onSelectDriver: (driverId: string | null) => void;
}

interface TeamsPageProps {
  year: number;
  focusTeamId: string | null;
  onSelectTeam: (teamId: string | null) => void;
}

/**
 * Phase 7 - Drivers index + driver profile.
 *
 * Clicking a driver anywhere in the app (including the race classification)
 * opens their profile here, satisfying "move from a race into a driver profile".
 */
export const DriversPage: React.FC<DriversPageProps> = ({ year, focusDriverId, onSelectDriver }) => {
  const state = useProfiles(year, focusDriverId, null);

  return (
    <div className="space-y-6">
      <PageHeader title="Drivers" context={`${year} season`}
        description="Season statistics and race-by-race results for each driver." actions={focusDriverId && (
          <button
            onClick={() => onSelectDriver(null)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono font-bold bg-slate-950 border border-slate-800 text-slate-300 hover:text-ink transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            All drivers
          </button>
        )} />

      {state.error && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          {state.error}
        </div>
      )}

      {state.loading && (
        <div className="flex items-center justify-center py-20 text-slate-400 gap-3 font-mono text-xs">
          <Loader2 className="w-8 h-8 animate-spin text-negative" />
          Loading driver data...
        </div>
      )}

      {!state.loading && focusDriverId && state.driverProfile && (
        <DriverProfilePanel profile={state.driverProfile} />
      )}

      {!state.loading && focusDriverId && !state.driverProfile && (
        <div className="bg-amber-500/10 border border-amber-500/30 rounded-xl p-4 text-amber-ink text-sm font-mono">
          No profile data for this driver.
        </div>
      )}

      {!state.loading && !focusDriverId && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {state.drivers.map((entry) => {
            const color = getTeamColor(entry.constructor?.constructor_id);
            return (
              <button
                key={entry.driver.driver_id}
                onClick={() => onSelectDriver(entry.driver.driver_id)}
                className="text-left bg-slate-900 border border-slate-800 rounded-xl p-4 hover:border-slate-600 hover:-translate-y-0.5 transition-all"
                style={{ borderLeftWidth: 3, borderLeftColor: color }}
              >
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-black text-ink text-base">
                    {entry.driver.full_name}
                  </span>
                  <span className="font-mono text-xs text-slate-500">
                    #{entry.driver.driver_number ?? '—'}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-xs font-mono text-slate-400 mb-3">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
                  {entry.constructor?.name ?? '—'}
                  <span className="text-slate-600">·</span>
                  {entry.driver.nationality}
                </div>
                <div className="grid grid-cols-4 gap-2 font-mono text-xs border-t border-slate-800/70 pt-3">
                  <div>
                    <span className="text-slate-500 block text-[10px]">POS</span>
                    <span className="text-slate-100 font-bold">
                      {entry.championship_position != null ? `P${entry.championship_position}` : '—'}
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">PTS</span>
                    <span className="text-slate-100 font-bold">{entry.points}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">WINS</span>
                    <span className="text-slate-100 font-bold">{entry.wins}</span>
                  </div>
                  <div>
                    <span className="text-slate-500 block text-[10px]">POD</span>
                    <span className="text-slate-100 font-bold">{entry.podiums}</span>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
};

/** Phase 7 - Teams index + constructor profile. */
export const TeamsPage: React.FC<TeamsPageProps> = ({ year, focusTeamId, onSelectTeam }) => {
  const state = useProfiles(year, null, focusTeamId);

  return (
    <div className="space-y-6">
      <PageHeader title="Teams" context={`${year} season`}
        description="Constructor lineups, season points and race results." actions={focusTeamId && (
          <button
            onClick={() => onSelectTeam(null)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono font-bold bg-slate-950 border border-slate-800 text-slate-300 hover:text-ink transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            All teams
          </button>
        )} />

      {state.error && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          {state.error}
        </div>
      )}

      {state.loading && (
        <div className="flex items-center justify-center py-20 text-slate-400 gap-3 font-mono text-xs">
          <Loader2 className="w-8 h-8 animate-spin text-negative" />
          Loading team data...
        </div>
      )}

      {!state.loading && focusTeamId && state.constructorProfile && (
        <ConstructorProfilePanel profile={state.constructorProfile} />
      )}

      {!state.loading && focusTeamId && !state.constructorProfile && (
        <div className="bg-amber-500/10 border border-amber-500/30 rounded-xl p-4 text-amber-ink text-sm font-mono">
          No profile data for this team.
        </div>
      )}

      {!state.loading && !focusTeamId && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {state.constructors.map((entry) => (
            <button
              key={entry.constructor.constructor_id}
              onClick={() => onSelectTeam(entry.constructor.constructor_id)}
              className="text-left bg-slate-900 border border-slate-800 rounded-xl p-5 hover:border-slate-600 hover:-translate-y-0.5 transition-all"
              style={{ borderLeftWidth: 3, borderLeftColor: entry.constructor.color_hex }}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="font-black text-ink text-base">
                  {entry.constructor.full_name || entry.constructor.name}
                </span>
                <span className="font-mono text-xs text-slate-500">
                  {entry.championship_position != null ? `P${entry.championship_position}` : '—'}
                </span>
              </div>
              <p className="text-xs font-mono text-slate-400 mb-3">{entry.constructor.nationality}</p>
              <div className="grid grid-cols-3 gap-2 font-mono text-xs border-t border-slate-800/70 pt-3">
                <div>
                  <span className="text-slate-500 block text-[10px]">PTS</span>
                  <span className="text-slate-100 font-bold">{entry.points}</span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px]">WINS</span>
                  <span className="text-slate-100 font-bold">{entry.wins}</span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px]">POD</span>
                  <span className="text-slate-100 font-bold">{entry.podiums}</span>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
