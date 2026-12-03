"""Place search with OpenStreetMap Nominatim.

Usage policy: at most 1 request per second and an identifying User-Agent.
The Streamlit app caches results, which keeps us well under the limit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import requests

from . import config


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lon: float


def parse_geocode(payload: list) -> Optional[Place]:
    if not payload:
        return None
    top = payload[0]
    full = top.get("display_name", "")
    short = top.get("name") or full.split(",")[0]
    return Place(name=short.strip() or full, lat=float(top["lat"]), lon=float(top["lon"]))


def geocode(query: str) -> Optional[Place]:
    """Return the best match for a place name, or None if nothing matches."""
    q = query.strip()
    if not q:
        return None
    resp = requests.get(
        config.NOMINATIM_URL,
        params={"q": q, "format": "jsonv2", "limit": 1},
        timeout=config.HTTP_TIMEOUT_S,
        headers={"User-Agent": config.USER_AGENT},
    )
    resp.raise_for_status()
    return parse_geocode(resp.json())
