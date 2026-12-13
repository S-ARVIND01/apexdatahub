import { PageHeader } from '../layout/PageHeader';
import { useState } from 'react';
import type { DriverStanding, ConstructorStanding, PointsProgression } from '../../types/f1';
import { DriverBadge } from '../f1/DriverBadge';
import { TeamBadge } from '../f1/TeamBadge';
import { getTeamColor } from '../../lib/f1-theme';
import { PointsProgressionChart } from './PointsProgressionChart';

interface Props {
  driverStandings: DriverStanding[];
  constructorStandings: ConstructorStanding[];
  seasonYear: number;
  pointsProgression?: PointsProgression | null;
}

export const ChampionshipView = ({
  driverStandings,
  constructorStandings,
  seasonYear,
  pointsProgression,
}: Props) => {
  const [activeSubTab, setActiveSubTab] = useState<'drivers' | 'constructors'>('drivers');

  const maxDriverPts = driverStandings.length > 0 ? driverStandings[0].points : 1;
  const maxConstructorPts = constructorStandings.length > 0 ? constructorStandings[0].points : 1;

  return (
    <div className="space-y-6">
      <PageHeader title="Championship standings" context={`${seasonYear} season`}
        description="Driver and constructor standings and points progression across the championship." />
      {pointsProgression && <PointsProgressionChart data={pointsProgression} />}
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center bg-slate-950 p-1 rounded-lg border border-slate-800 font-mono text-xs">
          <button
            type="button" aria-pressed={activeSubTab === 'drivers'}
            onClick={() => setActiveSubTab('drivers')}
            className={`px-4 py-1.5 rounded-md font-bold transition-all ${
              activeSubTab === 'drivers'
                ? 'bg-red-700 text-on-accent shadow'
                : 'text-slate-400 hover:text-ink'
            }`}
          >
            DRIVERS ({driverStandings.length})
          </button>
          <button
            type="button" aria-pressed={activeSubTab === 'constructors'}
            onClick={() => setActiveSubTab('constructors')}
            className={`px-4 py-1.5 rounded-md font-bold transition-all ${
              activeSubTab === 'constructors'
                ? 'bg-red-700 text-on-accent shadow'
                : 'text-slate-400 hover:text-ink'
            }`}
          >
            CONSTRUCTORS ({constructorStandings.length})
          </button>
        </div>
      </div>

      {activeSubTab === 'drivers' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
          <div className="timing-scroll" tabIndex={0} role="region" aria-label="Standings table">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="bg-slate-950/60 text-slate-400 font-mono text-xs uppercase tracking-wider border-b border-slate-800">
                  <th className="py-3 px-4 w-12 text-center">POS</th>
                  <th className="py-3 px-4">DRIVER</th>
                  <th className="py-3 px-4">TEAM</th>
                  <th className="py-3 px-4 text-center">WINS</th>
                  <th className="py-3 px-4 text-center">PODIUMS</th>
                  <th className="py-3 px-4 w-1/3">POINTS BAR</th>
                  <th className="py-3 px-4 text-right">PTS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {driverStandings.map((ds) => {
                  const teamColor = getTeamColor(ds.constructor.constructor_id);
                  const barWidth = Math.max(2, (ds.points / maxDriverPts) * 100);

                  return (
                    <tr key={ds.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 text-center font-mono font-bold">
                        <span className={`inline-flex items-center justify-center w-6 h-6 rounded-md ${
                          ds.position === 1 ? 'bg-yellow-500/20 text-warning font-black' :
                          ds.position === 2 ? 'bg-slate-400/20 text-slate-200' :
                          ds.position === 3 ? 'bg-amber-600/20 text-amber-ink' :
                          'text-slate-300'
                        }`}>
                          {ds.position}
                        </span>
                      </td>

                      <td className="py-3 px-4">
                        <DriverBadge driver={ds.driver} />
                      </td>

                      <td className="py-3 px-4">
                        <TeamBadge constructor={ds.constructor} size="sm" />
                      </td>

                      <td className="py-3 px-4 text-center font-mono font-bold text-slate-200">
                        {ds.wins > 0 ? (
                          <span className="text-warning">{ds.wins}</span>
                        ) : (
                          <span className="text-slate-600">0</span>
                        )}
                      </td>

                      <td className="py-3 px-4 text-center font-mono text-slate-300">
                        {ds.podiums}
                      </td>

                      <td className="py-3 px-4">
                        <div className="w-full bg-slate-950 rounded-full h-2.5 overflow-hidden border border-slate-800/80">
                          <div
                            className="h-full rounded-full transition-all duration-500"
                            style={{
                              width: `${barWidth}%`,
                              backgroundColor: teamColor
                            }}
                          />
                        </div>
                      </td>

                      <td className="py-3 px-4 text-right font-mono font-black text-slate-100 text-base">
                        {ds.points}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeSubTab === 'constructors' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
          <div className="timing-scroll" tabIndex={0} role="region" aria-label="Standings table">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="bg-slate-950/60 text-slate-400 font-mono text-xs uppercase tracking-wider border-b border-slate-800">
                  <th className="py-3 px-4 w-12 text-center">POS</th>
                  <th className="py-3 px-4">CONSTRUCTOR</th>
                  <th className="py-3 px-4">NATIONALITY</th>
                  <th className="py-3 px-4 text-center">WINS</th>
                  <th className="py-3 px-4 text-center">PODIUMS</th>
                  <th className="py-3 px-4 w-1/3">POINTS BAR</th>
                  <th className="py-3 px-4 text-right">PTS</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {constructorStandings.map((cs) => {
                  const teamColor = getTeamColor(cs.constructor.constructor_id);
                  const barWidth = Math.max(2, (cs.points / maxConstructorPts) * 100);

                  return (
                    <tr key={cs.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4 text-center font-mono font-bold">
                        <span className={`inline-flex items-center justify-center w-6 h-6 rounded-md ${
                          cs.position === 1 ? 'bg-yellow-500/20 text-warning font-black' :
                          cs.position === 2 ? 'bg-slate-400/20 text-slate-200' :
                          cs.position === 3 ? 'bg-amber-600/20 text-amber-ink' :
                          'text-slate-300'
                        }`}>
                          {cs.position}
                        </span>
                      </td>

                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <span 
                            className="w-2 h-4 rounded-full" 
                            style={{ backgroundColor: teamColor }} 
                          />
                          <span className="font-bold text-ink text-base">
                            {cs.constructor.full_name || cs.constructor.name}
                          </span>
                        </div>
                      </td>

                      <td className="py-3 px-4 text-xs font-mono text-slate-400">
                        {cs.constructor.nationality}
                      </td>

                      <td className="py-3 px-4 text-center font-mono font-bold">
                        {cs.wins > 0 ? (
                          <span className="text-warning">{cs.wins}</span>
                        ) : (
                          <span className="text-slate-600">0</span>
                        )}
                      </td>

                      <td className="py-3 px-4 text-center font-mono text-slate-300">
                        {cs.podiums}
                      </td>

                      <td className="py-3 px-4">
                        <div className="w-full bg-slate-950 rounded-full h-3 overflow-hidden border border-slate-800/80">
                          <div
                            className="h-full rounded-full transition-all duration-500"
                            style={{
                              width: `${barWidth}%`,
                              backgroundColor: teamColor
                            }}
                          />
                        </div>
                      </td>

                      <td className="py-3 px-4 text-right font-mono font-black text-slate-100 text-base">
                        {cs.points}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
