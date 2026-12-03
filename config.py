"""Central settings. Change numbers here instead of inside the logic."""

import os

# ---- Network -------------------------------------------------------------
# Nominatim's usage policy requires an identifying User-Agent.
USER_AGENT = os.getenv("ECOPATH_USER_AGENT", "EcoPath-LIVE/1.0 (student project)")
HTTP_TIMEOUT_S = 20

# URLs can be overridden with environment variables (useful for testing).
OPEN_METEO_URL = os.getenv("ECOPATH_OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast")
NOMINATIM_URL = os.getenv("ECOPATH_NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
OVERPASS_URLS = os.getenv(
    "ECOPATH_OVERPASS_URLS",
    "https://overpass-api.de/api/interpreter,https://overpass.kumi.systems/api/interpreter",
).split(",")

# ---- Search --------------------------------------------------------------
DEFAULT_RADIUS_M = 1000
MIN_RADIUS_M = 300
MAX_RADIUS_M = 2000
TREE_NEIGHBOURHOOD_M = 80      # trees within this distance add shade
TREE_CLUSTER_CELL_M = 100      # grid size for grouping loose trees
TREE_CLUSTER_MIN_TREES = 6     # a cell needs this many trees to count as a spot
DEDUPE_DISTANCE_M = 40         # spots closer than this are merged
WATER_BREEZE_DISTANCE_M = 300  # water this close adds breeze exposure

# ---- Walking -------------------------------------------------------------
WALK_SPEED_M_PER_MIN = 80      # about 4.8 km/h
DETOUR_FACTOR = 1.25           # streets are longer than a straight line
ARRIVED_DISTANCE_M = 40

# ---- Shade score (0 to 100) ----------------------------------------------
SHADE_BASE_BY_KIND = {
    "wood": 75,
    "nature_reserve": 65,
    "park": 55,
    "garden": 50,
    "tree_cluster": 40,
}
SHADE_PER_TREE = 2
SHADE_TREE_BONUS_CAP = 30

# ---- Comfort score weights -----------------------------------------------
W_SHADE = 0.50
W_BREEZE = 0.20
W_CALM = 0.20
DISTANCE_PENALTY_PER_100M = 2.0
BREEZE_FULL_WIND_KMH = 20      # wind at or above this counts as "full breeze"
CALM_FULL_DISTANCE_M = 200     # 200 m or more from a major road = fully calm

# ---- Crowd flags ---------------------------------------------------------
FLAG_THRESHOLD = 10
FLAG_PAUSE_SECONDS = int(2.5 * 24 * 3600)   # 2.5 days
MAX_FLAGS_PER_REPORTER_PER_HOUR = 5
DB_PATH = os.getenv("ECOPATH_DB", "ecopath_flags.db")

FLAG_REASONS = [
    "No shade here",
    "Not breezy",
    "Too noisy / crowded",
    "Closed or not accessible",
    "Wrong location on map",
]
