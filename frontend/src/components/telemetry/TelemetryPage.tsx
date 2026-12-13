import React, { useMemo } from 'react';
import { useTelemetry } from '../../hooks/useTelemetry';
import { TelemetryChannelChart } from './TelemetryChannelChart';
import { compareRows, formatLapTime, timeDeltaRows, traceRows } from '../../lib/telemetry';
import { AlertCircle, GitCompare, Loader2 } from 'lucide-react';

interface Props {
  raceId: string;
  raceName: string;
}

/**
 * Phase 5 - Telemetry.
 *
 * Lap-level technical analysis for one driver and one lap, plus a synchronized
 * two-driver comparison. Every chart shares a hover sync group keyed on
 * distance along the lap.
 */
export const TelemetryPage: React.FC<Props> = ({ raceId, raceName }) => {
  const t = useTelemetry(raceId);

  const rows = useMemo(() => (t.trace ? traceRows(t.trace) : []), [t.trace]);
  const rowsA = useMemo(
    () => (t.comparison ? compareRows(t.comparison.driver_a, t.comparison.driver_b, 'a', 'b') : []),
    [t.comparison],
  );
  const deltaRows = useMemo(
    () => (t.comparison ? timeDeltaRows(t.comparison.driver_a, t.comparison.driver_b) : []),
    [t.comparison],
  );

  const telemetryLaps = (t.lapList?.laps ?? []).filter((l) => l.has_telemetry);
  const compareTelemetryLaps = (t.compareLapList?.laps ?? []).filter((l) => l.has_telemetry);

  const trace = t.trace;
  const cmp = t.comparison;
  const distanceEnd = Math.max(1, rows.at(-1)?.distance ?? 0, rowsA.at(-1)?.distance ?? 0);
  const distanceDomain: [number, number] = [0, distanceEnd];

  return (
    <div className="space-y-6">
      <header className="workspace-header telemetry-header">
        <div>
          <p className="technical-label">{raceName || raceId} · Race session</p>
          <h1>Lap Telemetry Lab</h1>
          <p className="mt-2 text-sm text-slate-400">Inspect a lap by distance. Hover a chart to follow the same position across channels.{t.compareEnabled && ' Comparisons start on each driver\'s fastest valid lap with telemetry. You can change either lap.'}</p>
        </div>
        <div className="telemetry-controls w-full">
          <div className="flex flex-wrap items-end gap-3 font-mono text-xs">
            <div className="min-w-0 flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Driver</span>
              <select
                aria-label="Driver"
                value={t.driverId}
                onChange={(e) => t.selectDriver(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {t.drivers.map((d) => (
                  <option key={d.driver_id} value={d.driver_id}>
                    {d.driver_code} - {d.driver_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="min-w-0 flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Lap</span>
              <select
                aria-label="Lap"
                disabled={!telemetryLaps.length}
                value={t.lapNumber ?? ''}
                onChange={(e) => t.selectLap(Number(e.target.value))}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {telemetryLaps.map((l) => (
                  <option key={l.lap_number} value={l.lap_number}>
                    Lap {l.lap_number} - {l.lap_time_str ?? '--'} {l.compound ? `(${l.compound})` : ''}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              aria-pressed={t.compareEnabled}
              onClick={t.toggleCompare}
              disabled={t.drivers.length < 2}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-lg font-bold transition disabled:opacity-40 disabled:cursor-not-allowed ${
                t.compareEnabled
                  ? 'bg-red-700 text-on-accent shadow'
                  : 'bg-slate-950 border border-slate-800 text-slate-300 hover:text-ink'
              }`}
            >
              <GitCompare className="w-3.5 h-3.5" />
              {t.compareEnabled ? 'Comparing' : 'Compare'}
            </button>
          </div>

        {t.compareEnabled && (
          <div className="mt-4 pt-4 border-t border-slate-800/80 flex flex-wrap items-end gap-3 font-mono text-xs">
            <div className="min-w-0 flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Compare driver</span>
              <select
                aria-label="Compare driver"
                value={t.compareDriverId}
                onChange={(e) => t.selectCompareDriver(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {t.drivers
                  .filter((d) => d.driver_id !== t.driverId)
                  .map((d) => (
                    <option key={d.driver_id} value={d.driver_id}>
                      {d.driver_code} - {d.driver_name}
                    </option>
                  ))}
              </select>
            </div>

            <div className="min-w-0 flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Compare lap</span>
              <select
                aria-label="Compare lap"
                disabled={!compareTelemetryLaps.length}
                value={t.compareLapNumber ?? ''}
                onChange={(e) => t.selectCompareLap(Number(e.target.value))}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {compareTelemetryLaps.map((l) => (
                  <option key={l.lap_number} value={l.lap_number}>
                    Lap {l.lap_number} - {l.lap_time_str ?? '--'} {l.compound ? `(${l.compound})` : ''}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}
        </div>
      </header>

      {/* Loading */}
      {(t.loading || t.fetchingDriver) && !trace && (
        <div className="flex flex-col items-center justify-center py-20 text-slate-400 gap-3 font-mono text-xs">
          <Loader2 className="w-8 h-8 animate-spin text-negative" />
          <span role="status">{t.fetchingDriver ? 'Fetching selected driver telemetry…' : 'Loading lap telemetry…'}</span>
        </div>
      )}

      {/* Error */}
      {t.error && !trace && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          <span role="alert">{t.error}</span>
          <button type="button" onClick={t.reload} className="ml-auto rounded border border-rose-500/30 px-3 py-1">
            Retry
          </button>
        </div>
      )}

      {trace && (
        <dl className="instrument-strip" aria-label="Selected lap measurements">
          <div><dt>Driver</dt><dd>{trace.driver_code}</dd><small>{trace.driver_name}</small></div>
          <div><dt>Lap</dt><dd>{trace.lap_number}</dd><small>{trace.compound ?? 'Compound unavailable'}</small></div>
          <div><dt>Lap time</dt><dd>{trace.lap_time_str ?? formatLapTime(trace.lap_time_sec)}</dd></div>
          <div><dt>Max speed</dt><dd>{rows.some((row) => row.speed != null) ? `${trace.max_speed.toFixed(0)} km/h` : '—'}</dd></div>
          <div><dt>DRS open</dt><dd>{trace.drs_open_pct == null ? '—' : `${trace.drs_open_pct.toFixed(0)}%`}</dd></div>
          <div><dt>Lap distance</dt><dd>{trace.lap_distance.toFixed(0)} m</dd></div>
        </dl>
      )}

      {/* Single-driver channels */}
      {trace && (
        <div className="telemetry-stack">
          <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
            title={`Speed - ${trace.driver_code} L${trace.lap_number}`}
            unit="km/h"
            data={rows}
            domain={[0, 360]}
            height={210}
            series={[{ key: 'speed', label: `${trace.driver_code} speed`, color: trace.team_color, kind: 'area' }]}
          />
          <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
            title="Throttle / Brake"
            unit="%"
            data={rows}
            domain={[0, 100]}
            height={210}
            series={[
              { key: 'throttle', label: 'Throttle', color: '#22C55E' },
              { key: 'brake', label: 'Brake', color: '#EF4444', kind: 'step' },
            ]}
          />
          <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
            title="Gear"
            unit="gear"
            data={rows}
            domain={[0, 8]}
            series={[{ key: 'gear', label: 'Gear', color: '#38BDF8', kind: 'step' }]}
          />
          <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
            title="RPM"
            unit="rpm"
            data={rows}
            series={[{ key: 'rpm', label: 'RPM', color: '#F59E0B' }]}
          />
          <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
            title="DRS"
            unit="state"
            data={rows}
            domain={[0, 1]}
            format={(v) => (v > 0.5 ? 'OPEN' : 'CLOSED')}
            series={[{ key: 'drs', label: 'DRS', color: '#B66DFF', kind: 'step' }]}
          />
        </div>
      )}

      {/* Two-driver comparison */}
      {t.compareEnabled && (
        <div className="space-y-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <h3 className="text-sm font-bold text-ink uppercase tracking-wider flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-negative" />
              Synchronized two-driver comparison
            </h3>
            {cmp ? (
              <div className="flex flex-wrap items-center gap-4 mt-3 font-mono text-xs">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: cmp.driver_a.team_color }} />
                  <span className="font-bold text-slate-200">{cmp.driver_a.driver_code}</span>
                  <span className="text-slate-500">L{cmp.driver_a.lap_number}</span>
                  <span className="text-fastest">{cmp.driver_a.lap_time_str ?? '--'}</span>
                </span>
                <span className="text-slate-600">vs</span>
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: cmp.driver_b.team_color }} />
                  <span className="font-bold text-slate-200">{cmp.driver_b.driver_code}</span>
                  <span className="text-slate-500">L{cmp.driver_b.lap_number}</span>
                  <span className="text-fastest">{cmp.driver_b.lap_time_str ?? '--'}</span>
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-2 mt-3 text-slate-400 font-mono text-xs">
                {t.compareLoading ? <Loader2 className="w-4 h-4 animate-spin text-negative" /> : null}
                {t.compareLoading ? 'Loading comparison…' : 'Comparison unavailable for the selected laps.'}
              </div>
            )}
          </div>

          {cmp && (
            <div className="telemetry-stack">
              <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
                title="Speed - head to head"
                unit="km/h"
                data={rowsA}
                domain={[0, 360]}
                height={220}
                series={[
                  { key: 'a_speed', label: `${cmp.driver_a.driver_code} (A)`, color: cmp.driver_a.team_color, kind: 'line' },
                  { key: 'b_speed', label: `${cmp.driver_b.driver_code} (B)`, color: cmp.driver_b.team_color, dash: '5 3', kind: 'line' },
                ]}
              />
              <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
                title="Throttle - head to head"
                unit="%"
                data={rowsA}
                domain={[0, 100]}
                height={220}
                series={[
                  { key: 'a_throttle', label: `${cmp.driver_a.driver_code} throttle`, color: cmp.driver_a.team_color },
                  { key: 'b_throttle', label: `${cmp.driver_b.driver_code} throttle`, color: cmp.driver_b.team_color, dash: '5 3' },
                ]}
              />
              <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
                title="Brake - head to head"
                unit="%"
                data={rowsA}
                domain={[0, 100]}
                series={[
                  { key: 'a_brake', label: `${cmp.driver_a.driver_code} brake`, color: cmp.driver_a.team_color, kind: 'step' },
                  { key: 'b_brake', label: `${cmp.driver_b.driver_code} brake`, color: cmp.driver_b.team_color, dash: '5 3', kind: 'step' },
                ]}
              />
              <TelemetryChannelChart
            numericDistance distanceDomain={distanceDomain}
                title={`Cumulative time delta (A ${cmp.driver_a.driver_code} - B ${cmp.driver_b.driver_code})`}
                unit="s"
                data={deltaRows}
                referenceY={0}
                format={(v) => v.toFixed(3)}
                series={[{ key: 'delta', label: 'Delta', color: '#F59E0B' }]}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
};
