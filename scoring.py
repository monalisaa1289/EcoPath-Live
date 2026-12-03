"""Shade, breeze, calm and overall comfort scores.

These are transparent heuristics, not a validated thermal-comfort model.
Every weight lives in config.py so it can be tuned and evaluated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import config
from .geo import LatLon, bearing_deg, compass_index, haversine_m
from .places import Spot
from .weather import Weather


@dataclass
class RankedSpot:
    spot: Spot
    shade: float
    breeze: float
    calm: float
    comfort: float
    distance_m: float
    bearing: float
    direction_idx: int
    walk_min: int

    @property
    def calm_label(self) -> str:
        if self.calm >= 70:
            return "Calm"
        if self.calm >= 40:
            return "Moderate"
        return "Busy"

    @property
    def shade_label(self) -> str:
        if self.shade >= 70:
            return "High shade"
        if self.shade >= 50:
            return "Medium shade"
        return "Low shade"


def shade_score(spot: Spot) -> float:
    base = config.SHADE_BASE_BY_KIND.get(spot.kind, 40)
    if spot.kind == "tree_cluster":
        tree_bonus = min(config.SHADE_TREE_BONUS_CAP, (spot.tree_count - config.TREE_CLUSTER_MIN_TREES) * config.SHADE_PER_TREE)
    else:
        tree_bonus = min(config.SHADE_TREE_BONUS_CAP, spot.tree_count * config.SHADE_PER_TREE)
    if spot.area_m2 >= 20_000:
        size_bonus = 15
    elif spot.area_m2 >= 5_000:
        size_bonus = 10
    elif spot.area_m2 >= 1_000:
        size_bonus = 5
    else:
        size_bonus = 0
    return float(min(100, base + tree_bonus + size_bonus))


def breeze_score(spot: Spot, weather: Weather) -> float:
    wind_part = min(1.0, weather.wind_kmh / config.BREEZE_FULL_WIND_KMH) * 70
    exposure = (15 if spot.near_water else 0) + (15 if spot.area_m2 >= 20_000 else 0)
    return float(min(100, wind_part + exposure))


def calm_score(spot: Spot) -> float:
    if math.isinf(spot.road_distance_m):
        return 100.0
    return float(min(100, 100 * spot.road_distance_m / config.CALM_FULL_DISTANCE_M))


def walk_minutes(distance_m: float) -> int:
    return max(1, round(distance_m * config.DETOUR_FACTOR / config.WALK_SPEED_M_PER_MIN))


def rank_spots(
    spots: list[Spot],
    user: LatLon,
    weather: Weather,
    hidden_ids: set[str] | None = None,
) -> list[RankedSpot]:
    """Score every visible spot and return them best first."""
    hidden_ids = hidden_ids or set()
    ranked: list[RankedSpot] = []
    for s in spots:
        if s.id in hidden_ids:
            continue
        d = 0.0 if s.user_inside else haversine_m(user, s.latlon)
        sh, br, ca = shade_score(s), breeze_score(s, weather), calm_score(s)
        comfort = (
            config.W_SHADE * sh
            + config.W_BREEZE * br
            + config.W_CALM * ca
            - config.DISTANCE_PENALTY_PER_100M * d / 100
        )
        b = bearing_deg(user, s.latlon) if d > 0 else 0.0
        ranked.append(
            RankedSpot(
                spot=s,
                shade=sh,
                breeze=br,
                calm=ca,
                comfort=round(comfort, 1),
                distance_m=d,
                bearing=b,
                direction_idx=compass_index(b),
                walk_min=walk_minutes(d),
            )
        )
    ranked.sort(key=lambda r: r.comfort, reverse=True)
    return ranked
