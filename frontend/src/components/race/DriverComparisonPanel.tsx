import React, { useState, useEffect } from "react";
import type { DriverComparison, RaceResult } from "../../types/f1";
import { f1Api } from "../../lib/api";
import { DriverBadge } from "../f1/DriverBadge";
import { TeamBadge } from "../f1/TeamBadge";
import { TyreBadge } from "../f1/TyreBadge";
import { GitCompare, Loader2, Zap } from "lucide-react";

interface Props {
  raceId: string;
  results: RaceResult[];
}

export const DriverComparisonPanel: React.FC<Props> = ({ raceId, results }) => {
  const [driverAId, setDriverAId] = useState<string>(results[0]?.driver.driver_id ?? "");
  const [driverBId, setDriverBId] = useState<string>(results[1]?.driver.driver_id ?? "");
  const [comparison, setComparison] = useState<DriverComparison | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!driverAId || !driverBId || driverAId === driverBId) return;

    let isCurrent = true;

    f1Api
      .getDriverComparison(raceId, driverAId, driverBId)
      .then((data) => {
        if (isCurrent) setComparison(data);
      })
      .catch((err) => {
        console.error("Failed to load driver comparison:", err);
      })
      .finally(() => {
        if (isCurrent) setLoading(false);
      });

    return () => {
      isCurrent = false;
    };
  }, [raceId, driverAId, driverBId]);

  if (results.length < 2) return null;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-4">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-negative" />
            Head-to-Head Driver Comparison
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            Compare race pace, pit stops, and strategy metrics between any two drivers
          </p>
        </div>

        {/* Driver Selectors */}
        <div className="comparison-selectors flex flex-wrap items-center gap-2 font-mono text-xs min-w-0">
          <select
            aria-label="Reference driver"
            value={driverAId}
            onChange={(e) => {
              setLoading(true);
              setDriverAId(e.target.value);
            }}
            className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none"
          >
            {results.map((r) => (
              <option key={r.driver.driver_id} value={r.driver.driver_id}>
                {r.finish_position ? `P${r.finish_position}` : "DNF"} • {r.driver.code} - {r.driver.last_name}
              </option>
            ))}
          </select>

          <span className="text-slate-500 font-bold">VS</span>

          <select
            aria-label="Comparison driver"
            value={driverBId}
            onChange={(e) => {
              setLoading(true);
              setDriverBId(e.target.value);
            }}
            className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none"
          >
            {results.map((r) => (
              <option key={r.driver.driver_id} value={r.driver.driver_id}>
                {r.finish_position ? `P${r.finish_position}` : "DNF"} • {r.driver.code} - {r.driver.last_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading && (
        <div className="flex items-center justify-center py-12 text-slate-400 gap-2 font-mono text-xs">
          <Loader2 className="w-5 h-5 animate-spin text-negative" />
          Analyzing Telemetry Delta...
        </div>
      )}

      {!loading && comparison && (
        <div className="space-y-6">
          {/* Driver Header Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Driver A Card */}
            <div
              className="bg-slate-950/80 border rounded-xl p-4 flex items-center justify-between"
              style={{ borderColor: `${comparison.driver_a.constructor.color_hex}40` }}
            >
              <div className="space-y-1">
                <DriverBadge driver={comparison.driver_a.driver} />
                <TeamBadge constructor={comparison.driver_a.constructor} size="sm" />
              </div>
              <div className="text-right">
                <div className="text-2xl font-black font-mono text-ink">
                  {comparison.driver_a.finish_position ? `P${comparison.driver_a.finish_position}` : "DNF"}
                </div>
                <div className="text-xs font-mono text-slate-400">
                  Grid: P{comparison.driver_a.grid_position}
                </div>
              </div>
            </div>

            {/* Driver B Card */}
            <div
              className="bg-slate-950/80 border rounded-xl p-4 flex items-center justify-between"
              style={{ borderColor: `${comparison.driver_b.constructor.color_hex}40` }}
            >
              <div className="space-y-1">
                <DriverBadge driver={comparison.driver_b.driver} />
                <TeamBadge constructor={comparison.driver_b.constructor} size="sm" />
              </div>
              <div className="text-right">
                <div className="text-2xl font-black font-mono text-ink">
                  {comparison.driver_b.finish_position ? `P${comparison.driver_b.finish_position}` : "DNF"}
                </div>
                <div className="text-xs font-mono text-slate-400">
                  Grid: P{comparison.driver_b.grid_position}
                </div>
              </div>
            </div>
          </div>

          {/* Metric Comparison Table */}
          <div className="bg-slate-950/50 border border-slate-800/80 rounded-xl overflow-hidden font-mono text-xs">
            <div className="grid grid-cols-3 py-2.5 px-4 bg-slate-900 font-bold text-slate-400 border-b border-slate-800/80 uppercase">
              <div>{comparison.driver_a.driver.code}</div>
              <div className="text-center">METRIC</div>
              <div className="text-right">{comparison.driver_b.driver.code}</div>
            </div>

            <div className="divide-y divide-slate-800/40">
              <div className="grid grid-cols-3 py-2.5 px-4 items-center">
                <div className="font-bold text-slate-200">
                  {comparison.driver_a.points} pts
                </div>
                <div className="text-center text-slate-400">Points Scored</div>
                <div className="text-right font-bold text-slate-200">
                  {comparison.driver_b.points} pts
                </div>
              </div>

              <div className="grid grid-cols-3 py-2.5 px-4 items-center">
                <div className="text-slate-300">
                  {comparison.driver_a.laps_completed} Laps
                </div>
                <div className="text-center text-slate-400">Laps Completed</div>
                <div className="text-right text-slate-300">
                  {comparison.driver_b.laps_completed} Laps
                </div>
              </div>

              <div className="grid grid-cols-3 py-2.5 px-4 items-center">
                <div className="text-fastest font-bold flex items-center gap-1">
                  <Zap className="w-3 h-3 text-fastest" />
                  {comparison.driver_a.fastest_lap_time ?? "-"}
                </div>
                <div className="text-center text-slate-400">Fastest Lap</div>
                <div className="text-right text-fastest font-bold flex items-center justify-end gap-1">
                  <Zap className="w-3 h-3 text-fastest" />
                  {comparison.driver_b.fastest_lap_time ?? "-"}
                </div>
              </div>

              <div className="grid grid-cols-3 py-2.5 px-4 items-center">
                <div className="text-slate-200">
                  {comparison.driver_a.pit_stops_count} stops
                </div>
                <div className="text-center text-slate-400">Pit Stops</div>
                <div className="text-right text-slate-200">
                  {comparison.driver_b.pit_stops_count} stops
                </div>
              </div>
            </div>
          </div>

          {/* Stint Sequences Comparison */}
          <div className="space-y-3 font-mono text-xs">
            <h4 className="text-slate-400 font-bold uppercase tracking-wider">Tyre Strategy Comparison</h4>
            <div className="space-y-2">
              <div className="flex items-center gap-3 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/80">
                <span className="w-12 font-bold text-slate-300">{comparison.driver_a.driver.code}:</span>
                <div className="flex items-center gap-2 flex-wrap">
                  {comparison.driver_a.stints.map((s, idx) => (
                    <span key={s.stint_id} className="flex items-center gap-1.5">
                      <TyreBadge compound={s.compound} />
                      <span className="text-slate-400 text-[11px]">L{s.start_lap}-{s.end_lap} ({s.total_laps}l)</span>
                      {idx < comparison.driver_a.stints.length - 1 && (
                        <span className="text-slate-600">?</span>
                      )}
                    </span>
                  ))}
                </div>
              </div>

              <div className="flex items-center gap-3 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800/80">
                <span className="w-12 font-bold text-slate-300">{comparison.driver_b.driver.code}:</span>
                <div className="flex items-center gap-2 flex-wrap">
                  {comparison.driver_b.stints.map((s, idx) => (
                    <span key={s.stint_id} className="flex items-center gap-1.5">
                      <TyreBadge compound={s.compound} />
                      <span className="text-slate-400 text-[11px]">L{s.start_lap}-{s.end_lap} ({s.total_laps}l)</span>
                      {idx < comparison.driver_b.stints.length - 1 && (
                        <span className="text-slate-600">?</span>
                      )}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
