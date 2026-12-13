import { useEffect, useState } from 'react';
import type { LapChart, RaceOverview, TelemetryStatus, TyreUsage } from '../../types/f1';
import { f1Api } from '../../lib/api';
import { PodiumHero } from './PodiumHero';
import { ClassificationTable } from './ClassificationTable';
import { GridToFinishChart } from './GridToFinishChart';
import { StintTimeline } from './StintTimeline';
import { PitStopSummary } from './PitStopSummary';
import { WeatherWidget } from './WeatherWidget';
import { LapPositionChart } from './LapPositionChart';
import { DriverComparisonPanel } from './DriverComparisonPanel';
import { TyreUsageChart } from './TyreUsageChart';
import { MapPin } from 'lucide-react';
import { CircuitSilhouette } from '../circuit/CircuitSilhouette';

const countryCodes: Record<string, string> = {
  Argentina: 'AR', Australia: 'AU', Austria: 'AT', Azerbaijan: 'AZ', Bahrain: 'BH', Belgium: 'BE',
  Brazil: 'BR', Canada: 'CA', China: 'CN', France: 'FR', Germany: 'DE', Hungary: 'HU', India: 'IN',
  Italy: 'IT', Japan: 'JP', Korea: 'KR', Malaysia: 'MY', Mexico: 'MX', Monaco: 'MC', Morocco: 'MA',
  Netherlands: 'NL', Portugal: 'PT', Qatar: 'QA', Russia: 'RU', 'Saudi Arabia': 'SA', Singapore: 'SG',
  'South Africa': 'ZA', Spain: 'ES', Sweden: 'SE', Switzerland: 'CH', Turkey: 'TR', UAE: 'AE',
  UK: 'GB', USA: 'US', 'United Kingdom': 'GB', 'United States': 'US',
};

interface Props {
  data: RaceOverview;
  lapChart?: LapChart | null;
  tyreUsage?: TyreUsage | null;
  onOpenDriver?: (driverId: string) => void;
  onOpenTeam?: (teamId: string) => void;
  onOpenPace: () => void;
  onOpenAnalytics: () => void;
}

export const RaceOverviewPage = ({ data, lapChart, tyreUsage, onOpenDriver, onOpenTeam, onOpenPace, onOpenAnalytics }: Props) => {

  const { race, podium, results, stints, pit_stops, weather } = data;
  const code = countryCodes[race.circuit?.country];
  const flag = code ? String.fromCodePoint(...Array.from(code, (letter) => letter.charCodeAt(0) + 127397)) : '';
  const [coverage, setCoverage] = useState<TelemetryStatus | null>(null);

  useEffect(() => {
    let cancelled = false;
    f1Api.getTelemetryStatus(race.race_id).then((status) => {
      if (!cancelled) setCoverage(status);
    }).catch(() => {
      if (!cancelled) setCoverage(null);
    });
    return () => { cancelled = true; };
  }, [race.race_id]);

  const coverageMessage = coverage?.race_id === race.race_id ? coverage.message : null;

  return (
    <div className="space-y-8">
      <header className="race-identity">
        <div className="race-art"><CircuitSilhouette circuitId={race.circuit?.circuit_id} /></div>
        <p className="technical-label"><span className="red-rule" /> {race.season_year} season · Round {race.round_number} · <time dateTime={race.race_date}>{race.race_date}</time></p>
        <h1>{race.race_name}</h1>
        {race.circuit && <p className="flex flex-wrap items-center gap-2 text-slate-400">
          {flag ? <span className="country-flag" aria-hidden="true">{flag}</span> : <MapPin size={16} aria-hidden="true" />}
          <strong className="text-slate-200">{race.circuit.circuit_name}</strong>
          <span>{[race.circuit.city, race.circuit.country].filter(Boolean).join(', ')}</span>
        </p>}
        <dl className="race-facts">
          <div><dt>Race laps</dt><dd>{race.laps_total > 0 ? race.laps_total : '—'}</dd></div>
          <div><dt>Track length</dt><dd>{race.circuit?.length_km ? `${race.circuit.length_km} km` : '—'}</dd></div>
          <div><dt>Race fastest lap</dt><dd className="text-fastest">{race.fastest_lap_time || '—'}</dd>
            {race.fastest_lap_driver && <small>{race.fastest_lap_driver.full_name}</small>}</div>
          {race.circuit?.lap_record_time && <div><dt>Lap record</dt><dd>{race.circuit.lap_record_time}</dd>
            <small>{race.circuit.lap_record_driver} {race.circuit.lap_record_year}</small></div>}
        </dl>
      </header>

      <div className="flex flex-wrap items-center gap-3">
        <button type="button" onClick={onOpenPace} className="rounded-lg border border-slate-600 px-4 py-2 text-sm font-semibold hover:bg-slate-800">
          Open Race Pace &amp; Strategy
        </button>
        <button type="button" onClick={onOpenAnalytics} className="rounded-lg border border-slate-600 px-4 py-2 text-sm font-semibold hover:bg-slate-800">
          Open Advanced Analytics
        </button>
        {coverageMessage && <p className="text-sm text-slate-400">{coverageMessage}</p>}
      </div>
      <WeatherWidget weather={weather} weatherSummary={race.weather_summary} />

      {podium.length > 0 && <div>
        <h2 className="section-title">
          Podium Finishers
        </h2>
        <PodiumHero podium={podium} />
      </div>}

      {results.length > 0 ? <div className="grid grid-cols-1 2xl:grid-cols-[minmax(0,7fr)_minmax(0,4fr)] gap-4">
        <div className="min-w-0">
          <ClassificationTable results={results} stints={stints} onOpenDriver={onOpenDriver} onOpenTeam={onOpenTeam} />
        </div>
        <div className="min-w-0">
          <GridToFinishChart results={results} />
        </div>
      </div> : <p className="rounded-xl border border-slate-800 p-4 text-slate-400">
        {race.status === 'CANCELLED' ? 'This race was cancelled.' : race.status === 'SCHEDULED' ? 'This race is scheduled. Results will appear after import.' : 'Race results are pending import.'}
      </p>}

      {lapChart && lapChart.entries.length > 0 && (
        <LapPositionChart lapChart={lapChart} />
      )}

      {stints.length > 0 && (
        <StintTimeline stints={stints} totalLaps={race.laps_total} pitStops={pit_stops} />
      )}

      {tyreUsage && tyreUsage.compounds.length > 0 && (
        <TyreUsageChart tyreUsage={tyreUsage} />
      )}

      {pit_stops.length > 0 && (
        <PitStopSummary pitStops={pit_stops} />
      )}

      {results.length >= 2 && (
        <DriverComparisonPanel raceId={race.race_id} results={results} />
      )}
    </div>
  );
};

