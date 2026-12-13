import { dataColor } from '../../lib/f1-theme';
import { PageHeader } from '../layout/PageHeader';
import { useEffect, useState } from 'react';
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { f1Api } from '../../lib/api';
import type { RacePace } from '../../types/f1';
import { TyreBadge } from '../f1/TyreBadge';
import { StintTimeline } from './StintTimeline';

const COLORS = ['#38bdf8', '#fbbf24', '#f472b6', '#34d399'];
const VIEWS = ['Lap times', 'Rolling average', 'Pace delta'] as const;
type View = typeof VIEWS[number];

function formatLap(seconds: number | null) {
  if (seconds === null) return '—';
  const millis = Math.round(seconds * 1000);
  return `${Math.floor(millis / 60000)}:${((millis % 60000) / 1000).toFixed(3).padStart(6, '0')}`;
}

function formatDelta(seconds: number) {
  return `${seconds > 0 ? '+' : ''}${seconds.toFixed(3)} s`;
}

export function RacePacePage({ raceId, raceName }: { raceId: string; raceName: string }) {
  const [pace, setPace] = useState<RacePace | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [selected, setSelected] = useState<string[]>([]);
  const [reference, setReference] = useState('');
  const [view, setView] = useState<View>('Lap times');

  useEffect(() => {
    let active = true;
    f1Api.getRacePace(raceId).then((data) => {
      if (!active) return;
      setPace(data);
      const timed = data.drivers.filter((driver) => driver.laps.some((lap) => lap.exclusion === null));
      setSelected((timed.length ? timed : data.drivers).slice(0, 2).map((driver) => driver.driver_id));
      setError(false);
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [raceId, retry]);

  const header = (
    <PageHeader title="Race Pace &amp; Strategy" context={raceName}
      description="Compare clean lap times, pace trends and stint performance across the race." />
  );
  if (error) return <section className="space-y-4">{header}<p role="alert">Race pace could not be loaded.</p>
    <button className="rounded border border-slate-600 px-3 py-1" onClick={() => { setError(false); setRetry(retry + 1); }}>Retry</button>
  </section>;
  if (!pace) return <section className="space-y-4">{header}<p role="status">Loading lap times…</p></section>;
  if (!pace.drivers.length) return <section className="space-y-4">{header}
    <p className="text-slate-400">Lap timing is unavailable for this race. Race Overview has the available classification and strategy records.</p>
  </section>;

  const drivers = selected.flatMap((id) => pace.drivers.filter((driver) => driver.driver_id === id));
  const baseline = drivers.find((driver) => driver.driver_id === reference) ?? drivers[0];
  const points = drivers.map((driver) => new Map(driver.laps.map((lap) => [lap.lap, lap])));
  const plottedDrivers = view === 'Pace delta' ? drivers.filter((driver) => driver !== baseline) : drivers;
  const baselineIndex = baseline ? drivers.indexOf(baseline) : -1;
  const lastLap = Math.max(pace.total_laps, ...drivers.map((driver) => driver.laps.at(-1)?.lap ?? 0));
  const chart = Array.from({ length: lastLap }, (_, index) => {
    const lap = index + 1;
    const row: Record<string, number | null> = { lap };
    const base = points[baselineIndex]?.get(lap);
    drivers.forEach((driver, driverIndex) => {
      const point = points[driverIndex].get(lap);
      const clean = point?.exclusion === null ? point.seconds : null;
      row[driver.driver_id] = view === 'Rolling average' ? (point?.rolling_seconds ?? null)
        : view === 'Pace delta'
          ? (clean !== null && base?.exclusion === null && base.seconds !== null ? clean - base.seconds : null)
          : clean;
    });
    return row;
  });
  const hasPoints = chart.some((row) => plottedDrivers.some((driver) => row[driver.driver_id] !== null));
  const timeline = drivers.flatMap((driver, driverIndex) => driver.stints.map((stint, index) => ({
    stint_id: `${driver.driver_id}-${stint.start_lap}`,
    driver_code: driver.code,
    team_color: COLORS[driverIndex],
    stint_number: index + 1,
    compound: stint.compound,
    start_lap: stint.start_lap,
    end_lap: stint.end_lap,
    total_laps: stint.end_lap - stint.start_lap + 1,
  })));

  return (
    <section className="space-y-6">
      {header}
      {!!pace.missing_classified_laps && (
        <p className="rounded-lg border border-amber-500/30 p-3 text-sm text-amber-ink">
          Lap records are missing for {pace.missing_classified_laps} completed driver laps. Missing laps appear as gaps.
        </p>
      )}
      <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4 sm:p-6">
        <fieldset>
          <legend className="mb-2 text-sm font-semibold">Compare up to four drivers</legend>
          <div className="flex flex-wrap gap-2">
            {pace.drivers.map((driver) => {
              const index = selected.indexOf(driver.driver_id);
              return <button key={driver.driver_id} type="button" aria-pressed={index >= 0}
                aria-label={driver.name} title={driver.name}
                disabled={index < 0 && selected.length >= COLORS.length}
                style={index >= 0 ? { color: dataColor(COLORS[index], 'label'), borderColor: COLORS[index] } : undefined}
                className="rounded border border-slate-600 px-2 py-1 font-mono text-sm disabled:opacity-40"
                onClick={() => setSelected((ids) => index >= 0
                  ? ids.filter((id) => id !== driver.driver_id) : [...ids, driver.driver_id])}>
                {driver.code}
              </button>;
            })}
          </div>
        </fieldset>
        <div className="flex flex-wrap items-center gap-3">
          {VIEWS.map((label) => <button key={label} type="button" aria-pressed={view === label}
            className={`rounded px-3 py-1 text-sm ${view === label ? 'bg-slate-700 text-ink' : 'text-slate-300'}`}
            onClick={() => setView(label)}>{label}</button>)}
          {view === 'Pace delta' && baseline && <label className="text-sm">Reference driver{' '}
            <select className="rounded border border-slate-600 bg-slate-950 p-1" value={baseline.driver_id}
              onChange={(event) => setReference(event.target.value)}>
              {drivers.map((driver) => <option key={driver.driver_id} value={driver.driver_id}>{driver.code}</option>)}
            </select>
          </label>}
        </div>
        <dl className="instrument-strip pace-summary" aria-label="Pace analysis coverage">
          <div><dt>Drivers selected</dt><dd>{drivers.length}</dd></div>
          <div><dt>Race laps</dt><dd>{lastLap || '\u2014'}</dd></div>
          <div><dt>Clean timed laps</dt><dd>{drivers.reduce((count, driver) => count + driver.laps.filter((lap) => lap.exclusion === null && lap.seconds != null).length, 0)}</dd></div>
        </dl>
        {hasPoints ? <div className="pace-chart w-full" role="region" aria-label={view}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chart} margin={{ left: 6, right: 14 }}>
              <CartesianGrid stroke="var(--divider)" vertical={false} />
              <XAxis dataKey="lap" stroke="var(--muted)" tickLine={false} label={{ value: 'Race lap', position: 'insideBottom', offset: -4 }} />
              <YAxis stroke="var(--muted)" tickLine={false} width={64}
                domain={view === 'Pace delta' ? ['auto', 'auto'] : ['dataMin - 1', 'dataMax + 1']}
                tickFormatter={(value: number) => view === 'Pace delta' ? `${value.toFixed(1)} s` : formatLap(value)} />
              <Tooltip labelFormatter={(lap) => `Lap ${lap}`}
                formatter={(value) => typeof value === 'number' ? (view === 'Pace delta' ? formatDelta(value) : formatLap(value)) : '—'}
                contentStyle={{ backgroundColor: 'var(--panel)', borderColor: 'var(--border)', color: 'var(--text)' }} />
              {view === 'Pace delta' && <ReferenceLine y={0} stroke="var(--muted)" />}
              {plottedDrivers.map((driver) => <Line key={driver.driver_id} dataKey={driver.driver_id} name={driver.code}
                stroke={dataColor(COLORS[drivers.indexOf(driver)])} strokeWidth={2} dot={{ r: 2 }} connectNulls={false} isAnimationActive={false} />)}
            </LineChart>
          </ResponsiveContainer>
        </div> : <p className="py-8 text-sm text-slate-400">No comparable laps for this selection.</p>}
        <p className="text-sm text-slate-400">
          {view === 'Pace delta' ? 'Driver minus reference on the same race lap. Positive values mean slower.' :
            view === 'Rolling average' ? 'Trailing five race laps, with at least three clean laps required.' :
            'Clean lap times. Opening laps, pit laps, invalid times and timing outliers are excluded.'}
        </p>
        {drivers.length > 0 && <details className="text-sm text-slate-300">
          <summary className="cursor-pointer">Excluded laps</summary>
          {drivers.map((driver) => {
            const excluded = driver.laps.filter((lap) => lap.exclusion);
            return <p className="mt-2" key={driver.driver_id}><strong>{driver.code}</strong>{' '}
              {excluded.length ? excluded.map((lap) => `L${lap.lap} ${lap.exclusion} (${formatLap(lap.seconds)})`).join(' · ') : 'No exclusions'}
            </p>;
          })}
        </details>}
      </div>
      {timeline.length > 0 && <StintTimeline stints={timeline} totalLaps={lastLap} />}
      {drivers.length > 0 && <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4 sm:p-6">
        <h2 className="text-lg font-bold">Stint strategy</h2>
        <div className="overflow-x-auto">
          <table className="w-full whitespace-nowrap text-left text-sm">
            <thead className="text-slate-400"><tr>{['Driver', 'Compound', 'Laps', 'Length', 'Pit-in laps', 'Clean laps', 'Average', 'Pace slope'].map(
              (label) => <th className="p-2" scope="col" key={label}>{label}</th>,
            )}</tr></thead>
            <tbody>
              {drivers.flatMap((driver) => driver.stints.map((stint) => (
                <tr key={`${driver.driver_id}-${stint.start_lap}`} className="border-t border-slate-800">
                  <th scope="row" className="p-2 font-mono">{driver.code}</th>
                  <td className="p-2"><TyreBadge compound={stint.compound} /></td>
                  <td className="p-2">{stint.start_lap}–{stint.end_lap}</td>
                  <td className="p-2">{stint.end_lap - stint.start_lap + 1}</td>
                  <td className="p-2">{stint.pit_in_laps.join(', ') || '—'}</td>
                  <td className="p-2">{stint.clean_laps}</td>
                  <td className="p-2">{formatLap(stint.average_seconds)}</td>
                  <td className="p-2">{stint.slope_seconds_per_lap === null ? '—' : `${formatDelta(stint.slope_seconds_per_lap)}/lap`}</td>
                </tr>
              )))}
              {!drivers.some((driver) => driver.stints.length) && <tr><td className="p-2 text-slate-400" colSpan={8}>No compound records for these drivers.</td></tr>}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-slate-400">Stints use observed tyre and pit records. Pace slope is an initial degradation estimate and includes fuel, traffic and track effects. At least five distinct clean tyre ages are required.</p>
      </div>}
    </section>
  );
}
