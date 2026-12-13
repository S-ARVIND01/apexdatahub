/**
 * useF1Data — custom hook that owns all remote data fetching for the app.
 *
 * Responsibilities:
 *   - Fetching seasons, race calendar, race overview, and standings
 *   - Managing loading and error state
 *   - Exposing handler functions for season and race selection
 *
 * App.tsx becomes a thin shell that renders UI; this hook handles the "what
 * to show" decision by owning state.
 */
import { useState, useEffect } from 'react';
import { f1Api } from '../lib/api';
import type {
  ConstructorStanding,
  DriverStanding,
  LapChart,
  PointsProgression,
  RaceOverview,
  RaceSummary,
  Season,
  TyreUsage,
} from '../types/f1';

export interface F1DataState {
  seasons: Season[];
  selectedSeason: number;
  races: RaceSummary[];
  selectedRaceId: string;
  raceOverview: RaceOverview | null;
  driverStandings: DriverStanding[];
  constructorStandings: ConstructorStanding[];
  lapChart: LapChart | null;
  tyreUsage: TyreUsage | null;
  pointsProgression: PointsProgression | null;
  loading: boolean;
  error: string | null;
  handleSelectSeason: (year: number) => Promise<void>;
  handleSelectRace: (raceId: string) => Promise<void>;
}

export function useF1Data(): F1DataState {
  const [seasons, setSeasons] = useState<Season[]>([]);
  const [selectedSeason, setSelectedSeason] = useState<number>(2024);
  const [races, setRaces] = useState<RaceSummary[]>([]);
  const [selectedRaceId, setSelectedRaceId] = useState<string>('');
  const [raceOverview, setRaceOverview] = useState<RaceOverview | null>(null);
  const [driverStandings, setDriverStandings] = useState<DriverStanding[]>([]);
  const [constructorStandings, setConstructorStandings] = useState<ConstructorStanding[]>([]);
  const [lapChart, setLapChart] = useState<LapChart | null>(null);
  const [tyreUsage, setTyreUsage] = useState<TyreUsage | null>(null);
  const [pointsProgression, setPointsProgression] = useState<PointsProgression | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);


  // Initial data load on mount
  useEffect(() => {
    async function init() {
      try {
        setLoading(true);
        setError(null);

        const seasonsData = await f1Api.getSeasons();
        setSeasons(seasonsData);

        const newestSeason = seasonsData[0]?.year;
        if (newestSeason == null) return;

        let defaultYear = newestSeason;
        let calendarData: RaceSummary[] = [];
        let initialRaceId = '';
        for (const { year } of seasonsData) {
          const calendar = await f1Api.getSeasonCalendar(year);
          if (year === newestSeason || (!calendarData.length && calendar.length)) {
            defaultYear = year;
            calendarData = calendar;
          }

          const latestCompleted = calendar
            .filter((race) => race.status === 'COMPLETED')
            .reduce<RaceSummary | undefined>((latest, race) =>
              !latest || race.race_date > latest.race_date
                || (race.race_date === latest.race_date && race.round_number > latest.round_number)
                ? race : latest, undefined);
          if (latestCompleted) {
            defaultYear = year;
            calendarData = calendar;
            initialRaceId = latestCompleted.race_id;
            break;
          }
        }

        initialRaceId ||= calendarData.find((race) => race.status !== 'CANCELLED')?.race_id ?? '';
        setSelectedSeason(defaultYear);
        setRaces(calendarData);
        setSelectedRaceId(initialRaceId);

        const [overviewData, dStandings, cStandings, lChart, tUsage, pProgression] = await Promise.all([
          initialRaceId ? f1Api.getRaceOverview(initialRaceId) : Promise.resolve(null),
          f1Api.getDriverStandings(defaultYear),
          f1Api.getConstructorStandings(defaultYear),
          initialRaceId ? f1Api.getLapChart(initialRaceId).catch(() => null) : Promise.resolve(null),
          initialRaceId ? f1Api.getTyreUsage(initialRaceId).catch(() => null) : Promise.resolve(null),
          f1Api.getPointsProgression(defaultYear).catch(() => null),
        ]);

        setRaceOverview(overviewData);
        setDriverStandings(dStandings);
        setConstructorStandings(cStandings);
        setLapChart(lChart);
        setTyreUsage(tUsage);
        setPointsProgression(pProgression);
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Failed to connect to ApexDataHub backend API.';
        console.error('Failed to load F1 data:', err);
        setError(message);
      } finally {
        setLoading(false);
      }
    }

    init();
  }, []);

  async function handleSelectSeason(year: number) {
    setSelectedSeason(year);
    try {
      setLoading(true);
      setError(null);

      const calendarData = await f1Api.getSeasonCalendar(year);
      setRaces(calendarData);

      const newRaceId = calendarData[0]?.race_id ?? '';
      setSelectedRaceId(newRaceId);

      const [overviewData, dStandings, cStandings, lChart, tUsage, pProgression] = await Promise.all([
        newRaceId ? f1Api.getRaceOverview(newRaceId).catch(() => null) : Promise.resolve(null),
        f1Api.getDriverStandings(year).catch(() => []),
        f1Api.getConstructorStandings(year).catch(() => []),
        newRaceId ? f1Api.getLapChart(newRaceId).catch(() => null) : Promise.resolve(null),
        newRaceId ? f1Api.getTyreUsage(newRaceId).catch(() => null) : Promise.resolve(null),
        f1Api.getPointsProgression(year).catch(() => null),
      ]);

      setRaceOverview(overviewData);
      setDriverStandings(dStandings);
      setConstructorStandings(cStandings);
      setLapChart(lChart);
      setTyreUsage(tUsage);
      setPointsProgression(pProgression);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Season load failed.';
      console.error('Season switch error:', err);
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  async function handleSelectRace(raceId: string) {
    setSelectedRaceId(raceId);
    try {
      setLoading(true);
      setError(null);
      const [overviewData, lChart, tUsage] = await Promise.all([
        f1Api.getRaceOverview(raceId),
        f1Api.getLapChart(raceId).catch(() => null),
        f1Api.getTyreUsage(raceId).catch(() => null),
      ]);
      setRaceOverview(overviewData);
      setLapChart(lChart);
      setTyreUsage(tUsage);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Race load failed.';
      console.error('Race switch error:', err);
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  return {
    seasons,
    selectedSeason,
    races,
    selectedRaceId,
    raceOverview,
    driverStandings,
    constructorStandings,
    lapChart,
    tyreUsage,
    pointsProgression,
    loading,
    error,
    handleSelectSeason,
    handleSelectRace,
  };
}

