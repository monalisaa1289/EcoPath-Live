"""Live weather from Open-Meteo (free, no API key)."""

from __future__ import annotations

from dataclasses import dataclass

import requests

from . import config

CURRENT_FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
    "is_day",
]


@dataclass(frozen=True)
class Weather:
    temperature_c: float
    feels_like_c: float
    humidity_pct: float
    wind_kmh: float
    wind_from_deg: float
    cloud_cover_pct: float
    is_day: bool
    observed_at: str


def parse_weather(payload: dict) -> Weather:
    cur = payload["current"]
    return Weather(
        temperature_c=float(cur["temperature_2m"]),
        feels_like_c=float(cur["apparent_temperature"]),
        humidity_pct=float(cur["relative_humidity_2m"]),
        wind_kmh=float(cur["wind_speed_10m"]),
        wind_from_deg=float(cur["wind_direction_10m"]),
        cloud_cover_pct=float(cur["cloud_cover"]),
        is_day=bool(cur["is_day"]),
        observed_at=str(cur.get("time", "")),
    )


def fetch_weather(lat: float, lon: float) -> Weather:
    params = {
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "current": ",".join(CURRENT_FIELDS),
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }
    resp = requests.get(
        config.OPEN_METEO_URL,
        params=params,
        timeout=config.HTTP_TIMEOUT_S,
        headers={"User-Agent": config.USER_AGENT},
    )
    resp.raise_for_status()
    return parse_weather(resp.json())
