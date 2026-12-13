import { ArrowRight } from 'lucide-react';
import type { RaceSummary } from '../../types/f1';
import { getTeamColor } from '../../lib/f1-theme';
import { PageHeader } from '../layout/PageHeader';

interface Props {
  races: RaceSummary[];
  selectedRaceId: string;
  onSelectRace: (raceId: string) => void;
}

export function CalendarView({ races, selectedRaceId, onSelectRace }: Props) {
  return <div className="space-y-5">
    <PageHeader title="Race Calendar" context={races[0]?.season_year}
      description={`${races.filter((race) => race.status !== 'CANCELLED').length} championship rounds`} />
    <section className="apex-panel" aria-label="Grand Prix schedule">
      {races.length ? <ol className="season-schedule">
        {races.map((race) => (
          <li key={race.race_id}>
            <button type="button" className="schedule-entry" onClick={() => onSelectRace(race.race_id)}
              aria-current={race.race_id === selectedRaceId ? 'true' : undefined}>
              <span className="round-number">R{String(race.round_number).padStart(2, '0')}</span>
              <span><strong>{race.race_name}</strong><small>{[race.circuit?.circuit_name, race.circuit?.country].filter(Boolean).join(' · ')}</small></span>
              <time dateTime={race.race_date}>{race.race_date}</time>
              <span className="schedule-result">{race.winner ? <>
                <strong><span className="schedule-team" style={{ background: getTeamColor(race.winning_team?.constructor_id) }} />{race.winner.full_name}</strong>
                <small>{race.pole_driver ? `Pole · ${race.pole_driver.full_name} ${race.pole_lap_time ?? ''}` : 'Race winner'}</small>
              </> : <small>{race.status === 'CANCELLED' ? 'Cancelled' : race.status === 'SCHEDULED' ? 'Scheduled' : 'Results pending'}</small>}</span>
              <ArrowRight size={15} aria-hidden="true" />
            </button>
          </li>
        ))}
      </ol> : <p className="panel-empty">No Grand Prix entries are available for this season.</p>}
    </section>
  </div>;
}
