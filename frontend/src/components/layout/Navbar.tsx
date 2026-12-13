import { useRef, useState } from 'react';
import { Activity, BarChart3, Calendar, ChevronRight, Flag, Gauge, GitCompare, House, MapPin, Menu, MonitorPlay, PanelLeftClose, PanelLeftOpen, Shield, Trophy, Users, X } from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';
import type { RaceSummary, Season } from '../../types/f1';

const groups = [
  { name: 'Discover', items: [['home', 'Home', House], ['calendar', 'Race Calendar', Calendar]] },
  { name: 'Race Intelligence', items: [['overview', 'Race Overview', Flag], ['pace', 'Race Pace', Gauge], ['analytics', 'Advanced Analytics', BarChart3], ['compare', 'Compare & Records', GitCompare]] },
  { name: 'Engineering', items: [['telemetry', 'Telemetry', Activity], ['circuit', 'Circuit', MapPin], ['replay', 'Replay', MonitorPlay]] },
  { name: 'Championship', items: [['standings', 'Standings', Trophy], ['drivers', 'Drivers', Users], ['teams', 'Teams', Shield]] },
] as const;

export type Tab = typeof groups[number]['items'][number][0];

interface ContextProps {
  seasons: Season[];
  selectedSeason: number;
  onSelectSeason: (year: number) => void;
  races: RaceSummary[];
  selectedRaceId: string;
  onSelectRace: (raceId: string) => void;
  loading: boolean;
}

interface Props extends ContextProps {
  activeTab: Tab;
  setActiveTab: (tab: Tab) => void;
}

export function ContextSelectors({ seasons, selectedSeason, onSelectSeason, races, selectedRaceId, onSelectRace, loading }: ContextProps) {
  return (
    <div className="context-selectors">
      <label>
        <span>Season</span>
        <select value={seasons.length ? selectedSeason : ''} disabled={loading || !seasons.length}
          onChange={(event) => onSelectSeason(Number(event.target.value))}>
          {!seasons.length && <option value="">—</option>}
          {seasons.map(({ year }) => <option key={year} value={year}>{year}</option>)}
        </select>
      </label>
      <label>
        <span>Grand Prix</span>
        <select value={races.length ? selectedRaceId : ''} disabled={loading || !races.length}
          onChange={(event) => onSelectRace(event.target.value)}>
          {!races.length && <option value="">No races</option>}
          {races.map((race) => <option key={race.race_id} value={race.race_id}>
            R{race.round_number} · {race.race_name}
          </option>)}
        </select>
      </label>
    </div>
  );
}

export function Navbar({ activeTab, setActiveTab, ...context }: Props) {
  const [collapsed, setCollapsed] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const activeGroup = groups.find((group) => group.items.some(([id]) => id === activeTab));
  const pageLabel = activeGroup?.items.find(([id]) => id === activeTab)?.[1];
  const race = context.races.find((entry) => entry.race_id === context.selectedRaceId);

  function navigate(tab: Tab) {
    drawer.current?.close();
    setActiveTab(tab);
  }

  const wordmark = <><span className="apex-mark" aria-hidden="true">A</span><span className="wordmark-text">Apex<span>Data</span>Hub</span></>;

  function links() {
    return <nav className="apex-navigation" aria-label="Primary navigation">
      {groups.map(({ name, items }) => (
        <div className="nav-group" key={name} role="group" aria-label={name}>
          <p className="nav-group-label">{name}</p>
          {items.map(([id, label, Icon]) => (
            <button key={id} type="button" aria-current={activeTab === id ? 'page' : undefined}
              aria-label={label} title={collapsed ? label : undefined} onClick={() => navigate(id)}>
              <Icon size={17} aria-hidden="true" /><span>{label}</span>
            </button>
          ))}
        </div>
      ))}
    </nav>;
  }

  return (
    <>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <aside className="apex-sidebar" data-collapsed={collapsed}>
        <button className="apex-wordmark" type="button" onClick={() => navigate('home')} aria-label="ApexDataHub home">{wordmark}</button>
        {links()}
        <button className="sidebar-toggle" type="button" onClick={() => setCollapsed(!collapsed)}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
          {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}<span>Collapse sidebar</span>
        </button>
      </aside>
      <header className="apex-context">
        <div className="context-location">
          <button className="mobile-menu" type="button" onClick={() => drawer.current?.showModal()}
            aria-label="Open navigation"><Menu size={20} /></button>
          <span className="context-group">{activeGroup?.name}</span>
          <ChevronRight className="context-chevron" size={13} aria-hidden="true" />
          <span className="context-page">{pageLabel}</span>
        </div>
        {activeTab !== 'home' && <ContextSelectors {...context} onSelectRace={(raceId) => {
          context.onSelectRace(raceId);
          if (activeTab === 'standings' || activeTab === 'calendar' || activeTab === 'drivers' || activeTab === 'teams') {
            setActiveTab('overview');
          }
        }} />}
        <span className="context-status" role="status">
          {context.loading ? 'Retrieving data' : race?.status === 'COMPLETED' ? 'Historical session' : race?.status ? race.status.toLowerCase().replaceAll('_', ' ') : 'Race archive'}
        </span>
        <ThemeToggle />
      </header>
      <dialog ref={drawer} className="apex-drawer" aria-label="Navigation"
        onClick={(event) => { if (event.target === event.currentTarget) drawer.current?.close(); }}>
        <div className="drawer-inner">
          <div className="drawer-heading">
            <span className="apex-wordmark">{wordmark}</span>
            <button type="button" aria-label="Close navigation" onClick={() => drawer.current?.close()}><X size={20} /></button>
          </div>
          {links()}
        </div>
      </dialog>
    </>
  );
}
