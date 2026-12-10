"""
Weather helper for AgriManage.

Uses two free, no-API-key endpoints from open-meteo.com:
  1. Geocoding API  -> turn a place name ("Coimbatore, Tamil Nadu")
                       into latitude / longitude.
  2. Forecast API   -> current weather for those coordinates.

Everything is done with urllib from the standard library so there are no
extra dependencies to pip-install. Timeouts are short (3.5s) so a slow
network never blocks page render; on any failure we fall back to a
"weather unavailable" placeholder dict instead of crashing the view.
"""

import json
import urllib.parse
import urllib.request
from decimal import Decimal

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 3.5  # seconds — never let weather block the page for long


# ---------------------------------------------------------------------------
# Weather-code -> {icon, label} mapping (WMO codes used by Open-Meteo)
# ---------------------------------------------------------------------------
WMO_CODES = {
    0:  ("☀️",  "Clear sky"),
    1:  ("🌤️", "Mainly clear"),
    2:  ("⛅",  "Partly cloudy"),
    3:  ("☁️",  "Overcast"),
    45: ("🌫️", "Fog"),
    48: ("🌫️", "Depositing rime fog"),
    51: ("🌦️", "Light drizzle"),
    53: ("🌦️", "Moderate drizzle"),
    55: ("🌧️", "Dense drizzle"),
    56: ("🌧️", "Light freezing drizzle"),
    57: ("🌧️", "Dense freezing drizzle"),
    61: ("🌧️", "Slight rain"),
    63: ("🌧️", "Moderate rain"),
    65: ("🌧️", "Heavy rain"),
    66: ("🌧️", "Light freezing rain"),
    67: ("🌧️", "Heavy freezing rain"),
    71: ("🌨️", "Slight snow fall"),
    73: ("🌨️", "Moderate snow fall"),
    75: ("❄️",  "Heavy snow fall"),
    77: ("🌨️", "Snow grains"),
    80: ("🌧️", "Slight rain showers"),
    81: ("🌧️", "Moderate rain showers"),
    82: ("⛈️",  "Violent rain showers"),
    85: ("🌨️", "Slight snow showers"),
    86: ("❄️",  "Heavy snow showers"),
    95: ("⛈️",  "Thunderstorm"),
    96: ("⛈️",  "Thunderstorm with slight hail"),
    99: ("⛈️",  "Thunderstorm with heavy hail"),
}


def _get_json(url, params):
    """GET a JSON response or return None on any failure."""
    full = url + "?" + urllib.parse.urlencode(params)
    try:
        req = urllib.request.Request(
            full, headers={"User-Agent": "AgriManage/1.0"}
        )
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        # Network down, timeout, bad JSON, etc. — caller handles None.
        return None


def geocode(place_name):
    """Return (latitude, longitude, display_name) for a place name, or None.

    >>> geocode("Coimbatore, Tamil Nadu")
    (Decimal('11.0046'), Decimal('76.9613'), 'Coimbatore, Tamil Nadu, India')
    """
    data = _get_json(GEOCODE_URL, {"name": place_name, "count": 1, "language": "en"})
    if not data or not data.get("results"):
        return None
    hit = data["results"][0]
    return (
        Decimal(str(hit["latitude"])),
        Decimal(str(hit["longitude"])),
        hit.get("name", place_name)
        + (", " + hit.get("admin1") if hit.get("admin1") else "")
        + (", " + hit.get("country") if hit.get("country") else ""),
    )


def get_weather(latitude, longitude, location_name="Your farm"):
    """Return a weather dict for the given coordinates.

    Always returns a dict (never raises); on failure, returns an
    "unavailable" placeholder so the template can render gracefully.
    """
    if latitude is None or longitude is None:
        return _unavailable(location_name)

    data = _get_json(FORECAST_URL, {
        "latitude": str(latitude),
        "longitude": str(longitude),
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,weather_code,wind_speed_10m,wind_direction_10m"
        ),
        "daily": "precipitation_probability_max,uv_index_max",
        "timezone": "auto",
        "forecast_days": 1,
    })
    if not data or "current" not in data:
        return _unavailable(location_name)

    cur = data["current"]
    wmo = cur.get("weather_code", 0)
    icon, label = WMO_CODES.get(wmo, ("🌡️", "Unknown"))

    daily = data.get("daily", {})
    rain_prob = (daily.get("precipitation_probability_max") or [0])[0]
    uv = (daily.get("uv_index_max") or [0])[0]

    return {
        "available": True,
        "icon": icon,
        "temp": round(cur.get("temperature_2m", 0)),
        "feels_like": round(cur.get("apparent_temperature", 0)),
        "condition": label,
        "humidity": round(cur.get("relative_humidity_2m", 0)),
        "wind": round(cur.get("wind_speed_10m", 0)),
        "wind_dir": round(cur.get("wind_direction_10m", 0)),
        "rain": round(rain_prob),
        "uv": round(uv, 1),
        "precip_mm": round(cur.get("precipitation", 0), 1),
        "location": location_name,
    }


def _unavailable(location_name):
    return {
        "available": False,
        "icon": "🌦️",
        "temp": "—",
        "feels_like": "—",
        "condition": "Weather unavailable",
        "humidity": "—",
        "wind": "—",
        "wind_dir": "—",
        "rain": "—",
        "uv": "—",
        "precip_mm": "—",
        "location": location_name,
    }


def weather_for_profile(profile):
    """High-level helper: look up weather for a Profile's land location.

    Uses stored lat/lon if present; otherwise geocodes `land_location`.
    Updates the Profile's lat/lon cache so subsequent calls skip geocoding.
    """
    if not profile or not profile.land_location:
        return _unavailable("Your farm")

    # Reuse cached coordinates if we already have them
    if profile.latitude is not None and profile.longitude is not None:
        return get_weather(
            profile.latitude,
            profile.longitude,
            location_name=profile.land_location,
        )

    # Otherwise geocode, cache, then fetch weather
    geo = geocode(profile.land_location)
    if not geo:
        return _unavailable(profile.land_location)

    lat, lon, display = geo
    # Best-effort cache; never let a save failure break the page
    try:
        profile.latitude = lat
        profile.longitude = lon
        profile.save(update_fields=["latitude", "longitude"])
    except Exception:
        pass

    return get_weather(lat, lon, location_name=display)