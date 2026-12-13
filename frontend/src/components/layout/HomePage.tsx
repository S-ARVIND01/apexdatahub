import { ArrowRight, Activity, BarChart3, Flag } from 'lucide-react';
import type { ReactNode } from 'react';
import type { ConstructorStanding, DriverStanding, RaceSummary } from '../../types/f1';
import type { Tab } from './Navbar';
import { CircuitSilhouette } from '../circuit/CircuitSilhouette';

interface Props {
  selectors: ReactNode;
  race?: RaceSummary;
  races: RaceSummary[];
  year: number;
  drivers: DriverStanding[];
  constructors: ConstructorStanding[];
  onNavigate: (tab: Tab) => void;
  onSelectRace: (id: string) => void;
}

export function HomePage({ selectors, race, races, year, drivers, constructors, onNavigate, onSelectRace }: Props) {
  const selectedIndex = races.findIndex(({ race_id }) => race_id === race?.race_id);
  const calendar = races.slice(Math.max(0, selectedIndex - 1), Math.max(0, selectedIndex - 1) + 4);

  return <div className="home-workspace">
    <section className="home-hero" aria-labelledby="home-title">
      <div className="hero-art"><CircuitSilhouette circuitId={race?.circuit?.circuit_id} /></div>
      <div className="hero-copy">
        <p className="technical-label"><span className="red-rule" /> Precision Motorsport Intelligence</p>
        <h1 id="home-title">Explore Formula 1<br />race history</h1>
        <p>From the starting grid to the final lap. Explore race results, tyre strategy and the telemetry behind every available lap.</p>
        {selectors}
        <div className="hero-actions">
          {race && <button className="apex-primary" type="button" onClick={() => onNavigate('overview')}>Open {race.race_name}<ArrowRight size={17} /></button>}
          <button className="apex-secondary" type="button" onClick={() => onNavigate('calendar')}>Browse {year} calendar</button>
        </div>
      </div>
      {race?.circuit && <div className="hero-caption">
        <span className="technical-label">Selected circuit</span>
        <strong>{race.circuit.circuit_name}</strong>
        <span>{[race.circuit.city, race.circuit.country].filter(Boolean).join(', ')}</span>
      </div>}
    </section>

    <section aria-labelledby="workspaces-title">
      <h2 className="section-title" id="workspaces-title">Race workspaces</h2>
      <div className="home-shortcuts">
        {([
          ['telemetry', 'Lap Telemetry', 'Compare race laps channel by channel.', Activity],
          ['pace', 'Race Pace', 'Investigate lap times and tyre stints.', Flag],
          ['compare', 'Compare & Records', 'Explore head-to-head performance and records.', BarChart3],
        ] as const).map(([tab, label, description, Icon]) =>
          <button type="button" key={tab} onClick={() => onNavigate(tab)}>
            <Icon size={19} aria-hidden="true" />
            <span><strong>{label}</strong><small>{description}</small></span>
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        )}
      </div>
    </section>

    <div className="home-data">
      <section className="apex-panel" aria-labelledby="home-calendar-title">
        <header className="panel-heading"><div><p className="technical-label">{year} season</p><h2 id="home-calendar-title">Race calendar</h2></div>
          <button type="button" className="apex-text-action" onClick={() => onNavigate('calendar')}>Full calendar <ArrowRight size={15} /></button>
        </header>
        {calendar.length ? <ol className="calendar-preview">{calendar.map((entry) =>
          <li key={entry.race_id}><button type="button" onClick={() => onSelectRace(entry.race_id)} aria-current={race?.race_id === entry.race_id ? 'true' : undefined}>
            <span className="round-number">R{String(entry.round_number).padStart(2, '0')}</span>
            <span><strong>{entry.race_name}</strong><small>{entry.circuit?.circuit_name}</small></span>
            <time dateTime={entry.race_date}>{entry.race_date}</time>
          </button></li>,
        )}</ol> : <p className="panel-empty">No rounds are available for this season.</p>}
      </section>
      <section className="apex-panel" aria-labelledby="home-standings-title">
        <header className="panel-heading"><div><p className="technical-label">{year} season</p><h2 id="home-standings-title">Championship</h2></div>
          <button type="button" className="apex-text-action" onClick={() => onNavigate('standings')}>Standings <ArrowRight size={15} /></button>
        </header>
        <div className="home-standings">
          <h3>Drivers</h3>
          {drivers.length ? <ol>{drivers.slice(0, 3).map((row) => <li key={row.id}>
            <span>{row.position}</span><strong>{row.driver.full_name}</strong><span>{row.points} pts</span>
          </li>)}</ol> : <p className="text-sm text-slate-400">Driver standings unavailable.</p>}
          <h3>Constructors</h3>
          {constructors.length ? <ol>{constructors.slice(0, 3).map((row) => <li key={row.id}>
            <span>{row.position}</span><strong>{row.constructor.name}</strong><span>{row.points} pts</span>
          </li>)}</ol> : <p className="text-sm text-slate-400">Constructor standings unavailable.</p>}
        </div>
      </section>
    </div>
  </div>;
}
