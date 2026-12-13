import { dataColor } from '../../lib/f1-theme';
import React from "react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from "recharts";
import type { TyreUsage } from "../../types/f1";
import { TyreBadge } from "../f1/TyreBadge";
import { CircleDot } from "lucide-react";

interface Props {
  tyreUsage: TyreUsage;
}

const COMPOUND_COLORS: Record<string, string> = {
  SOFT: "#EF4444",
  MEDIUM: "#EAB308",
  HARD: "#F8FAFC",
  INTERMEDIATE: "#22C55E",
  WET: "#3B82F6",
};

export const TyreUsageChart: React.FC<Props> = ({ tyreUsage }) => {
  const chartData = tyreUsage.compounds.map((c) => ({
    name: c.compound,
    laps: c.total_laps,
    pct: c.pct_of_race,
    stints: c.total_stints,
    drivers: c.drivers_count,
    color: COMPOUND_COLORS[c.compound] || "#94A3B8",
  }));

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-4">
      <div className="border-b border-slate-800/80 pb-3">
        <h3 className="text-base font-bold text-ink uppercase tracking-wider flex items-center gap-2">
          <CircleDot className="w-4 h-4 text-warning" />
          Pirelli Tyre Compound Allocation & Usage
        </h3>
        <p className="text-xs text-slate-400 font-mono">
          Aggregate race mileage: {tyreUsage.total_driver_laps} total driver-laps completed
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center">
        {/* Horizontal Bar Chart */}
        <div className="h-[200px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ top: 10, right: 30, left: 20, bottom: 5 }}
            >
              <XAxis
                type="number"
                stroke="var(--muted)"
                tick={{ fill: "var(--muted)", fontSize: 11, fontFamily: "monospace" }}
                unit=" laps"
              />
              <YAxis
                type="category"
                dataKey="name"
                stroke="var(--muted)"
                tick={{ fill: "var(--secondary)", fontSize: 11, fontFamily: "monospace", fontWeight: "bold" }}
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
                formatter={(val: any, _name: any, item: any) => [
                  `${val} laps (${item.payload.pct}%)`,
                  "Total Laps",
                ]}
              />
              <Bar dataKey="laps" radius={[0, 4, 4, 0]}>
                {chartData.map((entry) => (
                  <Cell key={`cell-${entry.name}`} fill={entry.color} stroke={dataColor(entry.color)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Compound Stat Cards */}
        <div className="space-y-2.5 font-mono text-xs">
          {tyreUsage.compounds.map((c) => {
            const color = COMPOUND_COLORS[c.compound] || "#94A3B8";
            return (
              <div
                key={c.compound}
                className="bg-slate-950/70 border border-slate-800/80 rounded-lg p-2.5 flex items-center justify-between"
              >
                <div className="flex items-center gap-2.5">
                  <TyreBadge compound={c.compound} />
                  <div>
                    <span className="font-bold text-ink uppercase">{c.compound}</span>
                    <span className="text-slate-400 text-[11px] block">
                      {c.drivers_count} drivers • {c.total_stints} stints
                    </span>
                  </div>
                </div>

                <div className="text-right">
                  <div className="font-bold text-ink">{c.total_laps} laps</div>
                  <div className="text-[11px] font-semibold" style={{ color: dataColor(color, 'label') }}>
                    {c.pct_of_race}% of race
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
