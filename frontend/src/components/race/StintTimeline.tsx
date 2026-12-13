import { useState } from 'react';
import type { PitStop, RaceStint } from '../../types/f1';
import { dataColor, TYRE_COMPOUNDS } from '../../lib/f1-theme';

type TimelineStint = Pick<RaceStint, 'stint_id' | 'driver_code' | 'stint_number' | 'compound' | 'start_lap' | 'end_lap' | 'total_laps'>
  & { team_color?: string };

interface Props {
  stints: TimelineStint[];
  totalLaps: number;
  pitStops?: PitStop[];
}

const compoundColours: Record<string, string> = {
  SOFT: '#ff595f', MEDIUM: '#f5c443', HARD: '#eef0f4', INTERMEDIATE: '#42cf77', WET: '#60a5fa',
};

export function StintTimeline({ stints, totalLaps, pitStops = [] }: Props) {
  const [detail, setDetail] = useState('');
  const drivers = new Map<string, TimelineStint[]>();
  for (const stint of stints) {
    const entries = drivers.get(stint.driver_code);
    if (entries) entries.push(stint);
    else drivers.set(stint.driver_code, [stint]);
  }
  const lapCount = Math.max(1, totalLaps, ...stints.map((stint) => stint.end_lap), ...pitStops.map((stop) => stop.lap));
  const lapTicks = [...new Set([1, ...Array.from({ length: Math.floor((lapCount - 1) / 10) }, (_, index) => (index + 1) * 10), lapCount])];

  return <section className="apex-panel">
    <header className="panel-heading">
      <div><h2>Tyre Strategy &amp; Stint Timeline</h2><p className="text-xs text-slate-400">Compound and stint length by race lap</p></div>
      <div className="flex flex-wrap gap-3 text-xs font-mono">
        {Object.entries(TYRE_COMPOUNDS).map(([key, meta]) =>
          <span key={key}><strong style={{ color: dataColor(compoundColours[key], 'label') }}>{meta.label}</strong> {meta.name}</span>,
        )}
        {pitStops.length > 0 && <span>◆ Pit stop</span>}
      </div>
    </header>
    <p className="strategy-detail" aria-live="polite">{detail || 'Focus or hover a stint or pit marker to inspect its lap details.'}</p>
    <div className="strategy-scroll" tabIndex={0} role="region" aria-label="Stints by lap">
      <div className="strategy-grid">
        <div className="strategy-row"><span>Lap</span><div className="strategy-axis">
          {lapTicks.map((lap) => <span key={lap} style={{ left: `${(lap - .5) / lapCount * 100}%` }}>{lap}</span>)}
        </div></div>
        {[...drivers].map(([code, entries]) =>
          <div className="strategy-row" key={code}>
            <strong><span className="strategy-team" style={{ background: entries[0]?.team_color }} />{code}</strong>
            <div className="strategy-track">
              {[...entries].sort((a, b) => a.start_lap - b.start_lap).map((stint) => {
                const compound = stint.compound.toUpperCase();
                const meta = TYRE_COMPOUNDS[compound];
                const label = `${code} · ${meta?.name ?? stint.compound} · Laps ${stint.start_lap}–${stint.end_lap} · ${stint.total_laps} laps`;
                return <button type="button" key={stint.stint_id} className="strategy-segment"
                  aria-label={label} onFocus={() => setDetail(label)} onPointerEnter={() => setDetail(label)} onClick={() => setDetail(label)}
                  style={{ left: `${(stint.start_lap - 1) / lapCount * 100}%`, width: `${stint.total_laps / lapCount * 100}%`, color: dataColor(compoundColours[compound] ?? 'var(--secondary)', 'label') }}>
                  <span>{meta?.label ?? '?'}</span><span>{stint.total_laps}L</span>
                </button>;
              })}
              {pitStops.filter((stop) => stop.driver_code === code).map((stop) => {
                const label = `${code} · Pit stop ${stop.stop_number} · Lap ${stop.lap}`;
                return <button type="button" className="strategy-pit" key={stop.pit_stop_id} aria-label={label}
                  onFocus={() => setDetail(label)} onPointerEnter={() => setDetail(label)} onClick={() => setDetail(label)}
                  style={{ left: `${(stop.lap - .5) / lapCount * 100}%` }}>◆</button>;
              })}
            </div>
          </div>,
        )}
      </div>
    </div>
  </section>;
}
