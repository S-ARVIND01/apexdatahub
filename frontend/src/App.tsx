import { lazy, Suspense, useState } from 'react';
import { useF1Data } from './hooks/useF1Data';
import { ContextSelectors, Navbar, type Tab } from './components/layout/Navbar';
import { HomePage } from './components/layout/HomePage';
import { SeasonRefreshStatus } from './components/layout/SeasonRefreshStatus';
import { AlertCircle, RefreshCw } from 'lucide-react';

const RaceOverviewPage = lazy(() => import('./components/race/RaceOverviewPage').then((module) => ({ default: module.RaceOverviewPage })));
const RacePacePage = lazy(() => import('./components/race/RacePacePage').then((module) => ({ default: module.RacePacePage })));
const AdvancedAnalyticsPage = lazy(() => import('./components/race/AdvancedAnalyticsPage').then((module) => ({ default: module.AdvancedAnalyticsPage })));
const CompareRecordsPage = lazy(() => import('./components/compare/CompareRecordsPage').then((module) => ({ default: module.CompareRecordsPage })));
const ChampionshipView = lazy(() => import('./components/standings/ChampionshipView').then((module) => ({ default: module.ChampionshipView })));
const CalendarView = lazy(() => import('./components/calendar/CalendarView').then((module) => ({ default: module.CalendarView })));
const TelemetryPage = lazy(() => import('./components/telemetry/TelemetryPage').then((module) => ({ default: module.TelemetryPage })));
const CircuitPage = lazy(() => import('./components/circuit/CircuitPage').then((module) => ({ default: module.CircuitPage })));
const ReplayPage = lazy(() => import('./components/replay/ReplayPage').then((module) => ({ default: module.ReplayPage })));
const DriversPage = lazy(() => import('./components/profiles/ProfilesHub').then((module) => ({ default: module.DriversPage })));
const TeamsPage = lazy(() => import('./components/profiles/ProfilesHub').then((module) => ({ default: module.TeamsPage })));

function WorkspaceSkeleton({ message }: { message: string }) {
  return <div className="apex-skeleton" role="status">
    <p>{message}</p><span aria-hidden="true" /><span aria-hidden="true" />
  </div>;
}

export function App() {
  const [activeTab, setActiveTab] = useState<Tab>('home');
  const [driverFocus, setDriverFocus] = useState<string | null>(null);
  const [teamFocus, setTeamFocus] = useState<string | null>(null);
  const {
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
  } = useF1Data();

  /** Phase 7 - open a driver / team profile from anywhere in the app. */
  const openDriver = (driverId: string) => {
    setDriverFocus(driverId);
    setActiveTab('drivers');
  };

  const openTeam = (teamId: string) => {
    setTeamFocus(teamId);
    setActiveTab('teams');
  };

  const selectedRace = races.find(({ race_id }) => race_id === selectedRaceId);
  const overview = raceOverview?.race.race_id === selectedRaceId ? raceOverview : null;
  const context = { seasons, selectedSeason, races, selectedRaceId, loading,
    onSelectSeason: handleSelectSeason, onSelectRace: handleSelectRace };
  const raceViewWithoutData = activeTab === 'overview' ? !overview
    : ['pace', 'analytics', 'telemetry'].includes(activeTab) && !selectedRaceId;

  return (
    <div className="apex-app">
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} {...context} />
      <main id="main-content" className="apex-main" tabIndex={-1}>
        {error && (
          <div role="alert" className="mb-6 bg-rose-500/10 border border-rose-500/30 rounded-xl p-4 flex items-center justify-between text-negative">
            <div className="flex items-center gap-3">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <div className="text-sm">
                <span className="font-bold">Error loading data: </span>
                {error}
              </div>
            </div>
            <button
              onClick={() => handleSelectSeason(selectedSeason)}
              className="flex items-center gap-1.5 px-3 py-1 bg-rose-500/20 hover:bg-rose-500/30 rounded-md text-xs font-mono font-bold transition"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Retry
            </button>
          </div>
        )}

        {activeTab === 'home' && <HomePage selectors={<ContextSelectors {...context} />}
          race={selectedRace} races={races} year={selectedSeason} drivers={driverStandings}
          constructors={constructorStandings} onNavigate={setActiveTab} onSelectRace={(raceId) => {
            if (raceId !== selectedRaceId) handleSelectRace(raceId);
            setActiveTab('overview');
          }} />}
        {loading && activeTab !== 'home' && <WorkspaceSkeleton message="Retrieving race data…" />}
        {!loading && raceViewWithoutData && <p className="apex-panel panel-empty">
          {selectedRaceId ? 'Results are unavailable for the selected Grand Prix.' : 'Choose a season and Grand Prix to open this workspace.'}
        </p>}

        {!loading && (
            <Suspense fallback={<WorkspaceSkeleton message="Loading workspace…" />}>
              {activeTab === 'overview' && overview && (
                <RaceOverviewPage
                  data={overview}
                  lapChart={lapChart}
                  tyreUsage={tyreUsage}
                  onOpenPace={() => setActiveTab('pace')}
                  onOpenAnalytics={() => setActiveTab('analytics')}
                  onOpenDriver={openDriver}
                  onOpenTeam={openTeam}
                />
              )}

              {activeTab === 'pace' && selectedRaceId && (
                <RacePacePage key={selectedRaceId} raceId={selectedRaceId}
                  raceName={races.find((race) => race.race_id === selectedRaceId)?.race_name ?? selectedRaceId} />
              )}
              {activeTab === 'analytics' && selectedRaceId && (
                <AdvancedAnalyticsPage key={selectedRaceId} raceId={selectedRaceId}
                  raceName={races.find((race) => race.race_id === selectedRaceId)?.race_name ?? selectedRaceId} />
              )}
              {activeTab === 'compare' && <CompareRecordsPage years={seasons.map((season) => season.year)}
                selectedYear={selectedSeason} selectedRace={selectedRaceId} />}

              {activeTab === 'standings' && (
                <ChampionshipView
                  driverStandings={driverStandings}
                  constructorStandings={constructorStandings}
                  seasonYear={selectedSeason}
                  pointsProgression={pointsProgression}
                />
              )}


              {activeTab === 'calendar' && (
                <CalendarView
                  races={races}
                  selectedRaceId={selectedRaceId}
                  onSelectRace={(raceId) => {
                    handleSelectRace(raceId);
                    setActiveTab('overview');
                  }}
                />
              )}

              {activeTab === 'telemetry' && selectedRaceId && (
                <TelemetryPage
                  key={selectedRaceId}
                  raceId={selectedRaceId}
                  raceName={selectedRace?.race_name ?? ''}
                />
              )}

              {activeTab === 'circuit' && (
                <CircuitPage
                  raceId={selectedRaceId}
                  raceName={selectedRace?.race_name ?? ''}
                />
              )}

              {activeTab === 'replay' && (
                <ReplayPage
                  key={selectedRaceId}
                  raceId={selectedRaceId}
                  raceName={selectedRace?.race_name ?? ''}
                />
              )}

              {activeTab === 'drivers' && (
                <DriversPage
                  year={selectedSeason}
                  focusDriverId={driverFocus}
                  onSelectDriver={setDriverFocus}
                />
              )}

              {activeTab === 'teams' && (
                <TeamsPage
                  year={selectedSeason}
                  focusTeamId={teamFocus}
                  onSelectTeam={setTeamFocus}
                />
              )}
            </Suspense>
        )}
      </main>

      <footer className="apex-footer">
        <div><strong>ApexDataHub</strong> Historical Formula 1 intelligence</div>
        <div>Data powered by FastF1 &amp; DuckDB <SeasonRefreshStatus /></div>
      </footer>
    </div>
  );
}

export default App;
