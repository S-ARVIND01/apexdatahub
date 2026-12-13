import { dataColor } from '../../lib/f1-theme';
import React, { useState, useMemo } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import type { PointsProgression } from "../../types/f1";
import { TrendingUp, Users, Shield } from "lucide-react";

interface Props {
  data: PointsProgression;
}

export const PointsProgressionChart: React.FC<Props> = ({ data }) => {
  const [viewMode, setViewMode] = useState<"drivers" | "constructors">("drivers");

  const { chartData, seriesList } = useMemo(() => {
    const rawList = viewMode === "drivers" ? data.drivers : data.constructors;
    const seriesMeta: { id: string; name: string; color: string }[] = [];
    const roundsMap: Record<number, Record<string, any>> = {};

    for (const series of rawList) {
      if (!series || series.length === 0) continue;
      const first = series[0];
      const id = viewMode === "drivers" ? (first.driver_code || first.driver_id || "D") : (first.constructor_id || "C");
      const name = id.toUpperCase();
      seriesMeta.push({ id, name, color: first.team_color });

      for (const pt of series) {
        if (!roundsMap[pt.round_number]) {
          roundsMap[pt.round_number] = {
            round: pt.round_number,
            raceName: pt.race_name,
          };
        }
        roundsMap[pt.round_number][id] = pt.cumulative_points;
      }
    }

    const chartData = Object.values(roundsMap).sort((a, b) => a.round - b.round);
    return { chartData, seriesList: seriesMeta };
  }, [data, viewMode]);

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-3">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-positive" />
            Championship Points Progression
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            Cumulative points tally across completed 2024 rounds
          </p>
        </div>

        <div className="flex items-center bg-slate-950 p-1 rounded-lg border border-slate-800 font-mono text-xs">
          <button
            onClick={() => setViewMode("drivers")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md font-bold transition-all ${
              viewMode === "drivers"
                ? "bg-red-700 text-on-accent shadow"
                : "text-slate-400 hover:text-ink"
            }`}
          >
            <Users className="w-3.5 h-3.5" />
            DRIVERS
          </button>
          <button
            onClick={() => setViewMode("constructors")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md font-bold transition-all ${
              viewMode === "constructors"
                ? "bg-red-700 text-on-accent shadow"
                : "text-slate-400 hover:text-ink"
            }`}
          >
            <Shield className="w-3.5 h-3.5" />
            CONSTRUCTORS
          </button>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-2 pt-1">
        {seriesList.map((s) => (
          <span
            key={s.id}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-mono bg-slate-950 border border-slate-800/80"
          >
            <span
              className="w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: s.color }}
            />
            <span className="font-bold text-slate-200">{s.name}</span>
          </span>
        ))}
      </div>

      {/* Chart Canvas */}
      <div className="h-[280px] w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 10, right: 20, left: -10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--divider)" opacity={0.6} />
            <XAxis
              dataKey="round"
              stroke="var(--muted)"
              tick={{ fill: "var(--muted)", fontSize: 11, fontFamily: "monospace" }}
              tickLine={{ stroke: "var(--border)" }}
              unit="R"
            />
            <YAxis
              stroke="var(--muted)"
              tick={{ fill: "var(--muted)", fontSize: 11, fontFamily: "monospace" }}
              tickLine={{ stroke: "var(--border)" }}
              unit=" pts"
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "var(--panel)",
                borderColor: "var(--border)",
                borderRadius: "0.5rem",
                color: "var(--text)",
                fontFamily: "monospace",
                fontSize: "12px",
              }}
              formatter={(value: any, name: any) => [`${value} pts`, name]}
              labelFormatter={(label, payload) => {
                const raceName = payload?.[0]?.payload?.raceName ?? "";
                return `Round ${label}: ${raceName}`;
              }}
            />
            {seriesList.map((s) => (
              <Line
                key={s.id}
                type="monotone"
                dataKey={s.id}
                stroke={dataColor(s.color)}
                strokeWidth={2.5}
                dot={{ r: 3, fill: s.color }}
                activeDot={{ r: 5, stroke: "var(--canvas)", strokeWidth: 1.5 }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
