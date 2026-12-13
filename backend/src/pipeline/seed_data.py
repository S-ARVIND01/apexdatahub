"""
Seed data for ApexDataHub — 2024 F1 season.

This module inserts a curated set of historical F1 data into DuckDB on
first start-up.  It is designed to be idempotent: the lifespan hook in
``main.py`` only calls ``load_seed_data()`` when the ``seasons`` table is
empty.

Structure
---------
``load_seed_data()``      — public entry point
``_seed_*()``             — one private function per entity type

Each private function receives an open DuckDB connection and uses
``INSERT OR REPLACE`` so that individual functions can be re-run safely
during development without duplicating rows.
"""
from backend.src.core.database import db_session, init_db
from backend.src.pipeline.seed_extra import seed_extra_races


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def load_seed_data() -> None:
    """Insert all reference and race data.  Called once on first startup."""
    init_db()
    with db_session() as conn:
        reconciled = {race_id for race_id, in conn.execute(
            "SELECT race_id FROM race_sessions WHERE session_type = 'R'"
        ).fetchall()}
        _seed_seasons(conn)
        _seed_constructors(conn)
        _seed_drivers(conn)
        _seed_circuits(conn)
        _seed_races(conn, reconciled)
        _seed_standings(conn)
        if "2024_16_monza" not in reconciled:
            _seed_monza_2024(conn)
        if "2024_12_silverstone" not in reconciled:
            _seed_silverstone_2024(conn)
        seed_extra_races(conn, _result, reconciled)
    print("[seed] Successfully loaded 2024 F1 seed data into DuckDB.")



# ---------------------------------------------------------------------------
# Helper — build a race_results tuple in the correct column order
# ---------------------------------------------------------------------------

def _result(
    result_id, race_id, driver_id, constructor_id,
    grid, finish, pos_text,
    points=0.0, laps=53, status="Finished",
    time_ms=None, time_str=None,
    gap=None, interval=None,
    fl_rank=None, fl_time=None, fl_speed=None,
    pits=0,
):
    return (
        str(result_id), str(race_id), str(driver_id), str(constructor_id),
        int(grid),
        int(finish) if finish is not None else None,
        str(pos_text),
        float(points), int(laps), str(status),
        int(time_ms) if time_ms is not None else None,
        str(time_str) if time_str is not None else None,
        str(gap) if gap is not None else None,
        str(interval) if interval is not None else None,
        int(fl_rank) if fl_rank is not None else None,
        str(fl_time) if fl_time is not None else None,
        float(fl_speed) if fl_speed is not None else None,
        int(pits),
    )


# ---------------------------------------------------------------------------
# Private seeders
# ---------------------------------------------------------------------------

def _seed_seasons(conn) -> None:
    conn.execute("""
        INSERT OR REPLACE INTO seasons VALUES
        (2024, 24, 'max_verstappen', 'mclaren', true),
        (2023, 22, 'max_verstappen', 'red_bull', false),
        (2022, 22, 'max_verstappen', 'red_bull', false)
    """)


def _seed_constructors(conn) -> None:
    constructors = [
        ('mclaren',      'McLaren',        'McLaren Formula 1 Team',               'British',  '#FF8000', '#000000'),
        ('ferrari',      'Ferrari',         'Scuderia Ferrari HP',                  'Italian',  '#E8002D', '#FFF200'),
        ('red_bull',     'Red Bull Racing', 'Oracle Red Bull Racing',               'Austrian', '#3671C6', '#FCD800'),
        ('mercedes',     'Mercedes',        'Mercedes-AMG PETRONAS F1 Team',        'German',   '#27F4D2', '#00A19B'),
        ('aston_martin', 'Aston Martin',    'Aston Martin Aramco F1 Team',          'British',  '#229971', '#CEDC00'),
        ('alpine',       'Alpine',          'BWT Alpine F1 Team',                   'French',   '#0093CC', '#FF87BC'),
        ('haas',         'Haas',            'MoneyGram Haas F1 Team',               'American', '#B6BABD', '#E6002B'),
        ('rb',           'RB',              'Visa Cash App RB Formula One Team',    'Italian',  '#6692FF', '#FFFFFF'),
        ('williams',     'Williams',        'Williams Racing',                       'British',  '#64C4FF', '#041E42'),
        ('sauber',       'Kick Sauber',     'Stake F1 Team Kick Sauber',            'Swiss',    '#52E252', '#000000'),
    ]
    conn.executemany("INSERT OR REPLACE INTO constructors VALUES (?, ?, ?, ?, ?, ?)", constructors)


def _seed_drivers(conn) -> None:
    drivers = [
        ('max_verstappen',    1,  'VER', 'Max',      'Verstappen', 'Max Verstappen',    'Dutch',          'NLD',  1,  'red_bull'),
        ('lando_norris',      4,  'NOR', 'Lando',    'Norris',     'Lando Norris',      'British',        'GBR',  4,  'mclaren'),
        ('charles_leclerc',  16,  'LEC', 'Charles',  'Leclerc',    'Charles Leclerc',   'Monegasque',     'MCO', 16,  'ferrari'),
        ('oscar_piastri',    81,  'PIA', 'Oscar',    'Piastri',    'Oscar Piastri',     'Australian',     'AUS', 81,  'mclaren'),
        ('carlos_sainz',     55,  'SAI', 'Carlos',   'Sainz',      'Carlos Sainz',      'Spanish',        'ESP', 55,  'ferrari'),
        ('lewis_hamilton',   44,  'HAM', 'Lewis',    'Hamilton',   'Lewis Hamilton',    'British',        'GBR', 44,  'mercedes'),
        ('george_russell',   63,  'RUS', 'George',   'Russell',    'George Russell',    'British',        'GBR', 63,  'mercedes'),
        ('sergio_perez',     11,  'PER', 'Sergio',   'Perez',      'Sergio Perez',      'Mexican',        'MEX', 11,  'red_bull'),
        ('fernando_alonso',  14,  'ALO', 'Fernando', 'Alonso',     'Fernando Alonso',   'Spanish',        'ESP', 14,  'aston_martin'),
        ('pierre_gasly',     10,  'GAS', 'Pierre',   'Gasly',      'Pierre Gasly',      'French',         'FRA', 10,  'alpine'),
        ('nico_hulkenberg',  27,  'HUL', 'Nico',     'Hülkenberg', 'Nico Hülkenberg',   'German',         'DEU', 27,  'haas'),
        ('yuki_tsunoda',     22,  'TSU', 'Yuki',     'Tsunoda',    'Yuki Tsunoda',      'Japanese',       'JPN', 22,  'rb'),
        ('lance_stroll',     18,  'STR', 'Lance',    'Stroll',     'Lance Stroll',      'Canadian',       'CAN', 18,  'aston_martin'),
        ('esteban_ocon',     31,  'OCO', 'Esteban',  'Ocon',       'Esteban Ocon',      'French',         'FRA', 31,  'alpine'),
        ('kevin_magnussen',  20,  'MAG', 'Kevin',    'Magnussen',  'Kevin Magnussen',   'Danish',         'DNK', 20,  'haas'),
        ('alexander_albon',  23,  'ALB', 'Alexander','Albon',      'Alexander Albon',   'Thai',           'THA', 23,  'williams'),
        ('daniel_ricciardo',  3,  'RIC', 'Daniel',   'Ricciardo',  'Daniel Ricciardo',  'Australian',     'AUS',  3,  'rb'),
        ('liam_lawson',      30,  'LAW', 'Liam',     'Lawson',     'Liam Lawson',       'New Zealander',  'NZL', 30,  'rb'),
        ('franco_colapinto', 43,  'COL', 'Franco',   'Colapinto',  'Franco Colapinto',  'Argentine',      'ARG', 43,  'williams'),
        ('zhou_guanyu',      24,  'ZHO', 'Guanyu',   'Zhou',       'Zhou Guanyu',       'Chinese',        'CHN', 24,  'sauber'),
        ('valtteri_bottas',  77,  'BOT', 'Valtteri', 'Bottas',     'Valtteri Bottas',   'Finnish',        'FIN', 77,  'sauber'),
        ('logan_sargeant',    2,  'SAR', 'Logan',    'Sargeant',   'Logan Sargeant',    'American',       'USA',  2,  'williams'),
        ('oliver_bearman',   38,  'BEA', 'Oliver',   'Bearman',    'Oliver Bearman',    'British',        'GBR', 38,  'haas'),
        ('jack_doohan',      61,  'DOO', 'Jack',     'Doohan',     'Jack Doohan',       'Australian',     'AUS', 61,  'alpine'),
        ('nyck_de_vries',    21,  'DEV', 'Nyck',     'de Vries',   'Nyck de Vries',     'Dutch',          'NLD', 21,  'rb'),
    ]
    conn.executemany("INSERT OR REPLACE INTO drivers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", drivers)


def _seed_circuits(conn) -> None:
    circuits = [
        ('monza',        'Autodromo Nazionale Monza',           'Italy',          'Monza',       5.793, 11, 2, '1:21.046', 'Rubens Barrichello', 2004),
        ('silverstone',  'Silverstone Circuit',                 'United Kingdom', 'Silverstone', 5.891, 18, 2, '1:27.097', 'Max Verstappen',     2020),
        ('bahrain',      'Bahrain International Circuit',        'Bahrain',        'Sakhir',      5.412, 15, 3, '1:31.447', 'Pedro de la Rosa',   2005),
        ('jeddah',       'Jeddah Corniche Circuit',             'Saudi Arabia',   'Jeddah',      6.174, 27, 3, '1:30.734', 'Lewis Hamilton',      2021),
        ('albert_park',  'Albert Park Circuit',                 'Australia',      'Melbourne',   5.278, 14, 4, '1:19.813', 'Charles Leclerc',    2024),
        ('suzuka',       'Suzuka International Racing Course',  'Japan',          'Suzuka',      5.807, 18, 1, '1:30.983', 'Lewis Hamilton',      2019),
        ('shanghai',     'Shanghai International Circuit',      'China',          'Shanghai',    5.451, 16, 2, '1:32.238', 'Michael Schumacher', 2004),
        ('miami',        'Miami International Autodrome',       'United States',  'Miami',       5.412, 19, 3, '1:29.708', 'Max Verstappen',     2023),
        ('imola',        'Autodromo Enzo e Dino Ferrari',       'Italy',          'Imola',       4.909, 19, 1, '1:15.484', 'Lewis Hamilton',      2020),
        ('monaco',       'Circuit de Monaco',                   'Monaco',         'Monte Carlo', 3.337, 19, 1, '1:12.909', 'Lewis Hamilton',      2021),
        ('villeneuve',   'Circuit Gilles Villeneuve',           'Canada',         'Montreal',    4.361, 14, 2, '1:13.078', 'Valtteri Bottas',    2019),
        ('catalunya',    'Circuit de Barcelona-Catalunya',      'Spain',          'Barcelona',   4.657, 14, 2, '1:16.330', 'Max Verstappen',     2023),
        ('red_bull_ring','Red Bull Ring',                       'Austria',        'Spielberg',   4.318, 10, 3, '1:05.619', 'Carlos Sainz',       2020),
        ('hungaroring',  'Hungaroring',                         'Hungary',        'Budapest',    4.381, 14, 2, '1:16.627', 'Lewis Hamilton',      2020),
        ('spa',          'Circuit de Spa-Francorchamps',        'Belgium',        'Stavelot',    7.004, 19, 2, '1:44.701', 'Sergio Perez',       2024),
        ('zandvoort',    'Circuit Zandvoort',                   'Netherlands',    'Zandvoort',   4.259, 14, 2, '1:11.097', 'Lewis Hamilton',      2021),
        ('baku',         'Baku City Circuit',                   'Azerbaijan',     'Baku',        6.003, 20, 2, '1:43.009', 'Charles Leclerc',    2019),
        ('marina_bay',   'Marina Bay Street Circuit',           'Singapore',      'Singapore',   4.940, 19, 3, '1:34.486', 'Daniel Ricciardo',   2024),
        ('austin',       'Circuit of the Americas',             'United States',  'Austin',      5.513, 20, 2, '1:36.169', 'Charles Leclerc',    2019),
        ('mexico',       'Autódromo Hermanos Rodríguez',        'Mexico',         'Mexico City', 4.304, 17, 3, '1:17.774', 'Valtteri Bottas',    2021),
        ('interlagos',   'Autódromo José Carlos Pace',          'Brazil',         'São Paulo',   4.309, 15, 2, '1:10.540', 'Valtteri Bottas',    2018),
        ('las_vegas',    'Las Vegas Strip Circuit',             'United States',  'Las Vegas',   6.201, 17, 2, '1:34.876', 'Lando Norris',       2024),
        ('losail',       'Lusail International Circuit',        'Qatar',          'Lusail',      5.419, 16, 1, '1:22.996', 'Lando Norris',       2024),
        ('yas_marina',   'Yas Marina Circuit',                  'UAE',            'Abu Dhabi',   5.281, 16, 2, '1:26.103', 'Max Verstappen',     2021),
    ]
    conn.executemany("INSERT OR REPLACE INTO circuits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", circuits)


def _seed_races(conn, reconciled) -> None:
    races = [
        ('2024_01_bahrain',    2024,  1, 'Bahrain Grand Prix',        'bahrain',      '2024-03-02', 57, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:32.608', 'max_verstappen',  '1:29.179', 'Clear, Dry',        'COMPLETED'),
        ('2024_02_saudi',      2024,  2, 'Saudi Arabian Grand Prix',  'jeddah',       '2024-03-09', 50, 'max_verstappen', 'red_bull',    'charles_leclerc', '1:31.632', 'max_verstappen',  '1:27.472', 'Clear, Night',      'COMPLETED'),
        ('2024_03_australia',  2024,  3, 'Australian Grand Prix',     'albert_park',  '2024-03-24', 58, 'carlos_sainz',   'ferrari',     'charles_leclerc', '1:19.813', 'max_verstappen',  '1:15.915', 'Sunny',             'COMPLETED'),
        ('2024_04_japan',      2024,  4, 'Japanese Grand Prix',       'suzuka',       '2024-04-07', 53, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:33.706', 'max_verstappen',  '1:28.197', 'Sunny',             'COMPLETED'),
        ('2024_05_china',      2024,  5, 'Chinese Grand Prix',        'shanghai',     '2024-04-21', 56, 'max_verstappen', 'red_bull',    'fernando_alonso', '1:37.810', 'max_verstappen',  '1:33.660', 'Overcast',          'COMPLETED'),
        ('2024_06_miami',      2024,  6, 'Miami Grand Prix',          'miami',        '2024-05-05', 57, 'lando_norris',   'mclaren',     'oscar_piastri',   '1:30.634', 'max_verstappen',  '1:27.241', 'Hot, Sunny',        'COMPLETED'),
        ('2024_07_imola',      2024,  7, 'Emilia Romagna Grand Prix', 'imola',        '2024-05-19', 63, 'max_verstappen', 'red_bull',    'george_russell',  '1:18.589', 'max_verstappen',  '1:14.746', 'Clear',             'COMPLETED'),
        ('2024_08_monaco',     2024,  8, 'Monaco Grand Prix',         'monaco',       '2024-05-26', 78, 'charles_leclerc','ferrari',     'lewis_hamilton',  '1:14.165', 'charles_leclerc', '1:10.270', 'Sunny',             'COMPLETED'),
        ('2024_09_canada',     2024,  9, 'Canadian Grand Prix',       'villeneuve',   '2024-06-09', 70, 'max_verstappen', 'red_bull',    'lewis_hamilton',  '1:14.856', 'george_russell',  '1:12.000', 'Rain / Mixed',      'COMPLETED'),
        ('2024_10_spain',      2024, 10, 'Spanish Grand Prix',        'catalunya',    '2024-06-23', 66, 'max_verstappen', 'red_bull',    'lando_norris',    '1:17.115', 'lando_norris',    '1:11.383', 'Warm, Sunny',       'COMPLETED'),
        ('2024_11_austria',    2024, 11, 'Austrian Grand Prix',       'red_bull_ring','2024-06-30', 71, 'george_russell', 'mercedes',    'fernando_alonso', '1:07.694', 'max_verstappen',  '1:04.314', 'Sunny',             'COMPLETED'),
        ('2024_12_silverstone',2024, 12, 'British Grand Prix',        'silverstone',  '2024-07-07', 52, 'lewis_hamilton', 'mercedes',    'carlos_sainz',    '1:28.293', 'george_russell',  '1:25.819', 'Mixed Wet/Dry',     'COMPLETED'),
        ('2024_13_hungary',    2024, 13, 'Hungarian Grand Prix',      'hungaroring',  '2024-07-21', 70, 'oscar_piastri',  'mclaren',     'george_russell',  '1:20.305', 'lando_norris',    '1:15.227', 'Hot, Dry',          'COMPLETED'),
        ('2024_14_belgium',    2024, 14, 'Belgian Grand Prix',        'spa',          '2024-07-28', 44, 'lewis_hamilton', 'mercedes',    'sergio_perez',    '1:44.701', 'charles_leclerc', '1:53.754', 'Overcast, Dry',     'COMPLETED'),
        ('2024_15_netherlands',2024, 15, 'Dutch Grand Prix',          'zandvoort',    '2024-08-25', 72, 'lando_norris',   'mclaren',     'lando_norris',    '1:13.817', 'lando_norris',    '1:09.673', 'Windy, Dry',        'COMPLETED'),
        ('2024_16_monza',      2024, 16, 'Italian Grand Prix',        'monza',        '2024-09-01', 53, 'charles_leclerc','ferrari',     'lando_norris',    '1:21.432', 'lando_norris',    '1:19.327', 'Sunny, Track 53°C', 'COMPLETED'),
        ('2024_17_azerbaijan', 2024, 17, 'Azerbaijan Grand Prix',     'baku',         '2024-09-15', 51, 'oscar_piastri',  'mclaren',     'lando_norris',    '1:45.255', 'charles_leclerc', '1:41.365', 'Sunny',             'COMPLETED'),
        ('2024_18_singapore',  2024, 18, 'Singapore Grand Prix',      'marina_bay',   '2024-09-22', 62, 'lando_norris',   'mclaren',     'daniel_ricciardo','1:34.486', 'lando_norris',    '1:29.525', 'Hot, Night',        'COMPLETED'),
        ('2024_19_usa',        2024, 19, 'United States Grand Prix',  'austin',       '2024-10-20', 56, 'charles_leclerc','ferrari',     'esteban_ocon',    '1:37.330', 'lando_norris',    '1:32.330', 'Warm, Sunny',       'COMPLETED'),
        ('2024_20_mexico',     2024, 20, 'Mexico City Grand Prix',    'mexico',       '2024-10-27', 71, 'carlos_sainz',   'ferrari',     'charles_leclerc', '1:18.336', 'carlos_sainz',    '1:15.946', 'Sunny',             'COMPLETED'),
        ('2024_21_brazil',     2024, 21, 'São Paulo Grand Prix',      'interlagos',   '2024-11-03', 69, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:20.472', 'lando_norris',    '1:23.405', 'Heavy Rain',        'COMPLETED'),
        ('2024_22_las_vegas',  2024, 22, 'Las Vegas Grand Prix',      'las_vegas',    '2024-11-23', 50, 'george_russell', 'mercedes',    'lando_norris',    '1:34.876', 'george_russell',  '1:32.312', 'Cold, Night',       'COMPLETED'),
        ('2024_23_qatar',      2024, 23, 'Qatar Grand Prix',          'losail',       '2024-12-01', 57, 'max_verstappen', 'red_bull',    'lando_norris',    '1:22.996', 'george_russell',  '1:20.575', 'Night, Clear',      'COMPLETED'),
        ('2024_24_abu_dhabi',  2024, 24, 'Abu Dhabi Grand Prix',      'yas_marina',   '2024-12-08', 58, 'lando_norris',   'mclaren',     'kevin_magnussen', '1:25.637', 'lando_norris',    '1:22.595', 'Twilight / Night',  'COMPLETED'),

        # 2023 season
        ('2023_01_bahrain',    2023,  1, 'Bahrain Grand Prix',        'bahrain',      '2023-03-05', 57, 'max_verstappen', 'red_bull',    'zhou_guanyu',     '1:33.996', 'max_verstappen',  '1:29.708', 'Clear, Night',      'COMPLETED'),
        ('2023_02_saudi',      2023,  2, 'Saudi Arabian Grand Prix',  'jeddah',       '2023-03-19', 50, 'sergio_perez',   'red_bull',    'max_verstappen',  '1:31.906', 'sergio_perez',    '1:28.265', 'Clear, Night',      'COMPLETED'),
        ('2023_03_australia',  2023,  3, 'Australian Grand Prix',     'albert_park',  '2023-04-02', 58, 'max_verstappen', 'red_bull',    'sergio_perez',    '1:20.235', 'max_verstappen',  '1:16.732', 'Sunny',             'COMPLETED'),
        ('2023_04_azerbaijan', 2023,  4, 'Azerbaijan Grand Prix',     'baku',         '2023-04-30', 51, 'sergio_perez',   'red_bull',    'george_russell',  '1:43.370', 'charles_leclerc', '1:40.203', 'Sunny',             'COMPLETED'),
        ('2023_05_miami',      2023,  5, 'Miami Grand Prix',          'miami',        '2023-05-07', 57, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:29.708', 'sergio_perez',    '1:26.841', 'Hot, Sunny',        'COMPLETED'),
        ('2023_06_monaco',     2023,  6, 'Monaco Grand Prix',         'monaco',       '2023-05-28', 78, 'max_verstappen', 'red_bull',    'lewis_hamilton',  '1:15.650', 'max_verstappen',  '1:11.365', 'Rain / Mixed',      'COMPLETED'),
        ('2023_07_spain',      2023,  7, 'Spanish Grand Prix',        'catalunya',    '2023-06-04', 66, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:16.330', 'max_verstappen',  '1:12.272', 'Warm, Sunny',       'COMPLETED'),
        ('2023_08_canada',     2023,  8, 'Canadian Grand Prix',       'villeneuve',   '2023-06-18', 70, 'max_verstappen', 'red_bull',    'sergio_perez',    '1:14.481', 'max_verstappen',  '1:25.858', 'Overcast',          'COMPLETED'),
        ('2023_09_austria',    2023,  9, 'Austrian Grand Prix',       'red_bull_ring','2023-07-02', 71, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:07.012', 'max_verstappen',  '1:04.391', 'Sunny',             'COMPLETED'),
        ('2023_10_silverstone',2023, 10, 'British Grand Prix',        'silverstone',  '2023-07-09', 52, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:30.275', 'max_verstappen',  '1:26.720', 'Dry',               'COMPLETED'),
        ('2023_11_hungary',    2023, 11, 'Hungarian Grand Prix',      'hungaroring',  '2023-07-23', 70, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:20.504', 'lewis_hamilton',  '1:16.609', 'Hot, Dry',          'COMPLETED'),
        ('2023_12_belgium',    2023, 12, 'Belgian Grand Prix',        'spa',          '2023-07-30', 44, 'max_verstappen', 'red_bull',    'lewis_hamilton',  '1:47.305', 'charles_leclerc', '1:46.988', 'Overcast',          'COMPLETED'),
        ('2023_13_netherlands',2023, 13, 'Dutch Grand Prix',          'zandvoort',    '2023-08-27', 72, 'max_verstappen', 'red_bull',    'fernando_alonso', '1:13.837', 'max_verstappen',  '1:10.567', 'Rain / Mixed',      'COMPLETED'),
        ('2023_14_monza',      2023, 14, 'Italian Grand Prix',        'monza',        '2023-09-03', 51, 'max_verstappen', 'red_bull',    'oscar_piastri',   '1:25.072', 'carlos_sainz',    '1:20.294', 'Sunny',             'COMPLETED'),
        ('2023_15_singapore',  2023, 15, 'Singapore Grand Prix',      'marina_bay',   '2023-09-17', 62, 'carlos_sainz',   'ferrari',     'lewis_hamilton',  '1:35.867', 'carlos_sainz',    '1:30.984', 'Hot, Night',        'COMPLETED'),
        ('2023_16_japan',      2023, 16, 'Japanese Grand Prix',       'suzuka',       '2023-09-24', 53, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:34.183', 'max_verstappen',  '1:28.877', 'Sunny',             'COMPLETED'),
        ('2023_17_qatar',      2023, 17, 'Qatar Grand Prix',          'losail',       '2023-10-08', 57, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:24.319', 'max_verstappen',  '1:23.778', 'Extreme Heat, Night','COMPLETED'),
        ('2023_18_usa',        2023, 18, 'United States Grand Prix',  'austin',       '2023-10-22', 56, 'max_verstappen', 'red_bull',    'yuki_tsunoda',    '1:38.139', 'charles_leclerc', '1:34.723', 'Sunny',             'COMPLETED'),
        ('2023_19_mexico',     2023, 19, 'Mexico City Grand Prix',    'mexico',       '2023-10-29', 71, 'max_verstappen', 'red_bull',    'lewis_hamilton',  '1:21.334', 'charles_leclerc', '1:17.166', 'Sunny',             'COMPLETED'),
        ('2023_20_brazil',     2023, 20, 'São Paulo Grand Prix',      'interlagos',   '2023-11-05', 71, 'max_verstappen', 'red_bull',    'lando_norris',    '1:12.486', 'max_verstappen',  '1:10.727', 'Sunny',             'COMPLETED'),
        ('2023_21_las_vegas',  2023, 21, 'Las Vegas Grand Prix',      'las_vegas',    '2023-11-18', 50, 'max_verstappen', 'red_bull',    'oscar_piastri',   '1:35.490', 'charles_leclerc', '1:32.726', 'Cold, Night',       'COMPLETED'),
        ('2023_22_abu_dhabi',  2023, 22, 'Abu Dhabi Grand Prix',      'yas_marina',   '2023-11-26', 58, 'max_verstappen', 'red_bull',    'max_verstappen',  '1:26.993', 'max_verstappen',  '1:23.445', 'Night, Clear',      'COMPLETED'),
    ]
    pending = [race for race in races if race[0] not in reconciled]
    if pending:
        conn.executemany("INSERT OR REPLACE INTO races VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", pending)


def _seed_standings(conn) -> None:
    driver_standings = [
        ('ds_2024_1',  2024, 'max_verstappen',    'red_bull',    1,  437.0, 9, 14),
        ('ds_2024_2',  2024, 'lando_norris',       'mclaren',     2,  374.0, 4, 12),
        ('ds_2024_3',  2024, 'charles_leclerc',    'ferrari',     3,  356.0, 3, 13),
        ('ds_2024_4',  2024, 'oscar_piastri',       'mclaren',     4,  292.0, 2,  8),
        ('ds_2024_5',  2024, 'carlos_sainz',        'ferrari',     5,  290.0, 2,  7),
        ('ds_2024_6',  2024, 'george_russell',      'mercedes',    6,  245.0, 2,  4),
        ('ds_2024_7',  2024, 'lewis_hamilton',      'mercedes',    7,  223.0, 2,  5),
        ('ds_2024_8',  2024, 'sergio_perez',        'red_bull',    8,  152.0, 0,  4),
        ('ds_2024_9',  2024, 'fernando_alonso',     'aston_martin',9,   70.0, 0,  0),
        ('ds_2024_10', 2024, 'pierre_gasly',        'alpine',     10,   42.0, 0,  1),
        ('ds_2024_11', 2024, 'nico_hulkenberg',     'haas',       11,   41.0, 0,  0),
        ('ds_2024_12', 2024, 'yuki_tsunoda',        'rb',         12,   30.0, 0,  0),
        ('ds_2024_13', 2024, 'lance_stroll',        'aston_martin',13,  24.0, 0,  0),
        ('ds_2024_14', 2024, 'esteban_ocon',        'alpine',     14,   23.0, 0,  1),
        ('ds_2024_15', 2024, 'kevin_magnussen',     'haas',       15,   16.0, 0,  0),
        ('ds_2024_16', 2024, 'alexander_albon',     'williams',   16,   12.0, 0,  0),
        ('ds_2024_17', 2024, 'daniel_ricciardo',    'rb',         17,   12.0, 0,  0),
        ('ds_2024_18', 2024, 'franco_colapinto',    'williams',   18,    5.0, 0,  0),
        ('ds_2024_19', 2024, 'liam_lawson',         'rb',         19,    4.0, 0,  0),
        ('ds_2024_20', 2024, 'zhou_guanyu',         'sauber',     20,    4.0, 0,  0),
        ('ds_2024_21', 2024, 'valtteri_bottas',     'sauber',     21,    0.0, 0,  0),
        ('ds_2024_22', 2024, 'logan_sargeant',      'williams',   22,    0.0, 0,  0),

        # 2023 driver standings
        ('ds_2023_1',  2023, 'max_verstappen',    'red_bull',    1,  575.0, 19, 21),
        ('ds_2023_2',  2023, 'sergio_perez',      'red_bull',    2,  285.0,  2,  9),
        ('ds_2023_3',  2023, 'lewis_hamilton',    'mercedes',    3,  234.0,  0,  6),
        ('ds_2023_4',  2023, 'fernando_alonso',   'aston_martin',4,  206.0,  0,  8),
        ('ds_2023_5',  2023, 'charles_leclerc',   'ferrari',     5,  206.0,  0,  6),
        ('ds_2023_6',  2023, 'lando_norris',      'mclaren',     6,  205.0,  0,  7),
        ('ds_2023_7',  2023, 'carlos_sainz',      'ferrari',     7,  200.0,  1,  3),
        ('ds_2023_8',  2023, 'george_russell',    'mercedes',    8,  175.0,  0,  2),
        ('ds_2023_9',  2023, 'oscar_piastri',     'mclaren',     9,   97.0,  0,  2),
        ('ds_2023_10', 2023, 'lance_stroll',      'aston_martin',10,  74.0,  0,  0),
        ('ds_2023_11', 2023, 'pierre_gasly',      'alpine',     11,   62.0,  0,  1),
        ('ds_2023_12', 2023, 'esteban_ocon',      'alpine',     12,   58.0,  0,  1),
        ('ds_2023_13', 2023, 'alexander_albon',   'williams',   13,   27.0,  0,  0),
        ('ds_2023_14', 2023, 'yuki_tsunoda',      'rb',         14,   17.0,  0,  0),
        ('ds_2023_15', 2023, 'valtteri_bottas',   'sauber',     15,   10.0,  0,  0),
        ('ds_2023_16', 2023, 'nico_hulkenberg',   'haas',       16,    9.0,  0,  0),
        ('ds_2023_17', 2023, 'daniel_ricciardo',  'rb',         17,    6.0,  0,  0),
        ('ds_2023_18', 2023, 'zhou_guanyu',       'sauber',     18,    6.0,  0,  0),
        ('ds_2023_19', 2023, 'kevin_magnussen',   'haas',       19,    3.0,  0,  0),
        ('ds_2023_20', 2023, 'liam_lawson',       'rb',         20,    2.0,  0,  0),
        ('ds_2023_21', 2023, 'logan_sargeant',    'williams',   21,    1.0,  0,  0),
        ('ds_2023_22', 2023, 'nyck_de_vries',     'rb',         22,    0.0,  0,  0),
    ]
    conn.executemany("INSERT OR REPLACE INTO driver_standings VALUES (?, ?, ?, ?, ?, ?, ?, ?)", driver_standings)

    constructor_standings = [
        ('cs_2024_1',  2024, 'mclaren',      1, 666.0, 6, 20),
        ('cs_2024_2',  2024, 'ferrari',      2, 652.0, 5, 20),
        ('cs_2024_3',  2024, 'red_bull',     3, 589.0, 9, 18),
        ('cs_2024_4',  2024, 'mercedes',     4, 468.0, 4,  9),
        ('cs_2024_5',  2024, 'aston_martin', 5,  94.0, 0,  0),
        ('cs_2024_6',  2024, 'alpine',       6,  65.0, 0,  2),
        ('cs_2024_7',  2024, 'haas',         7,  58.0, 0,  0),
        ('cs_2024_8',  2024, 'rb',           8,  46.0, 0,  0),
        ('cs_2024_9',  2024, 'williams',     9,  17.0, 0,  0),
        ('cs_2024_10', 2024, 'sauber',      10,   4.0, 0,  0),

        # 2023 constructor standings
        ('cs_2023_1',  2023, 'red_bull',     1, 860.0, 21, 30),
        ('cs_2023_2',  2023, 'mercedes',     2, 409.0,  0,  8),
        ('cs_2023_3',  2023, 'ferrari',      3, 406.0,  1,  9),
        ('cs_2023_4',  2023, 'mclaren',      4, 302.0,  0,  9),
        ('cs_2023_5',  2023, 'aston_martin', 5, 280.0,  0,  8),
        ('cs_2023_6',  2023, 'alpine',       6, 120.0,  0,  2),
        ('cs_2023_7',  2023, 'williams',     7,  28.0,  0,  0),
        ('cs_2023_8',  2023, 'rb',           8,  25.0,  0,  0),
        ('cs_2023_9',  2023, 'sauber',       9,  16.0,  0,  0),
        ('cs_2023_10', 2023, 'haas',        10,  12.0,  0,  0),
    ]
    conn.executemany("INSERT OR REPLACE INTO constructor_standings VALUES (?, ?, ?, ?, ?, ?, ?)", constructor_standings)


def _seed_monza_2024(conn) -> None:
    results = [
        _result('res_m1',  '2024_16_monza', 'charles_leclerc',  'ferrari',     4,  1, '1',  25.0, 53, 'Finished',        5067272, '1:24:27.272',  'Leader',     '+0.000',     3, '1:22.432', 253.1, 1),
        _result('res_m2',  '2024_16_monza', 'oscar_piastri',     'mclaren',     2,  2, '2',  18.0, 53, 'Finished',        5069936, '+2.664',        '+2.664',     '+2.664',     2, '1:21.844', 254.9, 2),
        _result('res_m3',  '2024_16_monza', 'lando_norris',      'mclaren',     1,  3, '3',  16.0, 53, 'Finished',        5073425, '+6.153',        '+6.153',     '+3.489',     1, '1:21.432', 256.2, 2),
        _result('res_m4',  '2024_16_monza', 'carlos_sainz',      'ferrari',     5,  4, '4',  12.0, 53, 'Finished',        5082893, '+15.621',       '+15.621',    '+9.468',     5, '1:22.610', 252.5, 1),
        _result('res_m5',  '2024_16_monza', 'lewis_hamilton',    'mercedes',    6,  5, '5',  10.0, 53, 'Finished',        5090092, '+22.820',       '+22.820',    '+7.199',     4, '1:22.589', 252.6, 2),
        _result('res_m6',  '2024_16_monza', 'max_verstappen',    'red_bull',    7,  6, '6',   8.0, 53, 'Finished',        5105214, '+37.942',       '+37.942',    '+15.122',    6, '1:22.756', 252.1, 2),
        _result('res_m7',  '2024_16_monza', 'george_russell',    'mercedes',    3,  7, '7',   6.0, 53, 'Finished',        5107012, '+39.740',       '+39.740',    '+1.798',     7, '1:22.845', 251.8, 2),
        _result('res_m8',  '2024_16_monza', 'sergio_perez',      'red_bull',    8,  8, '8',   4.0, 53, 'Finished',        5121413, '+54.141',       '+54.141',    '+14.401',    8, '1:23.011', 251.3, 2),
        _result('res_m9',  '2024_16_monza', 'alexander_albon',   'williams',    9,  9, '9',   2.0, 53, 'Finished',        5134728, '+1:07.456',     '+1:07.456',  '+13.315',   11, '1:23.765', 249.1, 1),
        _result('res_m10', '2024_16_monza', 'kevin_magnussen',   'haas',       13, 10, '10',  1.0, 53, 'Finished',        5135574, '+1:08.302',     '+1:08.302',  '+0.846',     9, '1:23.411', 250.1, 1),
        _result('res_m11', '2024_16_monza', 'fernando_alonso',   'aston_martin',11, 11, '11', 0.0, 53, 'Finished',        5135767, '+1:08.495',     '+1:08.495',  '+0.193',    10, '1:23.512', 249.8, 2),
        _result('res_m12', '2024_16_monza', 'franco_colapinto',  'williams',   18, 12, '12',  0.0, 53, 'Finished',        5148580, '+1:21.308',     '+1:21.308',  '+12.813',   12, '1:23.820', 248.9, 1),
        _result('res_m13', '2024_16_monza', 'daniel_ricciardo',  'rb',         12, 13, '13',  0.0, 53, 'Finished',        5150624, '+1:23.352',     '+1:23.352',  '+2.044',    13, '1:23.990', 248.4, 2),
        _result('res_m14', '2024_16_monza', 'esteban_ocon',      'alpine',     15, 14, '14',  0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+1 Lap',    14, '1:24.120', 248.0, 1),
        _result('res_m15', '2024_16_monza', 'pierre_gasly',      'alpine',     14, 15, '15',  0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+1.120',    15, '1:24.215', 247.7, 2),
        _result('res_m16', '2024_16_monza', 'valtteri_bottas',   'sauber',     19, 16, '16',  0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+4.550',    16, '1:24.340', 247.3, 1),
        _result('res_m17', '2024_16_monza', 'nico_hulkenberg',   'haas',       10, 17, '17',  0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+6.230',    17, '1:24.410', 247.1, 2),
        _result('res_m18', '2024_16_monza', 'zhou_guanyu',       'sauber',     20, 18, '18',  0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+10.450',   18, '1:24.780', 246.0, 2),
        _result('res_m19', '2024_16_monza', 'lance_stroll',      'aston_martin',17, 19, '19', 0.0, 52, '+1 Lap',          None,    '+1 Lap',        '+1 Lap',     '+12.110',   19, '1:24.890', 245.7, 3),
        _result('res_m20', '2024_16_monza', 'yuki_tsunoda',      'rb',         16, None,'DNF', 0.0,  7, 'Collision damage',None,    None,            'DNF',        'DNF',       None, None,      None,  0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_m_lec_1', '2024_16_monza', 'charles_leclerc', 1, 'MEDIUM',  1, 15, 15, 0),
        ('st_m_lec_2', '2024_16_monza', 'charles_leclerc', 2, 'HARD',   16, 53, 38, 0),
        ('st_m_pia_1', '2024_16_monza', 'oscar_piastri',   1, 'MEDIUM',  1, 16, 16, 0),
        ('st_m_pia_2', '2024_16_monza', 'oscar_piastri',   2, 'HARD',   17, 38, 22, 0),
        ('st_m_pia_3', '2024_16_monza', 'oscar_piastri',   3, 'HARD',   39, 53, 15, 0),
        ('st_m_nor_1', '2024_16_monza', 'lando_norris',    1, 'MEDIUM',  1, 14, 14, 0),
        ('st_m_nor_2', '2024_16_monza', 'lando_norris',    2, 'HARD',   15, 32, 18, 0),
        ('st_m_nor_3', '2024_16_monza', 'lando_norris',    3, 'HARD',   33, 53, 21, 0),
        ('st_m_sai_1', '2024_16_monza', 'carlos_sainz',    1, 'MEDIUM',  1, 19, 19, 0),
        ('st_m_sai_2', '2024_16_monza', 'carlos_sainz',    2, 'HARD',   20, 53, 34, 0),
        ('st_m_ham_1', '2024_16_monza', 'lewis_hamilton',  1, 'MEDIUM',  1, 15, 15, 0),
        ('st_m_ham_2', '2024_16_monza', 'lewis_hamilton',  2, 'HARD',   16, 37, 22, 0),
        ('st_m_ham_3', '2024_16_monza', 'lewis_hamilton',  3, 'HARD',   38, 53, 16, 0),
        ('st_m_ver_1', '2024_16_monza', 'max_verstappen',  1, 'HARD',    1, 23, 23, 0),
        ('st_m_ver_2', '2024_16_monza', 'max_verstappen',  2, 'HARD',   24, 41, 18, 0),
        ('st_m_ver_3', '2024_16_monza', 'max_verstappen',  3, 'MEDIUM', 42, 53, 12, 0),
        ('st_m_rus_1', '2024_16_monza', 'george_russell',  1, 'MEDIUM',  1, 11, 11, 0),
        ('st_m_rus_2', '2024_16_monza', 'george_russell',  2, 'HARD',   12, 33, 22, 0),
        ('st_m_rus_3', '2024_16_monza', 'george_russell',  3, 'HARD',   34, 53, 20, 0),
        ('st_m_per_1', '2024_16_monza', 'sergio_perez',    1, 'HARD',    1, 24, 24, 0),
        ('st_m_per_2', '2024_16_monza', 'sergio_perez',    2, 'MEDIUM', 25, 42, 18, 0),
        ('st_m_per_3', '2024_16_monza', 'sergio_perez',    3, 'HARD',   43, 53, 11, 0),
        ('st_m_alb_1', '2024_16_monza', 'alexander_albon', 1, 'MEDIUM',  1, 16, 16, 0),
        ('st_m_alb_2', '2024_16_monza', 'alexander_albon', 2, 'HARD',   17, 53, 37, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    pit_stops = [
        ('pit_m1',  '2024_16_monza', 'george_russell',   1, 11, 28.5, 9.8, 'MEDIUM', 'HARD'),
        ('pit_m2',  '2024_16_monza', 'lando_norris',     1, 14, 21.8, 3.1, 'MEDIUM', 'HARD'),
        ('pit_m3',  '2024_16_monza', 'charles_leclerc',  1, 15, 21.4, 2.7, 'MEDIUM', 'HARD'),
        ('pit_m4',  '2024_16_monza', 'lewis_hamilton',   1, 15, 21.6, 2.9, 'MEDIUM', 'HARD'),
        ('pit_m5',  '2024_16_monza', 'oscar_piastri',    1, 16, 21.3, 2.6, 'MEDIUM', 'HARD'),
        ('pit_m6',  '2024_16_monza', 'carlos_sainz',     1, 19, 21.5, 2.8, 'MEDIUM', 'HARD'),
        ('pit_m7',  '2024_16_monza', 'max_verstappen',   1, 23, 25.1, 6.2, 'HARD',   'HARD'),
        ('pit_m8',  '2024_16_monza', 'sergio_perez',     1, 24, 22.1, 3.0, 'HARD',   'MEDIUM'),
        ('pit_m9',  '2024_16_monza', 'lando_norris',     2, 32, 21.9, 3.2, 'HARD',   'HARD'),
        ('pit_m10', '2024_16_monza', 'george_russell',   2, 33, 21.5, 2.8, 'HARD',   'HARD'),
        ('pit_m11', '2024_16_monza', 'lewis_hamilton',   2, 37, 21.3, 2.5, 'HARD',   'HARD'),
        ('pit_m12', '2024_16_monza', 'oscar_piastri',    2, 38, 21.2, 2.4, 'HARD',   'HARD'),
        ('pit_m13', '2024_16_monza', 'max_verstappen',   2, 41, 21.4, 2.6, 'HARD',   'MEDIUM'),
    ]
    conn.executemany("INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pit_stops)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_monza_2024', '2024_16_monza', 'RACE', 30.5, 52.8, 38.2, 1014.2, 2.4, 185, false)
    """)


def _seed_silverstone_2024(conn) -> None:
    results = [
        _result('res_s1',  '2024_12_silverstone', 'lewis_hamilton',  'mercedes',    2,  1, '1',  25.0, 52, 'Finished',      4947271, '1:22:27.059', 'Leader',    '+0.000',    3, '1:28.450', 239.5, 2),
        _result('res_s2',  '2024_12_silverstone', 'max_verstappen',  'red_bull',    4,  2, '2',  18.0, 52, 'Finished',      4948742, '+1.465',      '+1.465',    '+1.465',    2, '1:28.320', 239.8, 2),
        _result('res_s3',  '2024_12_silverstone', 'lando_norris',    'mclaren',     3,  3, '3',  15.0, 52, 'Finished',      4954806, '+7.547',      '+7.547',    '+6.082',    4, '1:28.610', 239.1, 2),
        _result('res_s4',  '2024_12_silverstone', 'oscar_piastri',   'mclaren',     5,  4, '4',  12.0, 52, 'Finished',      4959688, '+12.429',     '+12.429',   '+4.882',    5, '1:28.750', 238.7, 2),
        _result('res_s5',  '2024_12_silverstone', 'carlos_sainz',    'ferrari',     7,  5, '5',  11.0, 52, 'Finished',      4994577, '+47.318',     '+47.318',   '+34.889',   1, '1:28.293', 240.0, 3),
        _result('res_s6',  '2024_12_silverstone', 'nico_hulkenberg', 'haas',        6,  6, '6',   8.0, 52, 'Finished',      5002980, '+55.723',     '+55.723',   '+8.405',    8, '1:30.120', 235.1, 2),
        _result('res_s7',  '2024_12_silverstone', 'lance_stroll',    'aston_martin',8,  7, '7',   6.0, 52, 'Finished',      5004928, '+57.769',     '+57.769',   '+2.046',    9, '1:30.340', 234.6, 2),
        _result('res_s8',  '2024_12_silverstone', 'fernando_alonso', 'aston_martin',10, 8, '8',   4.0, 52, 'Finished',      5008434, '+1:01.175',   '+1:01.175', '+3.406',    7, '1:29.890', 235.7, 2),
        _result('res_s9',  '2024_12_silverstone', 'alexander_albon', 'williams',    9,  9, '9',   2.0, 52, 'Finished',      5015646, '+1:08.387',   '+1:08.387', '+7.212',   10, '1:30.560', 234.0, 2),
        _result('res_s10', '2024_12_silverstone', 'yuki_tsunoda',    'rb',         13, 10, '10',  1.0, 52, 'Finished',      5026289, '+1:19.030',   '+1:19.030', '+10.643',  12, '1:30.890', 233.2, 2),
        _result('res_s11', '2024_12_silverstone', 'logan_sargeant',  'williams',   12, 11, '11',  0.0, 52, 'Finished',      5036120, '+1:28.960',   '+1:28.960', '+9.930',   13, '1:31.120', 232.6, 2),
        _result('res_s12', '2024_12_silverstone', 'kevin_magnussen', 'haas',       17, 12, '12',  0.0, 52, 'Finished',      5037415, '+1:30.155',   '+1:30.155', '+1.195',   11, '1:30.740', 233.6, 2),
        _result('res_s13', '2024_12_silverstone', 'daniel_ricciardo','rb',         15, 13, '13',  0.0, 51, '+1 Lap',        None,    '+1 Lap',      '+1 Lap',    '+1 Lap',   14, '1:31.450', 231.8, 2),
        _result('res_s14', '2024_12_silverstone', 'charles_leclerc', 'ferrari',   11, 14, '14',  0.0, 51, '+1 Lap',        None,    '+1 Lap',      '+1 Lap',    '+2.450',    6, '1:29.420', 236.9, 4),
        _result('res_s15', '2024_12_silverstone', 'valtteri_bottas', 'sauber',    16, 15, '15',  0.0, 51, '+1 Lap',        None,    '+1 Lap',      '+1 Lap',    '+12.110',  15, '1:31.880', 230.7, 2),
        _result('res_s16', '2024_12_silverstone', 'esteban_ocon',    'alpine',    18, 16, '16',  0.0, 50, '+2 Laps',       None,    '+2 Laps',     '+2 Laps',   '+1 Lap',   16, '1:32.410', 229.4, 3),
        _result('res_s17', '2024_12_silverstone', 'sergio_perez',    'red_bull',  19, 17, '17',  0.0, 50, '+2 Laps',       None,    '+2 Laps',     '+2 Laps',   '+15.220',  17, '1:32.890', 228.2, 4),
        _result('res_s18', '2024_12_silverstone', 'zhou_guanyu',     'sauber',    14, 18, '18',  0.0, 50, '+2 Laps',       None,    '+2 Laps',     '+2 Laps',   '+20.110',  18, '1:33.400', 227.0, 3),
        _result('res_s19', '2024_12_silverstone', 'george_russell',  'mercedes',   1, None,'DNF', 0.0, 33, 'Water pressure',None,    None,          'DNF',       'DNF',      None, None,     None,  1),
        _result('res_s20', '2024_12_silverstone', 'pierre_gasly',    'alpine',    20, None,'DNS', 0.0,  0, 'Gearbox',       None,    None,          'DNS',       'DNS',      None, None,     None,  0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_s_ham_1', '2024_12_silverstone', 'lewis_hamilton',  1, 'MEDIUM',       1, 19, 19, 0),
        ('st_s_ham_2', '2024_12_silverstone', 'lewis_hamilton',  2, 'INTERMEDIATE', 20, 38, 19, 0),
        ('st_s_ham_3', '2024_12_silverstone', 'lewis_hamilton',  3, 'SOFT',         39, 52, 14, 0),
        ('st_s_ver_1', '2024_12_silverstone', 'max_verstappen',  1, 'MEDIUM',        1, 20, 20, 0),
        ('st_s_ver_2', '2024_12_silverstone', 'max_verstappen',  2, 'INTERMEDIATE', 21, 38, 18, 0),
        ('st_s_ver_3', '2024_12_silverstone', 'max_verstappen',  3, 'HARD',         39, 52, 14, 0),
        ('st_s_nor_1', '2024_12_silverstone', 'lando_norris',    1, 'MEDIUM',        1, 19, 19, 0),
        ('st_s_nor_2', '2024_12_silverstone', 'lando_norris',    2, 'INTERMEDIATE', 20, 39, 20, 0),
        ('st_s_nor_3', '2024_12_silverstone', 'lando_norris',    3, 'SOFT',         40, 52, 13, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_silverstone_2024', '2024_12_silverstone', 'RACE', 16.4, 21.2, 82.5, 1008.4, 5.8, 230, true)
    """)
