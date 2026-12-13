import type { RaceResult } from '../../types/f1';
import { getTeamColor } from '../../lib/f1-theme';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Cell } from 'recharts';

interface Props {
  results: RaceResult[];
}

export const GridToFinishChart = ({ results }: Props) => {
  const chartData = results
    .filter((r) => r.finish_position !== null && r.finish_position !== undefined)
    .map((r) => ({
      code: r.driver.code,
      name: r.driver.full_name,
      delta: r.position_delta,
      grid: r.grid_position,
      finish: r.finish_position,
      color: getTeamColor(r.constructor.constructor_id)
    }))
    .sort((a, b) => (b.delta - a.delta));

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-bold text-ink uppercase tracking-wider">
            Grid to Finish Progression
          </h3>
          <p className="text-xs text-slate-400 font-mono">
            Positions Gained (+) & Lost (-) From Starting Grid
          </p>
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
            <XAxis 
              dataKey="code" 
              stroke="var(--muted)" 
              fontSize={11} 
              tickLine={false} 
            />
            <YAxis 
              stroke="var(--muted)" 
              fontSize={11} 
              tickLine={false} 
              domain={[-10, 10]} 
            />
            <Tooltip
              content={({ active, payload }) => {
                if (active && payload && payload.length) {
                  const data = payload[0].payload;
                  return (
                    <div className="bg-slate-950 border border-slate-800 p-2.5 rounded-lg shadow-xl text-xs font-mono">
                      <div className="font-bold text-ink mb-1">{data.name} ({data.code})</div>
                      <div className="text-slate-400">Grid: P{data.grid} → Finish: P{data.finish}</div>
                      <div className={`font-bold ${data.delta >= 0 ? 'text-positive' : 'text-negative'}`}>
                        Delta: {data.delta >= 0 ? `+${data.delta}` : data.delta}
                      </div>
                    </div>
                  );
                }
                return null;
              }}
            />
            <Bar dataKey="delta" radius={[3, 3, 0, 0]}>
              {chartData.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={entry.delta > 0 ? '#10B981' : entry.delta < 0 ? '#F43F5E' : '#64748B'} 
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
