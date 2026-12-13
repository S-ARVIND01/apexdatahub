import type { PitStop } from '../../types/f1';
import { TyreBadge } from '../f1/TyreBadge';
import { ArrowRight, Wrench } from 'lucide-react';

interface Props {
  pitStops: PitStop[];
}

export const PitStopSummary = ({ pitStops }: Props) => {
  if (!pitStops || pitStops.length === 0) return null;

  const sortedPits = [...pitStops].sort((a, b) => a.lap - b.lap);
  const fastestStop = [...pitStops]
    .filter((p) => p.stop_duration_sec !== undefined && p.stop_duration_sec !== null)
    .sort((a, b) => (a.stop_duration_sec || 99) - (b.stop_duration_sec || 99))[0];

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <Wrench className="w-4 h-4 text-negative" />
            Pit Stop Log & Tyre Transitions
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            {pitStops.length} Pit Stops Executed During Grand Prix
          </p>
        </div>

        {fastestStop && (
          <div className="bg-emerald-500/10 border border-emerald-500/30 px-3 py-1 rounded-lg text-xs font-mono">
            <span className="text-slate-400">FASTEST STOP: </span>
            <span className="font-bold text-positive">
              {fastestStop.driver_name} ({fastestStop.stop_duration_sec}s)
            </span>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {sortedPits.map((pit) => (
          <div
            key={pit.pit_stop_id}
            className="bg-slate-950/60 border border-slate-800/80 rounded-lg p-3 flex items-center justify-between text-xs"
          >
            <div className="flex items-center gap-2">
              <span 
                className="w-1.5 h-6 rounded-full" 
                style={{ backgroundColor: pit.team_color }} 
              />
              <div>
                <div className="font-bold text-slate-200">
                  {pit.driver_name}
                </div>
                <div className="text-[10px] font-mono text-slate-500">
                  Stop #{pit.stop_number} • Lap {pit.lap}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2 font-mono">
              {pit.stint_compound_before && pit.stint_compound_after && (
                <div className="flex items-center gap-1 text-[10px]">
                  <TyreBadge compound={pit.stint_compound_before} size="sm" />
                  <ArrowRight className="w-3 h-3 text-slate-500" />
                  <TyreBadge compound={pit.stint_compound_after} size="sm" />
                </div>
              )}
              {pit.stop_duration_sec && (
                <span className="font-bold text-slate-300 bg-slate-800 px-1.5 py-0.5 rounded">
                  {pit.stop_duration_sec}s
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
