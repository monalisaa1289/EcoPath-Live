"""Find candidate cool spots from OpenStreetMap via the Overpass API.

What we pull around the user:
  * green areas: parks, gardens, nature reserves, woods/forests (with geometry)
  * individual trees and tree rows (shade evidence)
  * major roads (noise evidence)
  * water bodies and beaches (breeze evidence)

OSM coverage varies a lot between cities. Where trees are not mapped,
the shade estimate falls back to the type of green area only.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

import requests

from . import config
from .geo import (
    LatLon,
    centroid,
    distance_to_polyline_m,
    haversine_m,
    nearest_point,
    point_in_polygon,
    polygon_area_m2,
    to_local_xy,
)

MAJOR_ROADS = "motorway|trunk|primary|secondary"


# --------------------------------------------------------------------------
# Data classes
# --------------------------------------------------------------------------
@dataclass
class GreenArea:
    osm_id: str
    kind: str
    name: str
    rings: list[list[LatLon]]
    closed: bool
    area_m2: float


@dataclass
class OsmFeatures:
    green: list[GreenArea] = field(default_factory=list)
    trees: list[LatLon] = field(default_factory=list)
    roads: list[list[LatLon]] = field(default_factory=list)
    water: list[LatLon] = field(default_factory=list)


@dataclass
class Spot:
    id: str
    name: str
    kind: str
    lat: float
    lon: float
    area_m2: float
    tree_count: int
    road_distance_m: float
    near_water: bool
    user_inside: bool = False

    @property
    def latlon(self) -> LatLon:
        return (self.lat, self.lon)


# --------------------------------------------------------------------------
# Overpass
# --------------------------------------------------------------------------
def build_query(lat: float, lon: float, radius_m: int) -> str:
    r = int(radius_m)
    a = f"{lat:.6f},{lon:.6f}"
    return f"""
[out:json][timeout:25];
(
  way["leisure"~"^(park|garden|nature_reserve)$"](around:{r},{a});
  relation["leisure"~"^(park|garden|nature_reserve)$"](around:{r},{a});
  way["natural"="wood"](around:{r},{a});
  relation["natural"="wood"](around:{r},{a});
  way["landuse"="forest"](around:{r},{a});
  relation["landuse"="forest"](around:{r},{a});
  way["natural"="tree_row"](around:{r},{a});
  way["highway"~"^({MAJOR_ROADS})$"](around:{r + 200},{a});
);
out geom;
node["natural"="tree"](around:{r + 100},{a});
out;
(
  way["natural"~"^(water|beach)$"](around:{r + 300},{a});
  relation["natural"="water"](around:{r + 300},{a});
);
out center;
""".strip()


def fetch_overpass(lat: float, lon: float, radius_m: int) -> dict:
    """Query Overpass, trying mirrors in order. Raises the last error if all fail."""
    query = build_query(lat, lon, radius_m)
    last_err: Exception | None = None
    for url in config.OVERPASS_URLS:
        try:
            resp = requests.post(
                url,
                data={"data": query},
                timeout=config.HTTP_TIMEOUT_S + 15,
                headers={"User-Agent": config.USER_AGENT},
            )
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as err:
            last_err = err
    assert last_err is not None
    raise last_err


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
def _geom(points: list[dict]) -> list[LatLon]:
    return [(p["lat"], p["lon"]) for p in points if "lat" in p and "lon" in p]


def _kind(tags: dict) -> str | None:
    if tags.get("access") in {"private", "no"}:
        return None
    leisure = tags.get("leisure")
    if leisure in {"park", "garden", "nature_reserve"}:
        return leisure
    if tags.get("natural") == "wood" or tags.get("landuse") == "forest":
        return "wood"
    return None


def _name(tags: dict, kind: str) -> str:
    return tags.get("name:en") or tags.get("name") or f"Unnamed {kind.replace('_', ' ')}"


def _is_closed(ring: list[LatLon]) -> bool:
    return len(ring) >= 4 and ring[0] == ring[-1]


def parse_overpass(payload: dict) -> OsmFeatures:
    feats = OsmFeatures()
    for el in payload.get("elements", []):
        tags = el.get("tags", {})
        etype = el.get("type")

        if etype == "node" and tags.get("natural") == "tree":
            feats.trees.append((el["lat"], el["lon"]))
            continue

        if tags.get("natural") in {"water", "beach"}:
            c = el.get("center")
            if c:
                feats.water.append((c["lat"], c["lon"]))
            continue

        if etype == "way" and tags.get("natural") == "tree_row":
            feats.trees.extend(_geom(el.get("geometry", [])))
            continue

        if etype == "way" and "highway" in tags:
            line = _geom(el.get("geometry", []))
            if line:
                feats.roads.append(line)
            continue

        kind = _kind(tags)
        if not kind:
            continue

        if etype == "way":
            ring = _geom(el.get("geometry", []))
            if len(ring) < 2:
                continue
            closed = _is_closed(ring)
            area = polygon_area_m2(ring) if closed else 0.0
            feats.green.append(
                GreenArea(f"way/{el['id']}", kind, _name(tags, kind), [ring], closed, area)
            )
        elif etype == "relation":
            rings, area = [], 0.0
            for m in el.get("members", []):
                if m.get("role", "outer") not in {"outer", ""}:
                    continue
                ring = _geom(m.get("geometry", []))
                if len(ring) < 2:
                    continue
                rings.append(ring)
                if _is_closed(ring):
                    area += polygon_area_m2(ring)
            if not rings:
                continue
            if area == 0.0:  # outer ring split into pieces: approximate from bounding box
                pts = [p for r in rings for p in r]
                lats, lons = [p[0] for p in pts], [p[1] for p in pts]
                w = haversine_m((min(lats), min(lons)), (min(lats), max(lons)))
                h = haversine_m((min(lats), min(lons)), (max(lats), min(lons)))
                area = 0.5 * w * h
            closed = all(_is_closed(r) for r in rings)
            feats.green.append(
                GreenArea(f"relation/{el['id']}", kind, _name(tags, kind), rings, closed, area)
            )
    return feats


# --------------------------------------------------------------------------
# Building spots
# --------------------------------------------------------------------------
def _count_trees_near(p: LatLon, trees: list[LatLon], radius_m: float) -> int:
    return sum(1 for t in trees if haversine_m(p, t) <= radius_m)


def _road_distance(p: LatLon, roads: list[list[LatLon]]) -> float:
    if not roads:
        return math.inf
    return min(distance_to_polyline_m(p, r) for r in roads)


def _near_water(p: LatLon, water: list[LatLon]) -> bool:
    return any(haversine_m(p, w) <= config.WATER_BREEZE_DISTANCE_M for w in water)


def _tree_clusters(user: LatLon, trees: list[LatLon]) -> list[tuple[LatLon, int]]:
    cell = config.TREE_CLUSTER_CELL_M
    cells: dict[tuple[int, int], list[LatLon]] = defaultdict(list)
    for t in trees:
        x, y = to_local_xy(user, t)
        cells[(int(x // cell), int(y // cell))].append(t)
    return [
        (centroid(pts), len(pts))
        for pts in cells.values()
        if len(pts) >= config.TREE_CLUSTER_MIN_TREES
    ]


def build_spots(feats: OsmFeatures, user: LatLon, radius_m: float) -> list[Spot]:
    """Turn raw OSM features into walkable target spots near the user."""
    spots: list[Spot] = []

    for g in feats.green:
        all_pts = [p for r in g.rings for p in r]
        inside = g.closed and any(point_in_polygon(user, r) for r in g.rings)
        # Walk to the nearest edge of the area, not its middle.
        target = user if inside else nearest_point(user, all_pts)
        spots.append(
            Spot(
                id=g.osm_id,
                name=g.name,
                kind=g.kind,
                lat=target[0],
                lon=target[1],
                area_m2=g.area_m2,
                tree_count=_count_trees_near(target, feats.trees, config.TREE_NEIGHBOURHOOD_M),
                road_distance_m=_road_distance(target, feats.roads),
                near_water=_near_water(target, feats.water),
                user_inside=inside,
            )
        )

    for center, n in _tree_clusters(user, feats.trees):
        cid = f"trees/{center[0]:.4f},{center[1]:.4f}"
        spots.append(
            Spot(
                id=cid,
                name=f"Tree cluster ({n} trees)",
                kind="tree_cluster",
                lat=center[0],
                lon=center[1],
                area_m2=0.0,
                tree_count=n,
                road_distance_m=_road_distance(center, feats.roads),
                near_water=_near_water(center, feats.water),
            )
        )

    max_d = radius_m * 1.1
    spots = [s for s in spots if haversine_m(user, s.latlon) <= max_d]
    return dedupe(spots)


def dedupe(spots: list[Spot]) -> list[Spot]:
    """Merge spots that are practically the same place, keeping the leafier one."""
    order = sorted(spots, key=lambda s: (s.tree_count, s.area_m2), reverse=True)
    kept: list[Spot] = []
    for s in order:
        if all(haversine_m(s.latlon, k.latlon) > config.DEDUPE_DISTANCE_M for k in kept):
            kept.append(s)
    return kept
