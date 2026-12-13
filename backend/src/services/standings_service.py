from typing import List
from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import DriverStandingOut, ConstructorStandingOut, DriverOut, ConstructorOut

class StandingsService:
    @staticmethod
    def get_driver_standings(year: int) -> List[DriverStandingOut]:
        with db_session() as conn:
            query = """
                SELECT 
                    ds.id, ds.season_year, ds.position, ds.points, ds.wins, ds.podiums,
                    d.driver_id, d.driver_number, d.code, d.first_name, d.last_name, d.full_name, d.nationality, d.team_id,
                    c.constructor_id, c.name, c.full_name, c.nationality, c.color_hex, c.secondary_color_hex
                FROM driver_standings ds
                JOIN drivers d ON ds.driver_id = d.driver_id
                JOIN constructors c ON ds.constructor_id = c.constructor_id
                WHERE ds.season_year = ?
                ORDER BY ds.position ASC
            """
            rows = conn.execute(query, [year]).fetchall()
            return [
                DriverStandingOut(
                    id=r[0],
                    season_year=r[1],
                    position=r[2],
                    points=float(r[3]),
                    wins=r[4],
                    podiums=r[5],
                    driver=DriverOut(
                        driver_id=r[6],
                        driver_number=r[7],
                        code=r[8] or "",
                        first_name=r[9] or "",
                        last_name=r[10] or "",
                        full_name=r[11] or "",
                        nationality=r[12] or "",
                        team_id=r[13]
                    ),
                    constructor=ConstructorOut(
                        constructor_id=r[14],
                        name=r[15] or "",
                        full_name=r[16] or "",
                        nationality=r[17] or "",
                        color_hex=r[18] or "#CCCCCC",
                        secondary_color_hex=r[19]
                    )
                )
                for r in rows
            ]

    @staticmethod
    def get_constructor_standings(year: int) -> List[ConstructorStandingOut]:
        with db_session() as conn:
            query = """
                SELECT 
                    cs.id, cs.season_year, cs.position, cs.points, cs.wins, cs.podiums,
                    c.constructor_id, c.name, c.full_name, c.nationality, c.color_hex, c.secondary_color_hex
                FROM constructor_standings cs
                JOIN constructors c ON cs.constructor_id = c.constructor_id
                WHERE cs.season_year = ?
                ORDER BY cs.position ASC
            """
            rows = conn.execute(query, [year]).fetchall()
            return [
                ConstructorStandingOut(
                    id=r[0],
                    season_year=r[1],
                    position=r[2],
                    points=float(r[3]),
                    wins=r[4],
                    podiums=r[5],
                    constructor=ConstructorOut(
                        constructor_id=r[6],
                        name=r[7] or "",
                        full_name=r[8] or "",
                        nationality=r[9] or "",
                        color_hex=r[10] or "#CCCCCC",
                        secondary_color_hex=r[11]
                    )
                )
                for r in rows
            ]
