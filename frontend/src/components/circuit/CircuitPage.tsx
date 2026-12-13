import { dataColor } from '../../lib/f1-theme';
import { PageHeader } from '../layout/PageHeader';
import React, { useMemo, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useCircuit } from '../../hooks/useCircuit';
import { CircuitMap } from './CircuitMap';
import { TelemetryIngestionCard } from '../f1/TelemetryIngestionCard';
import {
  CHANNEL_META,
  CIRCUIT_CHANNELS,
  channelValue,
  indexAtDistance,
  rampStops,
} from '../../lib/circuit';
import type { CircuitChannel } from '../../lib/circuit';
import { formatLapTime } from '../../lib/telemetry';
import { circuitDelta, DELTA_EVEN, DELTA_GAIN, DELTA_LOSS, DELTA_MISSING, formatCircuitDelta } from '../../lib/circuitDelta';
import { Activity, AlertCircle, GitCompare, Loader2 } from 'lucide-react';

interface Props {
  raceId: string;
  raceName: string;
}

/**
 * Phase 6 - Circuit Analysis.
 *
 * Maps the selected lap onto the circuit and colours the racing line by the
 * chosen channel. Corner markers and DRS zones are derived from the stored
 * telemetry and are labelled as such; sector boundaries are not shown because
 * the data does not contain their positions.
 */
export const CircuitPage: React.FC<Props> = ({ raceId, raceName }) => {
  const c = useCircuit(raceId);
  const [colour, setColour] = useState<CircuitChannel | 'delta'>('speed');
  const [hoverDistance, setHoverDistance] = useState<number | null>(null);

  const trace = c.trace?.race_id === raceId && c.trace.driver.driver_id === c.driverId
    && c.trace.lap_number === c.lapNumber ? c.trace : null;
  const ghost = c.compareEnabled && c.ghostTrace?.race_id === raceId
    && c.ghostTrace.driver.driver_id === c.compareDriverId && c.ghostTrace.lap_number === c.compareLapNumber
    ? c.ghostTrace : null;
  const deltaMode = colour === 'delta' && c.compareEnabled;
  const channel = colour === 'delta' ? 'speed' : colour;
  const meta = CHANNEL_META[channel];
  const comparison = useMemo(() => trace && ghost ? circuitDelta(trace.points, ghost.points) : null, [trace, ghost]);
  const chartLabel = deltaMode ? 'Cumulative time delta' : meta.label;

  const stripData = useMemo(
    () =>
      trace
        ? trace.points.map((p) => ({ distance: Math.round(p.distance), value: channelValue(p, channel) }))
        : [],
    [trace, channel],
  );

  const hoverPoint = useMemo(() => {
    if (!trace || hoverDistance == null) return null;
    return trace.points[indexAtDistance(trace.points, hoverDistance)] ?? null;
  }, [trace, hoverDistance]);

  const telemetryLaps = (c.lapList?.laps ?? []).filter((l) => l.has_telemetry);
  const compareLaps = (c.compareLapList?.laps ?? []).filter((l) => l.has_telemetry);
  const accent = trace?.constructor.color_hex ?? '#E8002D';

  return (
    <div className="space-y-6">
      {/* Header + controls */}
      <PageHeader title={trace?.circuit?.circuit_name ?? 'Circuit'} context={raceName || raceId}
        description={trace?.circuit
          ? [trace.circuit.city, trace.circuit.country, trace.circuit.length_km ? `${trace.circuit.length_km} km` : '', trace.circuit.corners ? `${trace.circuit.corners} corners` : '', trace.circuit.drs_zones ? `${trace.circuit.drs_zones} DRS zones` : ''].filter(Boolean).join(' \u00b7 ')
          : 'Select a driver and lap to map the recorded racing line.'} />
      <div className="apex-panel p-4">
        <div>
          <div className="flex flex-wrap items-end gap-3 font-mono text-xs">
            <div className="flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Driver</span>
              <select
                aria-label="Reference driver"
                value={c.driverId}
                onChange={(e) => c.selectDriver(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {c.drivers.map((d) => (
                  <option key={d.driver_id} value={d.driver_id}>
                    {d.driver_code} - {d.driver_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Lap</span>
              <select
                aria-label="Reference lap"
                value={c.lapNumber ?? ''}
                onChange={(e) => c.selectLap(Number(e.target.value))}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {telemetryLaps.map((l) => (
                  <option key={l.lap_number} value={l.lap_number}>
                    Lap {l.lap_number} - {l.lap_time_str ?? '--'}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Colour by</span>
              <select
                aria-label="Colour by"
                value={deltaMode ? 'delta' : channel}
                onChange={(e) => {
                  const next = e.target.value as CircuitChannel | 'delta';
                  setColour(next);
                  if (next === 'delta' && !c.compareEnabled) c.toggleCompare();
                }}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[120px]"
              >
                {CIRCUIT_CHANNELS.map((ch) => (
                  <option key={ch} value={ch}>
                    {CHANNEL_META[ch].label}
                  </option>
                ))}
                <option value="delta" disabled={!c.drivers.length}>Time gain / loss</option>
              </select>
            </div>

            <button
              onClick={c.toggleCompare}
              disabled={!c.drivers.length}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-lg font-bold transition disabled:opacity-40 disabled:cursor-not-allowed ${
                c.compareEnabled
                  ? 'bg-red-700 text-on-accent shadow'
                  : 'bg-slate-950 border border-slate-800 text-slate-300 hover:text-ink'
              }`}
            >
              <GitCompare className="w-3.5 h-3.5" />
              {c.compareEnabled ? 'Ghost on' : 'Ghost lap'}
            </button>
          </div>
        </div>

        {c.compareEnabled && (
          <div className="mt-4 pt-4 border-t border-slate-800/80 flex flex-wrap items-end gap-3 font-mono text-xs">
            <div className="flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Ghost driver</span>
              <select
                aria-label="Comparison driver"
                value={c.compareDriverId}
                onChange={(e) => c.selectCompareDriver(e.target.value)}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {c.drivers
                  .map((d) => (
                    <option key={d.driver_id} value={d.driver_id}>
                      {d.driver_code} - {d.driver_name}
                    </option>
                  ))}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <span className="text-slate-500 uppercase text-[10px]">Ghost lap</span>
              <select
                aria-label="Comparison lap"
                value={c.compareLapNumber ?? ''}
                onChange={(e) => c.selectCompareLap(Number(e.target.value))}
                className="bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5 text-slate-200 focus:border-red-500 focus:outline-none min-w-[150px]"
              >
                {compareLaps.map((l) => (
                  <option key={l.lap_number} value={l.lap_number}>
                    Lap {l.lap_number} - {l.lap_time_str ?? '--'}
                  </option>
                ))}
              </select>
            </div>
            <span className="text-slate-500">
              ghost line: <span style={{ color: dataColor(c.ghostTrace?.constructor.color_hex ?? '#94A3B8', 'label') }}>
                {c.ghostTrace?.driver.code ?? '—'}
              </span>
            </span>
          </div>
        )}
      </div>

      {/* Not ingested */}
      {!c.available && (
        <TelemetryIngestionCard
          raceId={raceId}
          raceName={raceName}
          requires="position"
          featureName="Circuit Racing Line"
          onIngested={c.reload}
        />
      )}

      {c.available && c.loading && !trace && (
        <div className="flex flex-col items-center justify-center py-20 text-slate-400 gap-3 font-mono text-xs">
          <Loader2 className="w-8 h-8 animate-spin text-negative" />
          Mapping lap onto circuit...
        </div>
      )}

      {c.available && c.error && !trace && (
        <div className="bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 text-negative text-sm flex items-center gap-2">
          <AlertCircle className="w-5 h-5" />
          {c.error}
        </div>
      )}

      {trace && (
        <>
          {/* Summary strip */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 font-mono text-xs">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">Driver</span>
              <span className="font-bold text-ink text-sm">{trace.driver.code}</span>
              <span className="text-slate-400 block truncate">{trace.driver.full_name}</span>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">Lap</span>
              <span className="font-bold text-ink text-sm">L{trace.lap_number}</span>
              <span className="text-slate-400 block">{trace.compound ?? '--'}</span>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">Lap time</span>
              <span className="font-bold text-fastest text-sm">
                {trace.lap_time_str ?? formatLapTime(trace.lap_time_sec)}
              </span>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">Max speed</span>
              <span className="font-bold text-ink text-sm">{trace.max_speed.toFixed(0)} km/h</span>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">Corners (derived)</span>
              <span className="font-bold text-ink text-sm">{trace.derived_corners.length}</span>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-500 text-[10px] uppercase block">DRS zones (observed)</span>
              <span className="font-bold text-ink text-sm">{trace.drs_ranges.length}</span>
            </div>
          </div>

          {/* Map + legend */}
          <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_260px] gap-4">
            <CircuitMap
              points={trace.points}
              bounds={trace.bounds}
              channel={channel}
              corners={trace.derived_corners}
              drsRanges={trace.drs_ranges}
              startFinish={trace.start_finish}
              hoverDistance={hoverDistance}
              onHoverDistance={setHoverDistance}
              ghostPoints={ghost?.points}
              ghostColor={ghost?.constructor.color_hex}
              accentColor={accent}
              sectionDelta={deltaMode ? comparison?.sectionAt ?? (() => null) : undefined}
            />

            <div className="space-y-4">
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300 mb-3">
                  {deltaMode ? 'Time change per 100 m section' : `${meta.label} scale`}
                </h4>
                {deltaMode ? (
                  <>
                    <ul className="space-y-2 text-xs text-slate-300">
                      {[[DELTA_GAIN, 'Comparison gains time'], [DELTA_LOSS, 'Comparison loses time'],
                        [DELTA_EVEN, 'Within 0.01 s'], [DELTA_MISSING, 'No shared timing']].map(([color, label]) => (
                        <li key={label} className="flex items-center gap-2">
                          <span className="h-2 w-4 rounded" style={{ backgroundColor: color }} />{label}
                        </li>
                      ))}
                    </ul>
                    <p className="mt-3 text-xs text-slate-400">
                      {ghost ? `${ghost.driver.code} L${ghost.lap_number} vs ${trace.driver.code} L${trace.lap_number}` : 'Select a comparison lap with usable timing.'}
                    </p>
                    {ghost && !comparison?.hasData && <p className="mt-2 text-xs text-slate-400">No comparable sections for these laps.</p>}
                  </>
                ) : <>
                <div className="flex h-3 rounded overflow-hidden border border-slate-800">
                  {rampStops(12).map((color, i) => (
                    <div key={i} className="flex-1" style={{ backgroundColor: color }} />
                  ))}
                </div>
                <div className="flex justify-between text-[10px] font-mono text-slate-500 mt-1">
                  <span>
                    {meta.min} {meta.unit}
                  </span>
                  <span>
                    {meta.max} {meta.unit}
                  </span>
                </div>
                <p className="text-[10px] font-mono text-slate-500 mt-3">
                  Fixed scale so laps and drivers stay comparable.
                </p>
                </>}
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300 mb-3">
                  Hover readout
                </h4>
                {hoverPoint ? (
                  <dl className="font-mono text-xs space-y-1.5">
                    {deltaMode && <>
                      <div className="flex justify-between gap-2">
                        <dt className="text-slate-500">Cumulative delta</dt>
                        <dd>{formatCircuitDelta(comparison?.deltaAt(hoverPoint.distance) ?? null)}</dd>
                      </div>
                      <div className="flex justify-between gap-2">
                        <dt className="text-slate-500">Section change</dt>
                        <dd>{formatCircuitDelta(comparison?.sectionAt(hoverPoint.distance) ?? null)}</dd>
                      </div>
                    </>}
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Distance</dt>
                      <dd className="text-slate-200">{hoverPoint.distance.toFixed(0)} m</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Speed</dt>
                      <dd className="text-slate-200">{hoverPoint.speed.toFixed(0)} km/h</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Throttle</dt>
                      <dd className="text-slate-200">{hoverPoint.throttle.toFixed(0)} %</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Brake</dt>
                      <dd className="text-slate-200">{hoverPoint.brake > 0 ? 'ON' : 'off'}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">Gear</dt>
                      <dd className="text-slate-200">{hoverPoint.gear}</dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-slate-500">DRS</dt>
                      <dd className={hoverPoint.drs_open ? 'text-fastest' : 'text-slate-400'}>
                        {hoverPoint.drs_open == null ? 'Unavailable' : hoverPoint.drs_open ? 'OPEN' : 'closed'}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <p className="text-[11px] font-mono text-slate-500">
                    Move the pointer over the circuit or the strip chart — both stay linked by
                    distance along the lap.
                  </p>
                )}
              </div>

              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-300 mb-3 flex items-center gap-2">
                  <Activity className="w-3.5 h-3.5 text-negative" />
                  Derived geometry
                </h4>
                <ul className="text-[11px] font-mono text-slate-400 space-y-1.5">
                  <li>
                    <span className="text-slate-200">Corners</span> — derived from heading change along
                    the stored racing line (not official track metadata).
                  </li>
                  <li>
                    <span className="text-slate-200">DRS zones</span> — contiguous ranges where DRS was
                    observed open on this lap.
                  </li>
                  <li>
                    <span className="text-slate-200">Sectors</span> — not shown: sector{' '}
                    <em>positions</em> are not present in the ingested data.
                  </li>
                </ul>
              </div>
            </div>
          </div>

          {/* Distance strip chart, linked to the map hover */}
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-ink uppercase tracking-wider">
                {deltaMode ? chartLabel : `${chartLabel} along the lap`}
              </h3>
              <span className="text-[10px] font-mono text-slate-500 uppercase">
                hover links to the circuit position
              </span>
            </div>
            {deltaMode && <p className="mb-3 text-xs text-slate-400">Comparison minus reference from the first shared timing point. Positive means the comparison is behind.</p>}
            <div className="h-[200px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={deltaMode ? comparison?.rows ?? [] : stripData}
                  margin={{ top: 8, right: 16, left: -12, bottom: 4 }}
                  onMouseMove={(state: any) => {
                    const label = state?.activeLabel;
                    if (label != null) setHoverDistance(Number(label));
                  }}
                  onMouseLeave={() => setHoverDistance(null)}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--divider)" opacity={0.5} />
                  <XAxis
                    dataKey="distance"
                    type="number"
                    domain={['dataMin', 'dataMax']}
                    tickFormatter={(distance: number) => Math.round(distance).toString()}
                    stroke="var(--border-strong)"
                    tick={{ fill: 'var(--muted)', fontSize: 10, fontFamily: 'monospace' }}
                    tickLine={false}
                  />
                  <YAxis
                    stroke="var(--border-strong)"
                    domain={deltaMode ? ['auto', 'auto'] : [meta.min, meta.max]}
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
                    labelFormatter={(label) => `Distance ${Math.round(Number(label))} m`}
                    formatter={(value) => [deltaMode ? formatCircuitDelta(Number(value)) : `${Number(value).toFixed(0)} ${meta.unit}`, chartLabel]}
                  />
                  {deltaMode && <ReferenceLine y={0} stroke="var(--muted)" />}
                  {hoverDistance != null && (
                    <ReferenceLine x={hoverDistance} stroke="var(--text)" strokeDasharray="3 3" />
                  )}
                  <Line
                    type={deltaMode ? 'linear' : 'monotone'}
                    dataKey="value"
                    stroke={dataColor(accent)}
                    strokeWidth={1.8}
                    dot={false}
                    connectNulls={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
