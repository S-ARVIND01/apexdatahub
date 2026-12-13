"""
Extra curated race datasets for 2024:
- Monaco GP (Round 8) - Charles Leclerc victory
- Hungarian GP (Round 13) - Oscar Piastri maiden victory
- Sao Paulo GP / Brazil (Round 21) - Max Verstappen masterclass from P17 in the rain
- Abu Dhabi GP (Round 24) - Lando Norris victory & McLaren Constructors World Championship
"""

def seed_extra_races(conn, result_fn, reconciled):
    for race_id, seed in (
        ("2024_08_monaco", _seed_monaco),
        ("2024_13_hungary", _seed_hungary),
        ("2024_21_brazil", _seed_brazil),
        ("2024_24_abu_dhabi", _seed_abu_dhabi),
    ):
        if race_id not in reconciled:
            seed(conn, result_fn)


def _seed_monaco(conn, _result):
    results = [
        _result('res_mon1', '2024_08_monaco', 'charles_leclerc', 'ferrari',     1, 1, '1', 25.0, 78, 'Finished', 8557342, '2:23:15.554', 'Leader', '+0.000', 3, '1:14.320', 161.4, 0),
        _result('res_mon2', '2024_08_monaco', 'oscar_piastri',   'mclaren',     2, 2, '2', 18.0, 78, 'Finished', 8564494, '+7.152', '+7.152', '+7.152', 4, '1:14.450', 161.1, 0),
        _result('res_mon3', '2024_08_monaco', 'carlos_sainz',    'ferrari',     3, 3, '3', 15.0, 78, 'Finished', 8564927, '+7.585', '+7.585', '+0.433', 5, '1:14.510', 161.0, 0),
        _result('res_mon4', '2024_08_monaco', 'lando_norris',    'mclaren',     4, 4, '4', 12.0, 78, 'Finished', 8566002, '+8.650', '+8.650', '+1.065', 2, '1:14.280', 161.5, 0),
        _result('res_mon5', '2024_08_monaco', 'george_russell',  'mercedes',    5, 5, '5', 10.0, 78, 'Finished', 8570651, '+13.309', '+13.309', '+4.659', 7, '1:14.890', 160.2, 0),
        _result('res_mon6', '2024_08_monaco', 'max_verstappen',  'red_bull',    6, 6, '6', 8.0, 78, 'Finished', 8571180, '+13.838', '+13.838', '+0.529', 6, '1:14.650', 160.7, 1),
        _result('res_mon7', '2024_08_monaco', 'lewis_hamilton',  'mercedes',    7, 7, '7', 7.0, 78, 'Finished', 8606450, '+49.108', '+49.108', '+35.270', 1, '1:14.165', 161.8, 1),
        _result('res_mon8', '2024_08_monaco', 'yuki_tsunoda',    'rb',          8, 8, '8', 4.0, 77, '+1 Lap', None, '+1 Lap', '+1 Lap', '+1 Lap', 8, '1:15.240', 159.5, 0),
        _result('res_mon9', '2024_08_monaco', 'alexander_albon', 'williams',    9, 9, '9', 2.0, 77, '+1 Lap', None, '+1 Lap', '+1 Lap', '+4.520', 9, '1:15.650', 158.6, 0),
        _result('res_mon10','2024_08_monaco', 'pierre_gasly',    'alpine',      10,10,'10',1.0, 77, '+1 Lap', None, '+1 Lap', '+1 Lap', '+5.110', 10,'1:15.890', 158.1, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_mon_lec_1', '2024_08_monaco', 'charles_leclerc', 1, 'HARD', 1, 78, 78, 0),
        ('st_mon_pia_1', '2024_08_monaco', 'oscar_piastri',   1, 'HARD', 1, 78, 78, 0),
        ('st_mon_sai_1', '2024_08_monaco', 'carlos_sainz',    1, 'HARD', 1, 78, 78, 0),
        ('st_mon_nor_1', '2024_08_monaco', 'lando_norris',    1, 'HARD', 1, 78, 78, 0),
        ('st_mon_rus_1', '2024_08_monaco', 'george_russell',  1, 'MEDIUM', 1, 78, 78, 0),
        ('st_mon_ver_1', '2024_08_monaco', 'max_verstappen',  1, 'HARD', 1, 52, 52, 0),
        ('st_mon_ver_2', '2024_08_monaco', 'max_verstappen',  2, 'HARD', 53, 78, 26, 0),
        ('st_mon_ham_1', '2024_08_monaco', 'lewis_hamilton',  1, 'HARD', 1, 51, 51, 0),
        ('st_mon_ham_2', '2024_08_monaco', 'lewis_hamilton',  2, 'HARD', 52, 78, 27, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    pit_stops = [
        ('pit_mon1', '2024_08_monaco', 'lewis_hamilton', 1, 51, 23.4, 2.8, 'HARD', 'HARD'),
        ('pit_mon2', '2024_08_monaco', 'max_verstappen', 1, 52, 22.9, 2.5, 'HARD', 'HARD'),
    ]
    conn.executemany("INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pit_stops)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_monaco_2024', '2024_08_monaco', 'RACE', 22.1, 48.3, 56.0, 1016.0, 1.8, 120, false)
    """)


def _seed_hungary(conn, _result):
    results = [
        _result('res_hun1', '2024_13_hungary', 'oscar_piastri',   'mclaren',     2, 1, '1', 25.0, 70, 'Finished', 5881989, '1:38:01.989', 'Leader', '+0.000', 2, '1:20.450', 196.2, 2),
        _result('res_hun2', '2024_13_hungary', 'lando_norris',    'mclaren',     1, 2, '2', 18.0, 70, 'Finished', 5884130, '+2.141', '+2.141', '+2.141', 3, '1:20.580', 195.9, 2),
        _result('res_hun3', '2024_13_hungary', 'lewis_hamilton',  'mercedes',    5, 3, '3', 15.0, 70, 'Finished', 5896869, '+14.880', '+14.880', '+12.739', 4, '1:20.910', 195.1, 2),
        _result('res_hun4', '2024_13_hungary', 'charles_leclerc', 'ferrari',     6, 4, '4', 12.0, 70, 'Finished', 5901675, '+19.686', '+19.686', '+4.806', 5, '1:21.050', 194.8, 2),
        _result('res_hun5', '2024_13_hungary', 'max_verstappen',  'red_bull',    3, 5, '5', 10.0, 70, 'Finished', 5903338, '+21.349', '+21.349', '+1.663', 6, '1:21.120', 194.6, 2),
        _result('res_hun6', '2024_13_hungary', 'carlos_sainz',    'ferrari',     4, 6, '6', 8.0,  70, 'Finished', 5905062, '+23.073', '+23.073', '+1.724', 7, '1:21.280', 194.2, 2),
        _result('res_hun7', '2024_13_hungary', 'sergio_perez',    'red_bull',   16, 7, '7', 6.0,  70, 'Finished', 5921428, '+39.439', '+39.439', '+16.366', 8, '1:21.490', 193.7, 2),
        _result('res_hun8', '2024_13_hungary', 'george_russell',  'mercedes',   17, 8, '8', 5.0,  70, 'Finished', 5924357, '+42.368', '+42.368', '+2.929', 1, '1:20.305', 196.5, 2),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_hun_pia_1', '2024_13_hungary', 'oscar_piastri',  1, 'MEDIUM', 1, 18, 18, 0),
        ('st_hun_pia_2', '2024_13_hungary', 'oscar_piastri',  2, 'HARD',   19, 47, 29, 0),
        ('st_hun_pia_3', '2024_13_hungary', 'oscar_piastri',  3, 'MEDIUM', 48, 70, 23, 0),
        ('st_hun_nor_1', '2024_13_hungary', 'lando_norris',   1, 'MEDIUM', 1, 17, 17, 0),
        ('st_hun_nor_2', '2024_13_hungary', 'lando_norris',   2, 'HARD',   18, 45, 28, 0),
        ('st_hun_nor_3', '2024_13_hungary', 'lando_norris',   3, 'MEDIUM', 46, 70, 25, 0),
        ('st_hun_ham_1', '2024_13_hungary', 'lewis_hamilton', 1, 'MEDIUM', 1, 16, 16, 0),
        ('st_hun_ham_2', '2024_13_hungary', 'lewis_hamilton', 2, 'HARD',   17, 40, 24, 0),
        ('st_hun_ham_3', '2024_13_hungary', 'lewis_hamilton', 3, 'HARD',   41, 70, 30, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    pit_stops = [
        ('pit_hun1', '2024_13_hungary', 'lewis_hamilton', 1, 16, 21.6, 2.7, 'MEDIUM', 'HARD'),
        ('pit_hun2', '2024_13_hungary', 'lando_norris',   1, 17, 21.4, 2.5, 'MEDIUM', 'HARD'),
        ('pit_hun3', '2024_13_hungary', 'oscar_piastri',  1, 18, 21.3, 2.4, 'MEDIUM', 'HARD'),
        ('pit_hun4', '2024_13_hungary', 'lewis_hamilton', 2, 40, 21.8, 2.9, 'HARD',   'HARD'),
        ('pit_hun5', '2024_13_hungary', 'lando_norris',   2, 45, 21.2, 2.3, 'HARD',   'MEDIUM'),
        ('pit_hun6', '2024_13_hungary', 'oscar_piastri',  2, 47, 21.5, 2.6, 'HARD',   'MEDIUM'),
    ]
    conn.executemany("INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pit_stops)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_hungary_2024', '2024_13_hungary', 'RACE', 32.5, 54.0, 31.0, 1009.0, 3.1, 90, false)
    """)


def _seed_brazil(conn, _result):
    results = [
        _result('res_brz1', '2024_21_brazil', 'max_verstappen',  'red_bull',   17, 1, '1', 26.0, 69, 'Finished', 7604779, '2:06:44.779', 'Leader', '+0.000', 1, '1:20.472', 192.8, 2),
        _result('res_brz2', '2024_21_brazil', 'esteban_ocon',    'alpine',      4, 2, '2', 18.0, 69, 'Finished', 7624208, '+19.429', '+19.429', '+19.429', 4, '1:21.850', 189.5, 1),
        _result('res_brz3', '2024_21_brazil', 'pierre_gasly',    'alpine',     13, 3, '3', 15.0, 69, 'Finished', 7627311, '+22.532', '+22.532', '+3.103', 5, '1:22.010', 189.1, 1),
        _result('res_brz4', '2024_21_brazil', 'george_russell',  'mercedes',    2, 4, '4', 12.0, 69, 'Finished', 7628040, '+23.261', '+23.261', '+0.729', 3, '1:21.650', 190.0, 2),
        _result('res_brz5', '2024_21_brazil', 'charles_leclerc', 'ferrari',     6, 5, '5', 10.0, 69, 'Finished', 7634956, '+30.177', '+30.177', '+6.916', 6, '1:22.340', 188.4, 2),
        _result('res_brz6', '2024_21_brazil', 'lando_norris',    'mclaren',     1, 6, '6',  8.0, 69, 'Finished', 7636151, '+31.372', '+31.372', '+1.195', 2, '1:21.510', 190.3, 2),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_brz_ver_1', '2024_21_brazil', 'max_verstappen', 1, 'INTERMEDIATE', 1, 31, 31, 0),
        ('st_brz_ver_2', '2024_21_brazil', 'max_verstappen', 2, 'INTERMEDIATE', 32, 69, 38, 0),
        ('st_brz_oco_1', '2024_21_brazil', 'esteban_ocon',   1, 'INTERMEDIATE', 1, 32, 32, 0),
        ('st_brz_oco_2', '2024_21_brazil', 'esteban_ocon',   2, 'INTERMEDIATE', 33, 69, 37, 0),
        ('st_brz_nor_1', '2024_21_brazil', 'lando_norris',   1, 'INTERMEDIATE', 1, 28, 28, 0),
        ('st_brz_nor_2', '2024_21_brazil', 'lando_norris',   2, 'INTERMEDIATE', 29, 69, 41, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    pit_stops = [
        ('pit_brz1', '2024_21_brazil', 'lando_norris',   1, 28, 25.4, 3.5, 'INTERMEDIATE', 'INTERMEDIATE'),
        ('pit_brz2', '2024_21_brazil', 'george_russell', 1, 28, 25.1, 3.2, 'INTERMEDIATE', 'INTERMEDIATE'),
    ]
    conn.executemany("INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pit_stops)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_brazil_2024', '2024_21_brazil', 'RACE', 19.5, 23.8, 96.0, 930.2, 4.5, 140, true)
    """)


def _seed_abu_dhabi(conn, _result):
    results = [
        _result('res_abu1', '2024_24_abu_dhabi', 'lando_norris',    'mclaren',     1, 1, '1', 25.0, 58, 'Finished', 5202654, '1:26:42.654', 'Leader', '+0.000', 2, '1:26.120', 220.7, 1),
        _result('res_abu2', '2024_24_abu_dhabi', 'carlos_sainz',    'ferrari',     3, 2, '2', 18.0, 58, 'Finished', 5208486, '+5.832', '+5.832', '+5.832', 3, '1:26.340', 220.1, 1),
        _result('res_abu3', '2024_24_abu_dhabi', 'charles_leclerc', 'ferrari',    19, 3, '3', 15.0, 58, 'Finished', 5218764, '+16.110', '+16.110', '+10.278', 4, '1:26.490', 219.7, 1),
        _result('res_abu4', '2024_24_abu_dhabi', 'lewis_hamilton',  'mercedes',   16, 4, '4', 12.0, 58, 'Finished', 5221322, '+18.668', '+18.668', '+2.558', 5, '1:26.580', 219.5, 1),
        _result('res_abu5', '2024_24_abu_dhabi', 'george_russell',  'mercedes',    6, 5, '5', 10.0, 58, 'Finished', 5224855, '+22.201', '+22.201', '+3.533', 6, '1:26.710', 219.2, 1),
        _result('res_abu6', '2024_24_abu_dhabi', 'max_verstappen',  'red_bull',    5, 6, '6',  8.0, 58, 'Finished', 5227440, '+24.786', '+24.786', '+2.585', 7, '1:26.890', 218.7, 1),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", results)

    stints = [
        ('st_abu_nor_1', '2024_24_abu_dhabi', 'lando_norris',    1, 'MEDIUM', 1, 23, 23, 0),
        ('st_abu_nor_2', '2024_24_abu_dhabi', 'lando_norris',    2, 'HARD',   24, 58, 35, 0),
        ('st_abu_sai_1', '2024_24_abu_dhabi', 'carlos_sainz',    1, 'MEDIUM', 1, 25, 25, 0),
        ('st_abu_sai_2', '2024_24_abu_dhabi', 'carlos_sainz',    2, 'HARD',   26, 58, 33, 0),
        ('st_abu_lec_1', '2024_24_abu_dhabi', 'charles_leclerc', 1, 'HARD',   1, 34, 34, 0),
        ('st_abu_lec_2', '2024_24_abu_dhabi', 'charles_leclerc', 2, 'MEDIUM', 35, 58, 24, 0),
    ]
    conn.executemany("INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", stints)

    pit_stops = [
        ('pit_abu1', '2024_24_abu_dhabi', 'lando_norris',    1, 23, 21.3, 2.5, 'MEDIUM', 'HARD'),
        ('pit_abu2', '2024_24_abu_dhabi', 'carlos_sainz',    1, 25, 21.5, 2.7, 'MEDIUM', 'HARD'),
        ('pit_abu3', '2024_24_abu_dhabi', 'charles_leclerc', 1, 34, 21.2, 2.4, 'HARD',   'MEDIUM'),
    ]
    conn.executemany("INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", pit_stops)

    conn.execute("""
        INSERT OR REPLACE INTO weather_records VALUES
        ('w_abudhabi_2024', '2024_24_abu_dhabi', 'RACE', 26.8, 32.1, 62.0, 1015.5, 3.2, 310, false)
    """)
