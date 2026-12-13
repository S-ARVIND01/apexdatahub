import { useEffect, useState } from 'react';
import { f1Api } from '../../lib/api';
import type { RaceSummary } from '../../types/f1';
import { RaceTraceComparison } from './RaceTraceComparison';

const MODES = { driver: 'Driver vs driver', team: 'Team vs team', race: 'Race vs race', season: 'Season vs season' } as const;
type Mode = keyof typeof MODES;
type Entry = { id: string; name: string };
type Metric = [label: string, value: number | string | null | undefined];
type Summary = { title: string; metrics: Metric[]; race?: RaceSummary };
const CONTROL = 'rounded border border-slate-600 bg-slate-950 px-2 py-1 text-sm';

async function entries(mode: Mode, year: number): Promise<Entry[]> {
  if (mode === 'driver') return (await f1Api.getDrivers(year)).map(({ driver }) => ({ id: driver.driver_id, name: driver.full_name }));
  if (mode === 'team') return (await f1Api.getConstructors(year)).map(({ constructor }) => ({ id: constructor.constructor_id, name: constructor.name }));
  if (mode === 'race') return (await f1Api.getSeasonCalendar(year)).map((race) => ({ id: race.race_id, name: race.race_name }));
  return [{ id: String(year), name: String(year) }];
}

async function loadSummary(mode: Mode, year: number, entry: Entry): Promise<Summary> {
  const title = `${entry.name} · ${year}`;
  if (mode === 'driver' || mode === 'team') {
    const profile = mode === 'driver' ? await f1Api.getDriverProfile(entry.id, year) : await f1Api.getConstructorProfile(entry.id, year);
    const stats = profile.seasons.find((season) => season.season_year === year);
    if (!stats) return { title, metrics: [] };
    const metrics: Metric[] = [
      ['Race rounds', stats.races], ['Championship position', stats.championship_position],
      ['Championship points', stats.standings_points], ['Grand Prix points', stats.points],
      ['Grand Prix points per round', stats.races ? stats.points / stats.races : null],
      ['Wins', stats.wins], ['Podiums', stats.podiums], ['Qualifying P1s', stats.poles],
      ['Fastest laps', stats.fastest_laps], ['Unclassified entries', stats.dnfs],
    ];
    if ('driver' in profile) {
      const comparable = profile.races.filter((race) => race.grid_position > 0 && race.finish_position != null);
      metrics.push(['Grid/finish sample', comparable.length],
        ['Net grid-to-finish gain', comparable.length ? comparable.reduce((sum, race) => sum + race.positions_gained, 0) : null]);
    }
    return { title, metrics };
  }
  if (mode === 'race') {
    const overview = await f1Api.getRaceOverview(entry.id);
    const { race, results } = overview;
    return { title, race, metrics: [
      ['Circuit', race.circuit?.circuit_name], ['Completed race laps', race.laps_total],
      ['Stored result entries', results.length], ['Winner', race.winner?.full_name],
      ['Winning team', race.winning_team?.name], ['Qualifying P1', race.pole_driver?.full_name],
      ['Fastest lap driver', race.fastest_lap_driver?.full_name], ['Fastest lap time', race.fastest_lap_time],
      ['Unclassified entries', results.length ? results.filter((row) => row.finish_position == null).length : null],
    ] };
  }
  const [races, drivers, teams, coverage] = await Promise.all([
    f1Api.getSeasonCalendar(year), f1Api.getDriverStandings(year), f1Api.getConstructorStandings(year),
    f1Api.getRecords('driver', year, year),
  ]);
  const winners = new Set(races.flatMap((race) => race.winner ? [race.winner.driver_id] : []));
  return { title: String(year), metrics: [
    ['Grand Prix rounds', races.length], ['Rounds with stored race results', coverage.classified_races],
    ['Rounds with qualifying', coverage.qualifying_races],
    ['Distinct race winners', winners.size || null], ['Driver champion', drivers[0]?.driver.full_name],
    ['Driver champion points', drivers[0]?.points],
    ['Driver championship margin', drivers.length > 1 ? drivers[0].points - drivers[1].points : null],
    ['Constructor champion', teams[0]?.constructor.name], ['Constructor champion points', teams[0]?.points],
    ['Constructor championship margin', teams.length > 1 ? teams[0].points - teams[1].points : null],
  ] };
}

function ComparisonSide({ mode, side, years, initialYear, preferred, avoid, onSummary }:
  { mode: Mode; side: string; years: number[]; initialYear: number; preferred?: string; avoid?: string;
    onSummary: (summary: Summary | null) => void }) {
  const [year, setYear] = useState(initialYear);
  const [list, setList] = useState<{ year: number; data: Entry[] | null }>();
  const [id, setId] = useState('');
  const [status, setStatus] = useState<'loading' | 'error' | 'ready'>('loading');
  const [retry, setRetry] = useState(0);
  const current = list?.year === year ? list : undefined;
  const options = current?.data ?? [];
  const selected = options.find((entry) => entry.id === id);

  useEffect(() => {
    let active = true;
    entries(mode, year).then((data) => {
      if (!active) return;
      setList({ year, data });
      setId((previous) => data.find((entry) => entry.id === previous)?.id
        ?? data.find((entry) => entry.id === preferred)?.id
        ?? data.find((entry) => entry.id !== avoid)?.id ?? data[0]?.id ?? '');
    }).catch(() => { if (active) setList({ year, data: null }); });
    return () => { active = false; };
  }, [mode, year, preferred, avoid, retry]);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    loadSummary(mode, year, selected).then((summary) => {
      if (active) { onSummary(summary); setStatus('ready'); }
    }).catch(() => { if (active) { onSummary(null); setStatus('error'); } });
    return () => { active = false; };
  }, [mode, year, selected, onSummary, retry]);

  const reset = () => { onSummary(null); setStatus('loading'); };
  return <fieldset className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
    <legend className="px-2 font-semibold">{side}</legend>
    <div className="flex flex-wrap gap-3">
      <label className="text-sm">Season{' '}<select className={CONTROL} value={year} onChange={(event) => {
        const next = Number(event.target.value);
        if (next === year) return;
        reset();
        setYear(next);
      }}>
        {years.map((item) => <option key={item}>{item}</option>)}
      </select></label>
      {mode !== 'season' && <label className="text-sm capitalize">{mode}{' '}
        <select className={CONTROL} value={selected?.id ?? ''} disabled={!options.length} onChange={(event) => {
          if (event.target.value === id) return;
          reset();
          setId(event.target.value);
        }}>
          {!options.length && <option value="">No options</option>}
          {options.map((entry) => <option key={entry.id} value={entry.id}>{entry.name}</option>)}
        </select>
      </label>}
    </div>
    {(!current || (selected && status === 'loading')) && <p className="text-sm text-slate-400" role="status">Loading {side.toLowerCase()}…</p>}
    {current?.data?.length === 0 && <p className="text-sm text-slate-400">No selections in this season.</p>}
    {(current?.data === null || status === 'error') && <p className="text-sm text-negative" role="alert">Could not load this selection.{' '}
      <button className={CONTROL} type="button" onClick={() => { reset(); setRetry((value) => value + 1); }}>Retry</button></p>}
  </fieldset>;
}

const formatter = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

export function ComparisonPanel({ years, selectedYear, selectedRace }: { years: number[]; selectedYear: number; selectedRace: string }) {
  const [mode, setMode] = useState<Mode>('driver');
  const [left, setLeft] = useState<Summary | null>(null);
  const [right, setRight] = useState<Summary | null>(null);
  const year = years.includes(selectedYear) ? selectedYear : years[0];
  const otherYear = years.find((item) => item !== year) ?? year;
  const leftMetrics = new Map(left?.metrics);
  const rightMetrics = new Map(right?.metrics);
  const labels = [...new Set([...leftMetrics.keys(), ...rightMetrics.keys()])];
  const display = (value: Metric[1]) => typeof value === 'number' ? formatter.format(value) : value ?? '—';

  if (!years.length) return <p>No seasons are available to compare.</p>;
  return (
    <section className="space-y-5" aria-label="Compare results">
      <div className="flex flex-wrap gap-2">{Object.entries(MODES).map(([key, label]) => (
        <button key={key} type="button" aria-pressed={key === mode}
          className={`rounded border px-3 py-1.5 text-sm ${mode === key ? 'border-sky-400 text-info' : 'border-slate-700'}`}
          onClick={() => { if (mode !== key) { setMode(key as Mode); setLeft(null); setRight(null); } }}>{label}</button>
      ))}</div>
      <div className="grid gap-4 sm:grid-cols-2">
        <ComparisonSide key={`${mode}:left`} mode={mode} side="Reference" years={years}
          initialYear={year} preferred={mode === 'race' ? selectedRace : undefined} onSummary={setLeft} />
        <ComparisonSide key={`${mode}:right`} mode={mode} side="Comparison" years={years}
          avoid={mode === 'race' ? selectedRace : undefined}
          initialYear={mode === 'race' ? year : otherYear} onSummary={setRight} />
      </div>
      {left && right && (labels.length ? <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
        <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
          <thead><tr className="text-left text-slate-400">
            {['Metric', left.title, right.title, 'Difference (comparison − reference)'].map((label, index) => <th key={index} scope="col" className="p-2">{label}</th>)}
          </tr></thead>
          <tbody>{labels.map((label) => {
            const a = leftMetrics.get(label), b = rightMetrics.get(label);
            const delta = typeof a === 'number' && typeof b === 'number' ? b - a : null;
            return <tr key={label} className="border-t border-slate-800">
              <th scope="row" className="p-2 text-left">{label}</th><td className="p-2">{display(a)}</td>
              <td className="p-2">{display(b)}</td><td className="p-2 font-mono">{delta != null && delta > 0 ? '+' : ''}{display(delta)}</td>
            </tr>;
          })}</tbody>
        </table></div>
        <p className="text-sm text-slate-400">Grand Prix points exclude sprints. Championship totals include sprint points. Sample sizes appear with the metrics.</p>
      </div> : <p className="text-slate-400">No stored results for either selection.</p>)}
      {left?.race && right?.race && <RaceTraceComparison key={`${left.race.race_id}:${right.race.race_id}`} left={left.race} right={right.race} />}
    </section>
  );
}
