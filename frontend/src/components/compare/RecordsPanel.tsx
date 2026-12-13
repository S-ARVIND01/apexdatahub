import { useEffect, useState } from 'react';
import { f1Api } from '../../lib/api';
import type { RaceRecords } from '../../types/f1';

const METRICS = {
  wins: 'Wins', poles: 'Qualifying P1s', podiums: 'Podiums',
  fastest_laps: 'Fastest laps', positions_gained: 'Net grid-to-finish gain',
  best_grid_gain: 'Best single-result grid gain',
} as const;
type Metric = keyof typeof METRICS;

export function RecordsPanel() {
  const [entity, setEntity] = useState<'driver' | 'team'>('driver');
  const [start, setStart] = useState<number>();
  const [end, setEnd] = useState<number>();
  const [metric, setMetric] = useState<Metric>('wins');
  const [result, setResult] = useState<{ key: string; data: RaceRecords | null }>();
  const [retry, setRetry] = useState(0);
  const requestKey = `${entity}:${start}:${end}:${retry}`;
  const current = result?.key === requestKey ? result : undefined;
  const data = current?.data;
  const years = result?.data?.available_seasons ?? [];

  useEffect(() => {
    let active = true;
    f1Api.getRecords(entity, start, end).then((records) => {
      if (active) setResult({ key: requestKey, data: records });
    }).catch(() => { if (active) setResult({ key: requestKey, data: null }); });
    return () => { active = false; };
  }, [entity, start, end, requestKey]);

  const ranked = (data?.rows ?? []).filter((entry) => entry[metric] != null)
    .sort((a, b) => (b[metric] ?? 0) - (a[metric] ?? 0) || a.name.localeCompare(b.name));
  const ranks = new Map<number | null, number>();
  ranked.forEach((entry, index) => {
    if (!ranks.has(entry[metric])) ranks.set(entry[metric], index + 1);
  });
  const control = 'rounded border border-slate-600 bg-slate-950 px-2 py-1';

  return (
    <section className="space-y-4" aria-label="Historical records">
      <div className="flex flex-wrap gap-4 text-sm">
        <label>Rank <select className={control} value={entity} onChange={(event) => setEntity(event.target.value as typeof entity)}>
          <option value="driver">Drivers</option><option value="team">Teams</option>
        </select></label>
        <label>Record <select className={control} value={metric} onChange={(event) => setMetric(event.target.value as Metric)}>
          {Object.entries(METRICS).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select></label>
        <label>From season <select className={control} value={start ?? ''} onChange={(event) => {
          const value = event.target.value ? Number(event.target.value) : undefined;
          setStart(value);
          if (value != null && end != null && end < value) setEnd(value);
        }}>
          <option value="">Earliest</option>{years.map((year) => <option key={year}>{year}</option>)}
        </select></label>
        <label>Through season <select className={control} value={end ?? ''} onChange={(event) => setEnd(event.target.value ? Number(event.target.value) : undefined)}>
          <option value="">Latest</option>{years.filter((year) => start == null || year >= start).map((year) => <option key={year}>{year}</option>)}
        </select></label>
      </div>
      {!current && <p role="status">Loading records…</p>}
      {current && !data && <p role="alert">Could not load records. <button type="button" className={control} onClick={() => setRetry((value) => value + 1)}>Retry</button></p>}
      {data && <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
        <h2 className="text-lg font-bold">{METRICS[metric]} · {data.seasons.join(' / ') || 'No classified seasons'}</h2>
        <p className="text-sm text-slate-400">{data.classified_races} classified Grands Prix · {data.qualifying_races} with qualifying · {data.fastest_lap_races} with a fastest-lap result</p>
        {ranked.length ? <div className="overflow-x-auto"><table className="w-full whitespace-nowrap text-sm">
          <thead><tr className="text-left text-slate-400">
            {['Rank', entity === 'driver' ? 'Driver' : 'Team', METRICS[metric], entity === 'driver' ? 'Race entries' : 'Rounds', 'Grid/finish results'].map(
              (label) => <th key={label} scope="col" className="p-2">{label}</th>,
            )}
          </tr></thead>
          <tbody>{ranked.map((entry) => <tr key={entry.entity_id} className="border-t border-slate-800">
            <td className="p-2 font-mono">{ranks.get(entry[metric])}</td>
            <th scope="row" className="p-2 text-left">{entry.name}</th>
            <td className="p-2 font-mono text-ink">{entry[metric]}</td>
            <td className="p-2 font-mono text-slate-300">{entry.starts}</td>
            <td className="p-2 font-mono text-slate-300">{entry.comparable_finishes}</td>
          </tr>)}</tbody>
        </table></div> : <p className="text-sm text-slate-400">There are no comparable records in the selected range.</p>}
        <p className="text-sm text-slate-400">Ties share a rank. Grid gains use positive grid positions and classified finishes. Qualifying P1 is the qualifying result before grid penalties.</p>
      </div>}
    </section>
  );
}
