import { dataColor } from '../../lib/f1-theme';
import React, { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import type { LapChart } from "../../types/f1";
import { LineChart as LineChartIcon, Eye, EyeOff } from "lucide-react";

interface Props {
  lapChart: LapChart;
}

export const LapPositionChart: React.FC<Props> = ({ lapChart }) => {
  const [topOnly, setTopOnly] = useState(true);

  // Group entries into per-lap records: { lap: 0, VER: 1, NOR: 2, ... }
  const { chartData, driverLines } = useMemo(() => {
    const dataByLap: Record<number, Record<string, any>> = {};
    const driverMetaMap: Record<string, { code: string; name: string; color: string; constructorId: string }> = {};

    for (const entry of lapChart.entries) {
      if (!dataByLap[entry.lap]) {
        dataByLap[entry.lap] = { lap: entry.lap };
      }
      dataByLap[entry.lap][entry.driver_code] = entry.position;

      if (!driverMetaMap[entry.driver_code]) {
        driverMetaMap[entry.driver_code] = {
          code: entry.driver_code,
          name: entry.driver_name,
          color: entry.team_color,
          constructorId: entry.constructor_id,
        };
      }
    }

    const chartData = Object.values(dataByLap).sort((a, b) => a.lap - b.lap);

    // Get drivers sorted by finish position (from final lap)
    const finalLap = chartData[chartData.length - 1] || {};
    const sortedDrivers = Object.keys(driverMetaMap).sort((a, b) => {
      const posA = finalLap[a] ?? 99;
      const posB = finalLap[b] ?? 99;
      return posA - posB;
    });

    return {
      chartData,
      driverLines: sortedDrivers.map((code) => driverMetaMap[code]),
    };
  }, [lapChart]);

  const activeDrivers = topOnly ? driverLines.slice(0, 10) : driverLines;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider flex items-center gap-2">
            <LineChartIcon className="w-4 h-4 text-negative" />
            Lap-by-Lap Position Evolution
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            Interactive progression across {lapChart.total_laps} race laps (P1 at top)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setTopOnly(!topOnly)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-mono font-bold bg-slate-950 border border-slate-800 text-slate-300 hover:text-ink transition"
          >
            {topOnly ? (
              <>
                <Eye className="w-3.5 h-3.5 text-negative" />
                Showing Top 10 (Click for All)
              </>
            ) : (
              <>
                <EyeOff className="w-3.5 h-3.5 text-slate-400" />
                Showing All {driverLines.length} Drivers
              </>
            )}
          </button>
        </div>
      </div>

      {/* Driver Legend Chips */}
      <div className="flex flex-wrap gap-2 pt-1">
        {activeDrivers.map((d) => (
          <span
            key={d.code}
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-mono bg-slate-950 border border-slate-800/80"
          >
            <span
              className="w-2.5 h-2.5 rounded-full"
              style={{ backgroundColor: d.color }}
            />
            <span className="font-bold text-slate-200">{d.code}</span>
          </span>
        ))}
      </div>

      {/* Chart Canvas */}
      <div className="h-[360px] w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 10, right: 20, left: -10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--divider)" opacity={0.6} />
            <XAxis
              dataKey="lap"
              stroke="var(--muted)"
              tick={{ fill: "var(--muted)", fontSize: 11, fontFamily: "monospace" }}
              tickLine={{ stroke: "var(--border)" }}
              label={{
                value: "Race Lap",
                position: "insideBottomRight",
                offset: -5,
                fill: "var(--muted)",
                fontSize: 10,
                fontFamily: "monospace",
              }}
            />
            <YAxis
              reversed={true}
              domain={[1, topOnly ? 10 : 20]}
              ticks={topOnly ? [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] : [1, 5, 10, 15, 20]}
              stroke="var(--muted)"
              tick={{ fill: "var(--muted)", fontSize: 11, fontFamily: "monospace" }}
              tickLine={{ stroke: "var(--border)" }}
              label={{
                value: "Position (P1-P20)",
                angle: -90,
                position: "insideLeft",
                offset: 15,
                fill: "var(--muted)",
                fontSize: 10,
                fontFamily: "monospace",
              }}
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
              formatter={(value: any, name: any) => [`P${value}`, name]}
              labelFormatter={(label) => `Lap ${label}`}
            />
            {activeDrivers.map((d) => (
              <Line
                key={d.code}
                type="monotone"
                dataKey={d.code}
                stroke={dataColor(d.color)}
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4, stroke: "var(--canvas)", strokeWidth: 1 }}
                isAnimationActive={true}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
