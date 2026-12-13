# ApexDataHub — Historical Formula 1 Race Intelligence & Analytics Platform

**ApexDataHub** is a high-performance historical Formula 1 analytics, telemetry, and replay platform built with a **data-foundation-first** architecture.

---

## 🏗️ Architecture & Phasing Status

- **[✓] Phase 0: Project Planning & Decoupled Architecture**
  - Monorepo: Python FastAPI backend + DuckDB storage + React TypeScript frontend.
- **[✓] Phase 1: FastF1 Data Pipeline & Ingestion**
  - Session ingestion with caching, constructor ID normalizers, timing converters, and bundled 2024 season datasets (Monza, Silverstone, 24-round calendar, final standings).
- **[✓] Phase 2: Database & Analytical Backend Layer**
  - DuckDB analytical database schema: 12 tables across `seasons`, `circuits`, `races`, `drivers`, `constructors`, `race_results`, `driver_standings`, `constructor_standings`, `race_stints`, `pit_stops`, `weather_records`, `laps`.
  - Pydantic v2 schemas and REST API endpoints.
- **[✓] Phase 3: Core Dashboard & Motorsport Design System**
  - F1 dark theme, team livery palettes, Pirelli tyre compound badges, podium hero cards, sortable race classification table, grid-to-finish delta progression chart, tyre stint strategy timeline, and pit stop log.
- **[✓] Phase 4: Race Analytics**
  - Race Pace compares stored lap times, rolling averages and same-race-lap deltas for up to four drivers. Stint Strategy shows pit laps, average clean pace and an initial tyre-age slope estimate.
  - Lap-by-lap position evolution, head-to-head driver comparison, tyre-usage breakdown, and season points progression / fastest-lap insights.
- **[✓] Phase 5: Telemetry**
  - Real FastF1 car/position telemetry ingested per (race, driver) into Parquet, with lap metadata in DuckDB.
  - Interactive lap telemetry lab: speed, throttle, brake, RPM, gear, DRS and distance, with distance-synced hover and synchronized two-driver comparison.
- **[✓] Phase 6: Circuit Analysis**
  - Racing line mapped onto the circuit from stored position telemetry, coloured by channel, with corners derived from heading change and observed DRS zones.
- **[✓] Phase 7: Driver / Team Analytics**
  - Driver and constructor profiles with season statistics, driver contribution, race-by-race results, qualifying-versus-race deltas and reliability summaries, reachable directly from a race classification.
- **[✓] Phase 8: Race Replay**
  - Full-race replay from stored data only: 4 Hz decimated positions for every driver animated on the circuit, lap slider + play/pause with 1x-16x speed, running-order tower, tyre / pit state per lap, and clickable event markers (pit stops, lead changes, retirements, fastest lap).
- **[✓] Phase 9: Advanced Analytics**
  - Matched driver pace, consistency, qualifying changes, stint performance, strategy scores, and shared-clock battle gaps.
- **[✓] Phase 10: Compare & Records**
  - Cross-season comparisons for drivers, teams, races and seasons, plus coverage-aware leaderboards.

---

## 🚀 Quick Start

### Prerequisites

- CPython 3.14.0 and Node.js 24.11.1 (recorded in the root version files).

### Environment Variables

Copy `.env.example` to `.env` in the project root for an offline demo. The
example disables the upstream season refresh so the demo runs from the bundled seed.

| Variable | Default | Description |
|---|---|---|
| `CORS_ORIGINS` | `["http://localhost:3000", ...]` | Allowed frontend origins |
| `DB_PATH` | `backend/data/db/apexdatahub.duckdb` | DuckDB file path |
| `SEASON_REFRESH_ENABLED` | `true` | Daily importer switch. The example file sets it to `false`. |

### 1. Start the Backend API

**From the project root (recommended):**
```bash
python -m venv .venv
# Activate with .venv\Scripts\Activate.ps1 (PowerShell) or source .venv/bin/activate (bash).
python -m pip install --require-hashes -r backend/requirements.txt
python run.py --reload
```

Or with uvicorn directly (also from the project root):
```bash
uvicorn backend.main:app --reload --port 8000
```

The API and interactive docs are available at:
- REST API: `http://localhost:8000/api/v1`
- Swagger UI: `http://localhost:8000/docs`

> **Note:** The database is created and seeded automatically on first startup. Subsequent restarts skip the seed step.

### 2. Install Frontend Dependencies

```bash
cd frontend
npm ci
```

### 3. Start the Frontend

```bash
npm run dev
```

Open `http://localhost:3000` in your browser.

### 4. Ingest Race Telemetry (Phase 5)

Lap telemetry is stored per race (one Parquet part-file per driver). It is not bundled with the
curated seed data, so ingest the races you want to explore:

```bash
# All drivers, all valid laps (real FastF1 data)
python run_ingest.py --season 2024 --race monza --all-drivers

# Or a targeted subset
python run_ingest.py --season 2024 --race monza --drivers LEC,NOR --laps 33,34
```

On a standard interpreter, `python -m backend.src.pipeline.telemetry_ingest` accepts the same flags.
The Telemetry tab lists drivers from the race results and fetches traces for the
selected driver on demand. Later visits reuse that driver's saved laps.
OpenF1 downloads car data for that driver and leaves position data for the
circuit and replay workflow. FastF1 may need to read the complete source session
for older races or when OpenF1 cannot supply the selected driver.

### 5. Reconcile Race and Qualifying Results

Use discovery to add a season from Jolpica, including its calendar, available
race and qualifying results, and championship standings:

```bash
python run_results.py --season 2025 --discover
python run_results.py --season 2026 --discover
python run_results.py --season 2018 --through 2022 --discover
python run_results.py --season 1950 --through 2017 --discover --calendar-only
```

Once imported, the season appears in the dashboard selector. Rerun the same
command to refresh it. Results and qualifying are updated independently, so
scheduled races can appear before either classification is published.
The inclusive batch command commits one season at a time and can be rerun
after an interruption. It imports classifications and standings. Lap timing,
pit-stop records, and telemetry use separate ingestion workflows.
Use `--calendar-only` to preload an era's season and race selectors in one
transaction. Race Overview shows a pending state until classifications are imported.

The backend refreshes the current UTC season from Jolpica at startup when a
refresh is due, then every 24 hours by default. Run one backend process
against the writable DuckDB file. Set `SEASON_REFRESH_ENABLED=false` to turn off
the background worker, or change `SEASON_REFRESH_HOURS` in the environment.
The dashboard footer shows the last successful refresh. Failures are logged
and retried after an hour by default while the backend is running.

To fetch the latest published data once from the project root:

```bash
python -m backend.src.services.season_refresh
```

After the initial database setup, run:

```bash
python run_results.py --season 2024 --reconcile
python run_results.py --season 2023 --reconcile
```

This reconciles all calendar rounds for the chosen season with FastF1's
Ergast/Jolpica classifications and updates
race winners, fastest laps and qualifying poles. It stores the race and qualifying
source and row counts in `race_sessions`, and Q1/Q2/Q3 times in
`qualifying_results`. Both datasets must cover the stored calendar before the
season is replaced in one transaction. Re-running the command refreshes the same rows.
Sprint, weather and strategy data are outside this classification reconciliation.

The same command reconciles lap availability flags against locally stored Parquet.
Race Overview reports coverage, and the telemetry status endpoint exposes
`none`, `metadata_only`, `partial`, or `full_replay`. Circuit analysis requires
stored position samples. Replay requires position traces for each recorded race
lap of all drivers who completed at least one lap.

For a legacy results-only import:

Driver and team profiles read the full season classification. Curated seed rounds are kept as
authored; this command fills in the remaining rounds with real FastF1 classifications:

```bash
python run_results.py --season 2024              # fill rounds that have no results yet
python run_results.py --season 2024 --overwrite  # re-ingest every round from FastF1
```

New substitute drivers are registered from the source. Use `--reconcile` to refresh
previously reconciled classifications.

---

## 🧪 Testing

### Release handoff

The repeatable setup uses the pinned Python and Node versions, the hash-pinned
Python requirements, and `npm ci`. The GitHub Actions workflow is in
`.github/workflows/ci.yml`. The clean Windows checkout passed the backend suite
(39 passed, 13 skipped for optional historical data), frontend unit tests,
production build, and Chromium smoke test through replay playback. Lint reports
three existing React warnings. Run the workflow in GitHub to verify the hosted
Linux job. The frontend loads dashboard views on demand. The production home
page loads about 78 kB of gzipped JavaScript, down from 225 kB in the single
bundle. Deployment remains a separate release task.

```bash
# Backend unit & integration tests (from project root)
python -m pytest backend/tests -v

# Frontend checks (from frontend/)
npm run lint
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Run the browser test with the Python environment active. It starts its own
backend and production frontend preview on ports 18191 and 18192. It tests
race selection and playback using a temporary seed database and a small
synthetic replay. The test requires no access to upstream F1 services.

The backend test cases that use historical telemetry and full classifications
run when their data is present. GitHub Actions runs the clean-data backend
suite and the browser test on pushes and pull requests.

To update the Python lockfile after editing the direct dependency pins:

```bash
uv pip compile backend/requirements.in --universal --python-version 3.14 --generate-hashes -o backend/requirements.txt
```

---

## 📁 Project Structure

```
ApexDataHub/
├── run.py                      # Project root launcher (recommended start command)
├── run_ingest.py               # Telemetry ingestion launcher (Phase 5)
├── run_results.py              # Season results ingestion launcher (Phase 7)
├── conftest.py                 # Pytest path bootstrap (keeps `backend.*` importable)
├── .gitignore
├── README.md
│
├── backend/
│   ├── main.py                 # FastAPI application entry point
│   ├── requirements.txt
│   ├── data/
│   │   ├── cache/              # FastF1 session cache (git-ignored)
│   │   ├── db/                 # DuckDB database file (git-ignored)
│   │   └── parquet/            # High-frequency telemetry storage
│   ├── src/
│   │   ├── core/
│   │   │   ├── config.py       # pydantic-settings Settings (reads .env)
│   │   │   └── database.py     # init_db() schema creation + db_session() context manager
│   │   ├── pipeline/
│   │   │   ├── extract.py      # FastF1 session loader (laps / telemetry / weather flags)
│   │   │   ├── transform.py    # Constructor ID normalizer, timing formatter
│   │   │   ├── ingest_cli.py   # CLI runner for pulling additional seasons
│   │   │   ├── telemetry_ingest.py  # Phase 5: FastF1 telemetry → Parquet + `laps` table
│   │   │   ├── results_ingest.py    # Phase 7: FastF1 race classifications → `race_results`
│   │   │   ├── seed_data.py    # Curated 2024 season seed data (loads on first startup)
│   │   │   └── seed_extra.py   # Extra curated 2024 races (Monaco, Hungary, Brazil, Abu Dhabi)
│   │   ├── routers/            # FastAPI route handlers (thin — delegate to services)
│   │   ├── schemas/
│   │   │   └── f1_schemas.py   # All Pydantic v2 response models
│   │   └── services/
│   │       ├── _row_builders.py    # Shared DuckDB row → Pydantic builders
│   │       ├── season_service.py   # Season list + race calendar queries
│   │       ├── race_service.py     # Race overview, results, stints, pit-stops
│   │       ├── analytics_service.py # Season progression + fastest laps
│   │       ├── telemetry_service.py # Phase 5: DuckDB lap metadata + Parquet traces
│   │       ├── circuit_service.py   # Phase 6: racing line, derived corners, DRS zones
│   │       ├── profile_service.py   # Phase 7: driver / constructor season aggregates
│   │       ├── replay_service.py    # Phase 8: replay payload, order timeline, events
│   │       └── standings_service.py # Driver & constructor standings
│   └── tests/
│       └── test_api.py         # 41 pytest integration tests (incl. Phase 5/6/7/8)
│
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx             # Thin shell: renders layout + routes between views
        ├── hooks/
        │   ├── useF1Data.ts    # Dashboard data-fetching state logic
        │   ├── useTelemetry.ts # Phase 5 telemetry fetching state
        │   ├── useCircuit.ts   # Phase 6 circuit trace fetching state
        │   ├── useProfiles.ts  # Phase 7 driver / team profile fetching state
        │   └── useReplay.ts    # Phase 8 replay payload fetching state
        ├── components/
        │   ├── f1/             # DriverBadge, TeamBadge, TyreBadge, PositionDeltaBadge
        │   ├── layout/         # Navbar with season & race selectors
        │   ├── race/           # PodiumHero, ClassificationTable, StintTimeline, etc.
        │   ├── standings/      # Drivers & Constructors championship tables
        │   ├── telemetry/      # Phase 5: TelemetryPage, TelemetryChannelChart
        │   ├── circuit/        # Phase 6: CircuitPage, CircuitMap (SVG racing line)
        │   ├── profiles/       # Phase 7: driver / team profile panels and index pages
        │   ├── replay/         # Phase 8: animated replay map, tower, timeline and page
        │   └── calendar/       # 24-round season calendar grid
        ├── lib/
        │   ├── api.ts          # Typed API client (proxy + direct fallback)
        │   ├── telemetry.ts    # Trace alignment + cumulative lap-time delta helpers
        │   ├── circuit.ts      # SVG projection, channel colour ramp, hover lookup
        │   ├── replay.ts       # Replay sample interpolation + running-order lookup
        │   └── f1-theme.ts     # Team livery palettes & tyre compound colours
        ├── types/
        │   └── f1.ts           # TypeScript interfaces matching API response schemas
        └── index.css           # Tailwind CSS entry point
```

---

## 📡 Telemetry (Phase 5)

Lap-level technical analysis built on real FastF1 data.

- **Storage:** lap metadata in the DuckDB `laps` table; per-sample channels in Parquet, one file per
  `(race, driver)` at `backend/data/parquet/telemetry/race_id=<id>/driver_id=<id>.parquet`
  (`lap_number, distance, speed, throttle, brake, rpm, gear, drs, drs_open, time, session_time, x, y`).
- **Efficiency:** a single driver/lap request opens only that driver's part-file — no bulk download.
- **Hover linking:** every channel chart shares one hover sync group keyed on distance along the lap.
- **Comparison:** two traces are resampled onto a shared 25 m distance grid so they line up at
  identical points, plus a cumulative lap-time delta channel.

Local 2024 trace coverage includes Monza (20 drivers and 1,008 laps), Bahrain
(20 drivers and 1,129 laps), and Saudi Arabia (3 drivers and 149 laps). Japan and
Miami have lap metadata only. Use the status endpoint for current coverage.

---

## 🗺️ Circuit Analysis (Phase 6)

Maps a stored lap onto the physical circuit using the position channels captured
with the telemetry.

- **Racing line** — the stored `x` / `y` path itself (real data). FastF1 reports
  position in decimetres; the ingestion normalises it to metres on write.
- **Derived corners** — the path is resampled to an 8 m grid, the signed turn
  angle is measured over a ±32 m window, and sustained runs above 5° are merged
  into one corner whose apex is the highest-angle sample. `severity` is the apex
  angle normalised to 0..1 (100° = 1.0). These are **derived**, not official
  track metadata, and the UI labels them as such.
- **DRS zones** — contiguous ranges (≥ 60 m) where DRS was observed open on that
  lap, so they reflect the driver's situation rather than the track's fixed zones.
- **Sectors** — not shown: the data carries sector *times* but not sector
  *positions*. Inventing them would be misleading.

Hovering the map and the strip chart stays linked by distance along the lap; an
optional ghost lap overlays a second driver for shape comparison.

Choose **Time gain / loss** in **Colour by** to compare two laps. The map colours
each 100 m section by the change in the comparison lap's gap to the reference.
The chart shows that gap cumulatively from the first shared timing point.
Positive deltas mean the comparison is behind. The overlay aligns stored lap
distances, so corresponding positions are approximate when the two racing lines
or distance estimates differ. Timing gaps wider than 75 m or 2 s, and portions
outside the shared distance range, remain uncoloured on the map or broken in the chart.

---

## 👤 Driver / Team Analytics (Phase 7)

Profiles aggregate the stored race results. Metric definitions are fixed and documented so the same
question always gets the same answer:

| Metric | Definition |
|---|---|
| Wins | `finish_position = 1` |
| Podiums | `finish_position <= 3` |
| Poles | First place in Grand Prix qualifying, with starting-grid P1 as a fallback for rounds without a stored qualifying session |
| Fastest laps | `fastest_lap_rank = 1` |
| DNFs | `finish_position IS NULL` (not classified) |
| Average finish | mean of `finish_position` over classified rows only |
| Positions gained | `sum(grid_position - finish_position)` over classified rows |
| Finish rate | classified rows ÷ races × 100 |

**Points are reported twice, on purpose.** `standings_points` is the official championship total
from the standings table, while `points` is the sum of race results. They differ because sprint
sessions are separate sessions and are not ingested as race results — for 2024 that is 29 points for
Leclerc and 62 for McLaren. Reporting only the race sum would silently understate the championship.

Navigation: driver and team names in the race classification are links, so a user can move from a
race straight into that driver's or team's profile.
The season selector scopes profile totals, points charts, race logs and team driver
contributions. Driver race logs show qualifying and grid positions separately.

---

## 🏁 Race Replay (Phase 8)

Replays a stored Grand Prix end to end: cars animate around the circuit from the stored position
telemetry while the running order, tyre state and pit markers update as the clock advances. No live
data or FastF1 call is involved - the whole replay is one payload built from the Parquet store and
the classification tables.

- **Encoding** - positions are decimated from the raw ~8 Hz telemetry onto a shared 4 Hz clock and
  encoded as integer decimetres (payload: ~1.8 MB gzipped for 20 cars over 53 laps). The 95th
  percentile deviation of the interpolated path from the raw driven path is ~0.3 m - under a screen
  pixel at any practical zoom.
- **Running order** - every car's stored position is projected onto the racing line and progress is
  measured as cumulative arc length. Projection onto one shared centreline gives all cars a common
  measurement basis (the per-car FastF1 `distance` channel carries a calibration offset of up to
  ~15 m between cars). Finished cars are ordered by their stored classification; retired cars drop to
  the bottom, and mid-lap swaps must hold for 0.5 s before they are emitted.
- **Events** - pit stops (box time detected from stationary telemetry), lead changes, retirements
  and the fastest lap. Safety-car and flag periods are not in the dataset and are not shown.
- **Controls** - play/pause, 1x-16x replay speed, a whole-race scrubber with lap ticks and event
  markers, and click-any-car selection. Space and the arrow keys work too.

Full-race replay currently covers **2024 Monza** and **2024 Bahrain**. Bahrain's
OpenF1 car and location samples use one race clock across all drivers. Saudi
Arabia has partial telemetry and position coverage. The first
request for a replay builds the payload in a few seconds and caches
it in-process; later requests return it in well under a second.

---

## Race Pace & Strategy

Open a Grand Prix from Home or the season calendar, then choose **Race Pace**.
Lap times come from DuckDB lap metadata. The chart leaves gaps where a lap is
missing or excluded. The page can use lap timing in races with partial or absent
high-frequency telemetry.

- **Clean pace** excludes the opening lap, pit-in and pit-out laps, missing or
  invalid times, and laps flagged inaccurate. With at least five remaining
  observations for a driver, it also excludes times more than the greater of
  5 seconds or six median absolute deviations from that driver's median.
  Outlier filtering does not identify every caution period when flag data is unavailable.
- **Rolling average** uses clean laps in the trailing five race laps. It requires
  at least three observations and is shown only on a clean lap. **Pace delta**
  subtracts the selected reference driver's clean time on the same race lap.
- **Stints** are inferred from contiguous compound records, pit flags and tyre-age
  resets. Average pace is the arithmetic mean of clean lap times in the stint.
  The initial degradation estimate is the least-squares slope of lap time against
  tyre age, with at least five distinct clean tyre ages. Fuel load, weather,
  traffic and track evolution also affect the measured slope.

## Advanced Analytics

Open **Advanced Analytics** from a race overview and select two drivers. Use
**Show all drivers in tables** for the field view. An em dash indicates an
unavailable metric, and each strategy row states why its score was withheld.

| Metric | Calculation and data requirements |
|---|---|
| Median race pace | Median of at least five clean laps from Race Pace, with recorded pit windows also excluded. |
| Matched pace and consistency | For each clean lap, subtract the median clean time of at least three other drivers on that race lap. Matched pace is the median of those differences. Consistency is their median absolute deviation. Both require five matched laps. |
| Position and qualifying changes | Starting grid or qualifying position minus classified finish. Qualifying improvement is previous recorded qualifying position that season minus current qualifying position. A pit-lane start, missing qualifying, or unclassified finish leaves the affected comparison unavailable. |
| Stint performance | Filter observed stints by compound. Mean pace uses clean laps and the tyre-age slope is a least-squares estimate with at least five distinct clean tyre ages. Fuel, traffic and track conditions also influence the slope. |
| Strategy efficiency | Score = clamp(50 − 10 × cost, 0, 100). Cost is median matched clean-lap delta plus estimated pit-window loss divided by the number of matched clean and pit-window laps. Pit-window loss sums positive excess over the driver's clean median delta. Windows use recorded pit-in/pit-out flags and the stop lap plus the following lap from the pit log. A score needs eight matched clean laps and timing plus a peer benchmark for every observed pit-window lap. It is an observational comparison, not a prediction of alternative strategies. |
| Battle gaps and events | For a stored full replay, subtract the reference driver's next recorded lap-start time from the comparison driver's time at the same boundary. Positive means the comparison crossed later. Missing crossings remain gaps, including the final crossing where no next start is stored. The summary reports observed crossings within one second and mean absolute gap. |

The event table shows the change between the crossing one lap before and one lap
after a recorded event when both gaps are available. The comparison uses replay
events when available and recorded classification and pit data otherwise. Gap
changes describe what happened around an event without assigning causation.
Flag periods require a separate source.

## Compare & Records

Open **Compare & Records** from Home or the main navigation. Compare drivers,
teams, Grands Prix or seasons. Each side has its own season selector. Driver
and team comparisons show season totals and points per round, while season
comparisons show championship margins and classified race coverage.

Race comparisons can overlay two drivers' clean lap times and show their
observed stints. Select a telemetry lap on each side to compare stored
channels. Laps from the same circuit use measured distance. Laps from different
circuits use the percentage of each recorded lap, which compares progress
without assuming the circuits share geometry. Missing trace regions stay blank.

The Records view ranks drivers or teams over an inclusive season range.
The Records view shows the range of locally imported seasons. Records count Grand Prix
wins and podiums, qualifying P1s, classified fastest laps, and total or
single-result grid gains. Grid gains require both a positive starting-grid
position and a classified finish. Team grid gains sum its individual driver
results. The leaderboard reports the rounds covered and gives equal values
the same rank.

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check + DB connection status |
| GET | `/api/v1/seasons` | List all available seasons |
| GET | `/api/v1/seasons/{year}/races` | Full race calendar for a season |
| GET | `/api/v1/races/{race_id}/overview` | Complete race overview (results, stints, weather) |
| GET | `/api/v1/races/{race_id}/results` | Race classification |
| GET | `/api/v1/races/{race_id}/stints` | Tyre stint timeline |
| GET | `/api/v1/races/{race_id}/pit-stops` | Pit stop log |
| GET | `/api/v1/standings/{year}/drivers` | Driver championship standings |
| GET | `/api/v1/standings/{year}/constructors` | Constructor championship standings |
| GET | `/api/v1/races/{race_id}/lap-chart` | Lap-by-lap position progression |
| GET | `/api/v1/races/{race_id}/pace` | Stored lap times, exclusion reasons, rolling pace, stint averages and tyre-age slopes |
| GET | `/api/v1/races/{race_id}/advanced-analytics` | Matched pace, consistency, position changes, strategy estimates and race events |
| GET | `/api/v1/races/{race_id}/battle?reference={driver_id}&comparison={driver_id}` | Shared lap-crossing gaps, summary and relevant replay events |
| GET | `/api/v1/races/{race_id}/tyre-usage` | Tyre compound usage breakdown |
| GET | `/api/v1/races/{race_id}/comparison` | Head-to-head driver comparison |
| GET | `/api/v1/analytics/{year}/points-progression` | Cumulative points progression |
| GET | `/api/v1/analytics/{year}/fastest-laps` | Fastest lap winner per round |
| GET | `/api/v1/analytics/records?entity=driver&start=2023&end=2024` | Driver or team records with inclusive season filters and coverage |
| GET | `/api/v1/races/{race_id}/telemetry/drivers` | Drivers with ingested telemetry |
| GET | `/api/v1/races/{race_id}/telemetry/laps` | Selectable laps for one driver |
| GET | `/api/v1/races/{race_id}/telemetry` | Telemetry trace for one driver + lap |
| GET | `/api/v1/races/{race_id}/telemetry/compare` | Two synchronized telemetry traces |
| GET | `/api/v1/races/{race_id}/circuit` | Racing line + derived corners + DRS zones |
| GET | `/api/v1/races/{race_id}/replay` | Full-race replay payload (positions, order timeline, events) |
| GET | `/api/v1/drivers` | Drivers with season totals |
| GET | `/api/v1/drivers/{driver_id}` | Driver profile, optionally scoped with `?year=2023` |
| GET | `/api/v1/constructors` | Teams with season totals |
| GET | `/api/v1/constructors/{constructor_id}` | Team profile, optionally scoped with `?year=2023` |
