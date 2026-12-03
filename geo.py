"""Small geometry helpers. All distances are in metres."""

from __future__ import annotations

import math
from typing import Iterable, Sequence

EARTH_RADIUS_M = 6_371_000

LatLon = tuple[float, float]

COMPASS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
ARROWS = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"]


def haversine_m(a: LatLon, b: LatLon) -> float:
    """Great-circle distance between two (lat, lon) points."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def bearing_deg(a: LatLon, b: LatLon) -> float:
    """Initial bearing from a to b, 0 = north, 90 = east."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def compass_index(bearing: float) -> int:
    """Index into COMPASS for a bearing (8 sectors of 45 degrees)."""
    return int((bearing + 22.5) // 45) % 8


def to_local_xy(origin: LatLon, p: LatLon) -> tuple[float, float]:
    """Project p to metres east/north of origin. Accurate for short distances."""
    lat0 = math.radians(origin[0])
    x = math.radians(p[1] - origin[1]) * EARTH_RADIUS_M * math.cos(lat0)
    y = math.radians(p[0] - origin[0]) * EARTH_RADIUS_M
    return x, y


def point_segment_distance_m(p: LatLon, a: LatLon, b: LatLon) -> float:
    """Shortest distance from p to the segment a-b."""
    ax, ay = to_local_xy(p, a)
    bx, by = to_local_xy(p, b)
    dx, dy = bx - ax, by - ay
    seg_len2 = dx * dx + dy * dy
    if seg_len2 == 0:
        return math.hypot(ax, ay)
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / seg_len2))
    return math.hypot(ax + t * dx, ay + t * dy)


def distance_to_polyline_m(p: LatLon, line: Sequence[LatLon]) -> float:
    if not line:
        return math.inf
    if len(line) == 1:
        return haversine_m(p, line[0])
    return min(point_segment_distance_m(p, line[i], line[i + 1]) for i in range(len(line) - 1))


def polygon_area_m2(ring: Sequence[LatLon]) -> float:
    """Area of a closed ring using the shoelace formula on a local projection."""
    if len(ring) < 3:
        return 0.0
    origin = ring[0]
    pts = [to_local_xy(origin, p) for p in ring]
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def point_in_polygon(p: LatLon, ring: Sequence[LatLon]) -> bool:
    """Ray-casting test. ring is a list of (lat, lon)."""
    lat, lon = p
    inside = False
    n = len(ring)
    for i in range(n):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[(i + 1) % n]
        if (lat1 > lat) != (lat2 > lat):
            cross_lon = lon1 + (lat - lat1) * (lon2 - lon1) / (lat2 - lat1)
            if lon < cross_lon:
                inside = not inside
    return inside


def centroid(points: Iterable[LatLon]) -> LatLon:
    pts = list(points)
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def nearest_point(p: LatLon, points: Sequence[LatLon]) -> LatLon:
    return min(points, key=lambda q: haversine_m(p, q))
