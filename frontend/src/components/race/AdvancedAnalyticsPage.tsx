import { PageHeader } from '../layout/PageHeader';
import { useEffect, useState } from 'react';
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { f1Api } from '../../lib/api';
import { formatLapTime } from '../../lib/telemetry';
import type { AdvancedRaceAnalytics, DriverBattle } from '../../types/f1';
import { TyreBadge } from '../f1/TyreBadge';

const CARD = 'space-y-4 rounded-xl border border-slate-800 bg-slate-900 p-4 sm:p-6';
const CONTROL = 'rounded border border-slate-600 bg-slate-950 px-2 py-1 text-sm';
const CELL = 'px-3 py-2 text-right font-mono';

function number(value: number | null | undefined, digits = 0, signed = false) {
  return value == null ? '—' : `${signed && value > 0 ? '+' : ''}${value.toFixed(digits)}`;
}

export function AdvancedAnalyticsPage({ raceId, raceName }: { raceId: string; raceName: string }) {
  const [data, setData] = useState<AdvancedRaceAnalytics | null>(null);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const [reference, setReference] = useState('');
  const [comparison, setComparison] = useState('');
  const [compound, setCompound] = useState('');
  const [onlyPair, setOnlyPair] = useState(true);
  const [battleResult, setBattleResult] = useState<{ pair: string; data: DriverBattle | null } | null>(null);
  const pair = `${reference}:${comparison}`;

  useEffect(() => {
    let active = true;
    f1Api.getAdvancedAnalytics(raceId).then((result) => {
      if (!active) return;
      setData(result);
      setReference(result.drivers[0]?.driver_id ?? '');
      setComparison(result.drivers[1]?.driver_id ?? '');
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [raceId, retry]);

  useEffect(() => {
    if (!reference || !comparison || reference === comparison) return;
    let active = true;
    f1Api.getDriverBattle(raceId, reference, comparison).then((result) => {
      if (active) setBattleResult({ pair, data: result });
    }).catch(() => { if (active) setBattleResult({ pair, data: null }); });
    return () => { active = false; };
  }, [raceId, reference, comparison, pair]);

  const result = battleResult?.pair === pair ? battleResult : null;
  const battle = result?.data;
  const activeDrivers = data?.drivers.filter((driver) => !onlyPair || [reference, comparison].includes(driver.driver_id)) ?? [];
  const stints = activeDrivers.flatMap((driver) => driver.stints.map((stint) => ({ ...stint, driver })));
  const compounds = [...new Set(stints.map((stint) => stint.compound))].sort();
  const extraEvents = !onlyPair && battle?.events.length
    ? (data?.events ?? []).filter((event) => event.driver_id != null && ![reference, comparison].includes(event.driver_id))
    : [];
  const events = [...(battle?.events.length ? battle.events : data?.events ?? []), ...extraEvents]
    .filter((event) => !onlyPair || event.driver_id == null || [reference, comparison].includes(event.driver_id)
      || event.type === 'lead_change')
    .sort((a, b) => (a.lap ?? Infinity) - (b.lap ?? Infinity));
  const gapByLap = new Map(battle?.rows.map((row) => [row.lap, row.gap]));
  const hasLapTiming = data?.drivers.some((driver) => driver.clean_laps > 0);

  return (
    <section className="space-y-6">
      <PageHeader title="Advanced Analytics" context={raceName}
        description="Explore driver consistency, battle gaps and race strategy from stored timing and classification." />
      {error && <div role="alert" className={CARD}>Analytics could not be loaded.{' '}
        <button type="button" className={CONTROL} onClick={() => { setError(false); setRetry((value) => value + 1); }}>Retry</button>
      </div>}
      {!error && !data && <p role="status">Loading race analytics…</p>}
      {data && (
        <>
          {!data.drivers.length && <p className={CARD}>No stored classifications or lap timing are available for this race.</p>}
          {!!data.drivers.length && <>
            {!hasLapTiming && <p className={CARD}>Clean lap timing is unavailable. Classification metrics remain available where recorded.</p>}
            {hasLapTiming && !!data.missing_classified_laps && <p className={CARD}>{data.missing_classified_laps} completed driver-laps are missing from the stored timing.</p>}
            <div className="flex flex-wrap items-center gap-4">
              {([[reference, setReference, 'Reference driver', comparison], [comparison, setComparison, 'Comparison driver', reference]] as const).map(
                ([value, select, label, other]) => <label key={label} className="flex items-center gap-2 text-sm">
                  {label}
                  <select className={CONTROL} value={value} onChange={(event) => select(event.target.value)}>
                    {!value && <option value="">Select driver</option>}
                    {data.drivers.map((driver) => <option key={driver.driver_id} value={driver.driver_id}
                      disabled={driver.driver_id === other}>{driver.code} — {driver.name}</option>)}
                  </select>
                </label>,
              )}
              <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={!onlyPair}
                onChange={(event) => setOnlyPair(!event.target.checked)} /> Show all drivers in tables</label>
            </div>
            <div className={CARD}>
              <h2 className="text-lg font-bold">Battle gaps and race events</h2>
              <p className="text-sm text-slate-400">Positive means the comparison driver crossed the same lap boundary later. Event changes show the observed gap before and after the event lap.</p>
              {!comparison ? <p>Select a second driver to see battle gaps.</p>
                : !result ? <p role="status">Loading shared-clock battle gaps…</p>
                  : battle?.reason || !battle ? <p className="text-slate-400">{battle?.reason ?? 'Battle timing could not be loaded.'}</p>
                    : <>
                      <p className="text-sm">{battle.samples} matched crossings · {battle.within_one_second} within 1 s · mean absolute gap {number(battle.mean_absolute_gap, 3)} s</p>
                      <div className="pace-chart w-full" role="region" aria-label="Battle gaps by lap">
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={battle.rows}>
                            <CartesianGrid stroke="var(--divider)" vertical={false} />
                            <XAxis dataKey="lap" type="number" domain={['dataMin', 'dataMax']} allowDecimals={false} />
                            <YAxis width={65} tickFormatter={(value: number) => `${value} s`} />
                            <Tooltip labelFormatter={(lap) => `Lap ${lap}`} formatter={(value) => [`${number(Number(value), 3, true)} s`, 'Crossing gap']}
                              contentStyle={{ backgroundColor: 'var(--panel)', borderColor: 'var(--border)', color: 'var(--text)' }} />
                            <ReferenceLine y={0} stroke="var(--muted)" />
                            <Line dataKey="gap" type="linear" stroke="var(--info)" dot={false} connectNulls={false} isAnimationActive={false} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </>}
              <details open className="text-sm"><summary className="cursor-pointer font-semibold">Recorded race events</summary>
                {events.length ? <div className="overflow-x-auto"><table className="w-full text-sm">
                  <thead><tr><th className={CELL}>Lap</th><th className="p-2 text-left">Event</th><th className={CELL}>Gap change (s)</th></tr></thead>
                  <tbody>{events.map((event, index) => {
                    const before = event.lap == null ? null : gapByLap.get(event.lap - 1);
                    const after = event.lap == null ? null : gapByLap.get(event.lap + 1);
                    return <tr key={index} className="border-t border-slate-800"><td className={CELL}>{event.lap ?? '—'}</td>
                      <td className="p-2">{event.label}</td><td className={CELL}>{number(before == null || after == null ? null : after - before, 3, true)}</td></tr>;
                  })}</tbody>
                </table></div> : <p className="p-2 text-slate-400">No recorded events for this selection.</p>}
              </details>
            </div>
            <div className={CARD}>
              <h2 className="text-lg font-bold">Pace and consistency</h2>
              <p className="text-sm text-slate-400">Matched pace is the median gap to at least three clean peer times on the same race lap. Consistency is the median absolute deviation of those gaps. Lower values are steadier.</p>
              <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
                <thead><tr>{['Driver', 'Clean laps', 'Matched laps', 'Median lap', 'Peer delta (s)', 'Consistency (s)'].map((label) => <th key={label} className={CELL}>{label}</th>)}</tr></thead>
                <tbody>{activeDrivers.map((driver) => <tr key={driver.driver_id} className="border-t border-slate-800">
                  <th scope="row" className={CELL}>{driver.code}</th>
                  <td className={CELL}>{driver.clean_laps}</td><td className={CELL}>{driver.matched_laps}</td>
                  <td className={CELL}>{driver.median_seconds == null ? '—' : formatLapTime(driver.median_seconds)}</td>
                  <td className={CELL}>{number(driver.peer_delta, 3, true)}</td><td className={CELL}>{number(driver.consistency, 3)}</td>
                </tr>)}</tbody>
              </table></div>
              <details className="text-sm text-slate-400"><summary className="cursor-pointer">Lap exclusions</summary>
                {activeDrivers.map((driver) => <p key={driver.driver_id} className="mt-2">{driver.code}{' · '}
                  {Object.entries(driver.excluded_laps).map(([reason, count]) => `${reason} ${count}`).join(' · ') || 'No exclusions recorded'}</p>)}
              </details>
            </div>

            <div className={CARD}>
              <h2 className="text-lg font-bold">Qualifying and position changes</h2>
              <p className="text-sm text-slate-400">Positive changes mean positions gained. Qualifying improvement compares with each driver's previous recorded qualifying result that season.</p>
              <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
                <thead><tr>{['Driver', 'Qualifying', 'Grid', 'Finish', 'Grid to finish', 'Qualifying to finish', 'Qualifying improvement'].map((label) => <th key={label} className={CELL}>{label}</th>)}</tr></thead>
                <tbody>{activeDrivers.map((driver) => <tr key={driver.driver_id} className="border-t border-slate-800">
                  <th scope="row" className={CELL}>{driver.code}</th>
                  {[driver.qualifying, driver.grid, driver.finish, driver.grid_gain, driver.qualifying_gain, driver.qualifying_improvement]
                    .map((value, index) => <td key={index} className={CELL}>{number(value, 0, index >= 3)}</td>)}
                </tr>)}</tbody>
              </table></div>
            </div>

            <div className={CARD}>
              <div className="flex flex-wrap justify-between gap-3">
                <h2 className="text-lg font-bold">Stint performance</h2>
                <label className="text-sm">Compound{' '}<select className={CONTROL}
                  value={compounds.includes(compound) ? compound : ''} onChange={(event) => setCompound(event.target.value)}>
                  <option value="">All compounds</option>{compounds.map((item) => <option key={item}>{item}</option>)}
                </select></label>
              </div>
              {stints.length ? <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
                <thead><tr>{['Driver', 'Compound', 'Laps', 'Clean laps', 'Mean clean lap', 'Tyre-age slope (s/lap)'].map((label) => <th key={label} className={CELL}>{label}</th>)}</tr></thead>
                <tbody>{stints.filter((stint) => !compounds.includes(compound) || stint.compound === compound).map((stint) => (
                  <tr key={`${stint.driver.driver_id}-${stint.start_lap}`} className="border-t border-slate-800">
                    <th scope="row" className={CELL}>{stint.driver.code}</th><td className={CELL}><TyreBadge compound={stint.compound} /></td>
                    <td className={CELL}>{stint.start_lap}–{stint.end_lap}</td><td className={CELL}>{stint.clean_laps}</td>
                    <td className={CELL}>{stint.average_seconds == null ? '—' : formatLapTime(stint.average_seconds)}</td>
                    <td className={CELL}>{number(stint.slope_seconds_per_lap, 3, true)}</td>
                  </tr>
                ))}</tbody>
              </table></div> : <p className="text-sm text-slate-400">No observed stints for this selection.</p>}
              <p className="text-sm text-slate-400">The slope needs five distinct clean tyre ages. Fuel, traffic and track conditions can also affect the slope.</p>
            </div>

            <div className={CARD}>
              <h2 className="text-lg font-bold">Strategy efficiency</h2>
              <p className="text-sm text-slate-400">A score of 50 represents peer pace with zero estimated pit-window loss. The score drops 10 points per additional second per assessed lap. It reflects the observed race and cannot isolate strategy from car pace or traffic.</p>
              <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
                <thead><tr>{['Driver', 'Score / 100', 'Estimated pit-window loss (s)', 'Matched pit laps', 'Coverage'].map((label) => <th key={label} className={CELL}>{label}</th>)}</tr></thead>
                <tbody>{activeDrivers.map((driver) => <tr key={driver.driver_id} className="border-t border-slate-800">
                  <th scope="row" className={CELL}>{driver.code}</th>
                  <td className={CELL}>{number(driver.strategy.score, 1)}</td><td className={CELL}>{number(driver.strategy.pit_loss, 3)}</td>
                  <td className={CELL}>{driver.strategy.matched_pit_laps}/{driver.strategy.pit_laps}</td>
                  <td className={CELL}>{driver.strategy.reason ?? `${driver.matched_laps} matched clean laps`}</td>
                </tr>)}</tbody>
              </table></div>
            </div>


          </>}
        </>
      )}
    </section>
  );
}
