import { dataColor } from '../../lib/f1-theme';
import React from 'react';
import {
  ResponsiveContainer,
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from 'recharts';

export interface ChartSeries {
  key: string;
  label: string;
  color: string;
  dash?: string;
  kind?: 'line' | 'step' | 'area';
}

interface Props {
  title: string;
  unit: string;
  data: Array<Record<string, any>>;
  series: ChartSeries[];
  domain?: [number, number] | ['auto', 'auto'];
  height?: number;
  format?: (value: number) => string;
  /** Optional horizontal reference line (e.g. the zero line on a delta chart). */
  referenceY?: number;
  /** Charts sharing a syncId highlight the hovered distance together. */
  syncId?: string;
  distanceUnit?: string;
  xLabel?: string;
  numericDistance?: boolean;
  distanceDomain?: [number, number];
}

/**
 * One telemetry channel plotted against distance along the lap.
 *
 * All charts in the telemetry view share `syncId`, so hovering any chart
 * highlights the same distance on every other chart - the distance-linked
 * hover required by the roadmap.
 */
export const TelemetryChannelChart: React.FC<Props> = ({
  title,
  unit,
  data,
  series,
  domain,
  height = 170,
  format,
  referenceY,
  syncId = 'telemetry-sync',
  distanceUnit = 'm',
  xLabel,
  numericDistance = false,
  distanceDomain,
}) => {
  const fmt = format ?? ((value: number) => value.toFixed(0));

  const available = series.some(({ key }) => data.some((row) => typeof row[key] === 'number' && Number.isFinite(row[key])));

  return (
    <section className="apex-panel telemetry-channel" aria-label={title}>
      <header className="flex flex-wrap items-center gap-x-4 gap-y-1 px-3 pt-2">
        <h3 className="font-semibold text-slate-200">{title}</h3>
        <span className="text-xs font-mono text-slate-400">{unit}</span>
        {series.length > 1 && <ul className="flex flex-wrap gap-3 text-xs text-slate-400">
          {series.map((entry) => <li className="flex items-center gap-1" key={entry.key}>
            <span aria-hidden="true" style={{ borderTop: `2px ${entry.dash ? 'dashed' : 'solid'} ${dataColor(entry.color)}`, width: 14 }} />
            {entry.label}
          </li>)}
        </ul>}
      </header>
      {!available ? <p className="panel-empty text-slate-400">Channel data unavailable for this selection.</p> : (
      <div style={{ height }} className="w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
            data={data}
            margin={{ top: 5, right: 12, left: -14, bottom: 0 }}
            syncId={syncId}
            syncMethod={distanceDomain ? (ticks, event) => ticks.reduce((nearest, tick, index) =>
              Math.abs(Number(tick.value) - Number(event.activeLabel)) < Math.abs(Number(ticks[nearest]?.value) - Number(event.activeLabel))
                ? index : nearest, 0) : 'index'}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--divider)" opacity={0.5} />
            <XAxis
              dataKey="distance"
              type={numericDistance ? 'number' : 'category'}
              domain={numericDistance ? distanceDomain ?? ['dataMin', 'dataMax'] : undefined}
              tickFormatter={numericDistance ? (value: number) => `${Math.round(value)}${distanceDomain ? ` ${distanceUnit}` : ''}` : undefined}
              stroke="var(--border-strong)"
              tick={{ fill: 'var(--muted)', fontSize: 10, fontFamily: 'monospace' }}
              tickLine={false}
            />
            <YAxis
              stroke="var(--border-strong)"
              domain={domain ?? ['auto', 'auto']}
              tick={{ fill: 'var(--muted)', fontSize: 10, fontFamily: 'monospace' }}
              tickLine={false}
              width={46}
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
              labelFormatter={(label) => xLabel
                ? `${xLabel} ${Math.round(Number(label))}` : `Distance ${Math.round(Number(label))} ${distanceUnit}`}
              formatter={(value: any, name: any) => [`${fmt(Number(value))} ${unit}`, name]}
            />
            {referenceY !== undefined && (
              <ReferenceLine y={referenceY} stroke="var(--muted)" strokeDasharray="4 4" />
            )}
            {series.map((s) =>
              s.kind === 'area' ? (
                <Area
                  key={s.key}
                  type="monotone"
                  dataKey={s.key}
                  name={s.label}
                  stroke={dataColor(s.color)}
                  strokeDasharray={s.dash}
                  fill={s.color}
                  fillOpacity={0.08}
                  strokeWidth={1.8}
                  dot={false}
                  isAnimationActive={false}
                />
              ) : (
                <Line
                  key={s.key}
                  type={s.kind === 'step' ? 'stepAfter' : 'monotone'}
                  dataKey={s.key}
                  name={s.label}
                  stroke={dataColor(s.color)}
                  strokeDasharray={s.dash}
                  strokeWidth={1.8}
                  dot={false}
                  isAnimationActive={false}
                />
              ),
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      )}
    </section>
  );
};
