"""
Shared row-mapping utilities for DuckDB query results.

DuckDB's fetchone/fetchall return plain tuples.  Rather than scattering
magic positional indices (r[0], r[21], …) across every service method,
this module provides:

  - ``col_map(cursor)``    — build a {column_name: index} dict from a cursor
  - ``build_circuit``      — CircuitOut from a named-column row dict
  - ``build_driver``       — Optional[DriverOut] from a named-column row dict
  - ``build_constructor``  — Optional[ConstructorOut] from a named-column row dict
  - ``build_race_summary`` — RaceSummaryOut from a named-column row dict

Usage in a service method::

    cursor = conn.execute(QUERY, [param])
    columns = col_map(cursor)
    for raw in cursor.fetchall():
        row = {k: raw[v] for k, v in columns.items()}
        result = build_race_summary(row)
"""
from typing import Any, Optional

from backend.src.schemas.f1_schemas import (
    CircuitOut,
    ConstructorOut,
    DriverOut,
    RaceSummaryOut,
)


def col_map(cursor: Any) -> dict[str, int]:
    """Return ``{column_name: positional_index}`` from a DuckDB cursor description."""
    return {desc[0]: idx for idx, desc in enumerate(cursor.description)}


def build_circuit(row: dict[str, Any]) -> CircuitOut:
    return CircuitOut(
        circuit_id=row["circuit_id"] or "unknown",
        circuit_name=row["circuit_name"] or "Grand Prix Circuit",
        country=row["country"] or "",
        city=row["city"] or "",
        length_km=row["length_km"],
        corners=row["corners"],
        drs_zones=row["drs_zones"],
        lap_record_time=row["lap_record_time"],
        lap_record_driver=row["lap_record_driver"],
        lap_record_year=row["lap_record_year"],
    )


def build_driver(row: dict[str, Any], prefix: str = "") -> Optional[DriverOut]:
    """
    Build a DriverOut from ``row``.

    ``prefix`` is prepended to each column name, e.g. ``prefix="winner_"``
    reads ``row["winner_driver_id"]`` instead of ``row["driver_id"]``.
    """
    driver_id_key = f"{prefix}driver_id"
    if not row.get(driver_id_key):
        return None
    return DriverOut(
        driver_id=row[driver_id_key],
        driver_number=row.get(f"{prefix}driver_number"),
        code=row.get(f"{prefix}code") or "",
        first_name=row.get(f"{prefix}first_name") or "",
        last_name=row.get(f"{prefix}last_name") or "",
        full_name=row.get(f"{prefix}full_name") or "",
        nationality=row.get(f"{prefix}nationality") or "",
        team_id=row.get(f"{prefix}team_id"),
    )


def build_constructor(row: dict[str, Any], prefix: str = "") -> Optional[ConstructorOut]:
    """
    Build a ConstructorOut from ``row``.

    ``prefix`` works the same as in ``build_driver``.
    """
    constructor_id_key = f"{prefix}constructor_id"
    if not row.get(constructor_id_key):
        return None
    return ConstructorOut(
        constructor_id=row[constructor_id_key],
        name=row.get(f"{prefix}name") or "",
        full_name=row.get(f"{prefix}full_name") or "",
        nationality=row.get(f"{prefix}nationality") or "",
        color_hex=row.get(f"{prefix}color_hex") or "#CCCCCC",
        secondary_color_hex=row.get(f"{prefix}secondary_color_hex"),
    )


def build_race_summary(row: dict[str, Any]) -> RaceSummaryOut:
    """
    Assemble a RaceSummaryOut from a fully-joined race row.

    Expected column aliases (produced by the canonical race JOIN query):
        race.*          — unprefixed race columns
        circuit.*       — unprefixed circuit columns
        winner_*        — winner driver columns (winner_driver_id, winner_code, …)
        wteam_*         — winner constructor columns
        fl_*            — fastest-lap driver columns
        pole_*          — pole driver columns
    """
    circuit = build_circuit(row)

    winner = build_driver(row, prefix="winner_")
    winning_team = build_constructor(row, prefix="wteam_")
    fastest_lap_driver = build_driver(row, prefix="fl_")
    pole_driver = build_driver(row, prefix="pole_")

    return RaceSummaryOut(
        race_id=row["race_id"],
        season_year=row["season_year"],
        round_number=row["round_number"],
        race_name=row["race_name"],
        race_date=str(row["race_date"]),
        circuit=circuit,
        laps_total=row["laps_total"],
        winner=winner,
        winning_team=winning_team,
        fastest_lap_driver=fastest_lap_driver,
        fastest_lap_time=row.get("fastest_lap_time"),
        pole_driver=pole_driver,
        pole_lap_time=row.get("pole_lap_time"),
        weather_summary=row.get("weather_summary"),
        status=row.get("status") or "COMPLETED",
    )
