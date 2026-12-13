import datetime
from typing import Optional, Dict, Any

CONSTRUCTOR_METADATA: Dict[str, Dict[str, str]] = {
    "red_bull": {
        "constructor_id": "red_bull",
        "name": "Red Bull Racing",
        "full_name": "Oracle Red Bull Racing",
        "nationality": "Austrian",
        "color_hex": "#3671C6",
        "secondary_color_hex": "#FCD800"
    },
    "ferrari": {
        "constructor_id": "ferrari",
        "name": "Ferrari",
        "full_name": "Scuderia Ferrari HP",
        "nationality": "Italian",
        "color_hex": "#E8002D",
        "secondary_color_hex": "#FFF200"
    },
    "mclaren": {
        "constructor_id": "mclaren",
        "name": "McLaren",
        "full_name": "McLaren Formula 1 Team",
        "nationality": "British",
        "color_hex": "#FF8000",
        "secondary_color_hex": "#000000"
    },
    "mercedes": {
        "constructor_id": "mercedes",
        "name": "Mercedes",
        "full_name": "Mercedes-AMG PETRONAS F1 Team",
        "nationality": "German",
        "color_hex": "#27F4D2",
        "secondary_color_hex": "#00A19B"
    },
    "aston_martin": {
        "constructor_id": "aston_martin",
        "name": "Aston Martin",
        "full_name": "Aston Martin Aramco F1 Team",
        "nationality": "British",
        "color_hex": "#229971",
        "secondary_color_hex": "#CEDC00"
    },
    "alpine": {
        "constructor_id": "alpine",
        "name": "Alpine",
        "full_name": "BWT Alpine F1 Team",
        "nationality": "French",
        "color_hex": "#0093CC",
        "secondary_color_hex": "#FF87BC"
    },
    "haas": {
        "constructor_id": "haas",
        "name": "Haas",
        "full_name": "MoneyGram Haas F1 Team",
        "nationality": "American",
        "color_hex": "#B6BABD",
        "secondary_color_hex": "#E6002B"
    },
    "rb": {
        "constructor_id": "rb",
        "name": "RB",
        "full_name": "Visa Cash App RB Formula One Team",
        "nationality": "Italian",
        "color_hex": "#6692FF",
        "secondary_color_hex": "#FFFFFF"
    },
    "williams": {
        "constructor_id": "williams",
        "name": "Williams",
        "full_name": "Williams Racing",
        "nationality": "British",
        "color_hex": "#64C4FF",
        "secondary_color_hex": "#041E42"
    },
    "sauber": {
        "constructor_id": "sauber",
        "name": "Kick Sauber",
        "full_name": "Stake F1 Team Kick Sauber",
        "nationality": "Swiss",
        "color_hex": "#52E252",
        "secondary_color_hex": "#000000"
    }
}

def normalize_constructor_id(team_name: str) -> str:
    """Maps raw FastF1/Ergast team names to standardized constructor IDs."""
    t = str(team_name).lower().strip()
    if "red bull" in t:
        return "red_bull"
    if "ferrari" in t:
        return "ferrari"
    if "mclaren" in t:
        return "mclaren"
    if "mercedes" in t:
        return "mercedes"
    if "aston" in t:
        return "aston_martin"
    if "alpine" in t:
        return "alpine"
    if "haas" in t:
        return "haas"
    if "rb" in t or "alpha" in t or "toro" in t or "cash" in t:
        return "rb"
    if "williams" in t:
        return "williams"
    if "sauber" in t or "stake" in t or "alfa" in t:
        return "sauber"
    return "generic"

def format_timedelta_to_laptime(td: Any) -> Optional[str]:
    """Converts a timedelta or seconds to F1 standard string (e.g., 1:21.432)."""
    if td is None:
        return None
    if isinstance(td, (int, float)):
        seconds = float(td)
    elif isinstance(td, datetime.timedelta):
        seconds = td.total_seconds()
    else:
        try:
            seconds = float(str(td))
        except (ValueError, TypeError):
            return None
            
    if seconds <= 0 or seconds > 600:
        return None
        
    minutes = int(seconds // 60)
    rem_seconds = seconds % 60
    return f"{minutes}:{rem_seconds:06.3f}"
