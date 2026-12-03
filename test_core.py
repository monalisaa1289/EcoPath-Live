"""Unit tests for the core logic. Run with:  pytest -q"""

import json
from pathlib import Path

import pytest

from ecopath import config
from ecopath.assistant import detect_script_language, parse_intent, recommend_text, reroute_text
from ecopath.flags import FlagStore
from ecopath.geo import bearing_deg, compass_index, haversine_m, point_in_polygon, polygon_area_m2
from ecopath.places import build_query, build_spots, parse_overpass
from ecopath.scoring import rank_spots
from ecopath.weather import parse_weather

FIX = Path(__file__).parent / "fixtures"
USER = (19.0269, 72.8479)  # Matunga, Mumbai


@pytest.fixture
def feats():
    return parse_overpass(json.loads((FIX / "overpass_matunga.json").read_text()))


@pytest.fixture
def weather():
    return parse_weather(json.loads((FIX / "open_meteo.json").read_text()))


# ---------------------------------------------------------------- geo
def test_haversine_known_distance():
    # Dadar TT to Matunga is roughly 1 km
    d = haversine_m((19.0213, 72.8424), (19.0269, 72.8479))
    assert 800 < d < 900


@pytest.mark.parametrize("deg,idx", [(0, 0), (44, 1), (90, 2), (180, 4), (270, 6), (337, 7), (359, 0)])
def test_compass(deg, idx):
    assert compass_index(deg) == idx


def test_bearing_east():
    assert abs(bearing_deg((0, 0), (0, 1)) - 90) < 0.01


def test_polygon_helpers():
    sq = [(0, 0), (0, 0.001), (0.001, 0.001), (0.001, 0), (0, 0)]
    assert 12_000 < polygon_area_m2(sq) < 12_500   # about 111 m x 111 m
    assert point_in_polygon((0.0005, 0.0005), sq)
    assert not point_in_polygon((0.002, 0.0005), sq)


# ---------------------------------------------------------------- places
def test_query_contains_radius():
    q = build_query(19.0, 72.8, 750)
    assert "around:750,19.000000,72.800000" in q
    assert "out geom;" in q


def test_parse_overpass(feats):
    names = {g.name for g in feats.green}
    assert names == {"Five Gardens", "Roadside Garden"}  # private lawn ignored
    assert len(feats.trees) == 15
    assert len(feats.roads) == 1
    assert len(feats.water) == 1


def test_build_spots_targets_nearest_edge(feats):
    spots = {s.name: s for s in build_spots(feats, USER, 1000)}
    park = spots["Five Gardens"]
    # nearest corner is ~170 m N and ~170 m E, so ~240 m, not the 350 m centre
    assert 200 < haversine_m(USER, park.latlon) < 280
    assert park.tree_count >= 6
    assert park.near_water
    assert any(s.kind == "tree_cluster" for s in spots.values())


def test_user_inside_park(feats):
    inside_user = (USER[0] + 250 / 111320, USER[1] + 250 / (111320 * 0.9455))
    spots = {s.name: s for s in build_spots(feats, inside_user, 1000)}
    assert spots["Five Gardens"].user_inside


# ---------------------------------------------------------------- scoring
def test_ranking_prefers_shaded_calm_park(feats, weather):
    ranked = rank_spots(build_spots(feats, USER, 1000), USER, weather)
    assert ranked[0].spot.name == "Five Gardens"
    roadside = next(r for r in ranked if r.spot.name == "Roadside Garden")
    assert roadside.calm_label == "Busy"
    assert ranked[0].shade > roadside.shade


def test_hidden_spots_are_excluded(feats, weather):
    ranked = rank_spots(build_spots(feats, USER, 1000), USER, weather, hidden_ids={"way/101"})
    assert all(r.spot.id != "way/101" for r in ranked)


# ---------------------------------------------------------------- flags
def test_ten_flags_pause_for_two_and_half_days(tmp_path):
    store = FlagStore(str(tmp_path / "f.db"))
    t0 = 1_000_000.0
    for i in range(9):
        assert store.add_flag("way/1", "No shade here", f"user{i}", now=t0 + i).ok
    assert not store.status("way/1", now=t0 + 10).hidden
    res = store.add_flag("way/1", "No shade here", "user9", now=t0 + 10)
    assert res.ok and res.status.hidden
    assert "way/1" in store.hidden_spot_ids(now=t0 + 11)

    # still hidden just before 2.5 days, back right after, with the counter reset
    assert "way/1" in store.hidden_spot_ids(now=t0 + 10 + config.FLAG_PAUSE_SECONDS - 1)
    after = t0 + 10 + config.FLAG_PAUSE_SECONDS + 1
    assert "way/1" not in store.hidden_spot_ids(now=after)
    assert store.status("way/1", now=after).count == 0


def test_flagging_paused_spot_is_rejected(tmp_path):
    store = FlagStore(str(tmp_path / "f.db"))
    for i in range(10):
        store.add_flag("s", "r", f"u{i}", now=100.0 + i)
    assert not store.add_flag("s", "r", "late", now=200.0).ok


def test_same_reporter_cannot_flag_twice(tmp_path):
    store = FlagStore(str(tmp_path / "f.db"))
    assert store.add_flag("s", "r", "alice", now=1.0).ok
    res = store.add_flag("s", "r", "alice", now=2.0)
    assert not res.ok and res.status.count == 1


def test_reporter_rate_limit(tmp_path):
    store = FlagStore(str(tmp_path / "f.db"))
    for i in range(config.MAX_FLAGS_PER_REPORTER_PER_HOUR):
        assert store.add_flag(f"s{i}", "r", "bob", now=10.0 + i).ok
    assert not store.add_flag("another", "r", "bob", now=20.0).ok


# ---------------------------------------------------------------- assistant
@pytest.mark.parametrize(
    "text,kind,place",
    [
        ("I went the wrong way", "wrong_way", None),
        ("मैं गलत रास्ते पर हूँ", "wrong_way", None),
        ("best shady spot please", "recommend", None),
        ("நிழல் எங்கே", "recommend", None),
        ("I am in Marine Lines", "place", "Marine Lines"),
        ("take me to India Gate", "place", "India Gate"),
        ("India Gate", "place", "India Gate"),
        ("Shivaji Park", "place", "Shivaji Park"),
        ("मैं दादर में हूँ", "place", "दादर"),
    ],
)
def test_parse_intent(text, kind, place):
    intent = parse_intent(text)
    assert intent.kind == kind
    if place:
        assert intent.place == place


def test_script_detection():
    assert detect_script_language("நிழல்", "en") == "ta"
    assert detect_script_language("छाया", "en") == "hi"
    assert detect_script_language("सावली", "mr") == "mr"
    assert detect_script_language("shade", "kn") == "kn"


def test_reply_texts(feats, weather):
    ranked = rank_spots(build_spots(feats, USER, 1000), USER, weather)
    en = recommend_text("en", ranked[0], weather, 1000)
    assert "Five Gardens" in en and "northeast" in en and "37°C" in en
    hi = recommend_text("hi", ranked[0], weather, 1000)
    assert "उत्तर-पूर्व" in hi
    assert "could not find" in recommend_text("en", None, None, 500)
    tgt = {"name": "Five Gardens", "lat": ranked[0].spot.lat, "lon": ranked[0].spot.lon}
    assert "northeast" in reroute_text("en", USER, tgt)
    assert "Pick a spot" in reroute_text("en", USER, None)


def test_all_languages_have_all_keys():
    from ecopath.i18n import DIRECTIONS, LANGUAGES, MESSAGES
    for lang in LANGUAGES:
        assert set(MESSAGES[lang]) == set(MESSAGES["en"]), lang
        assert len(DIRECTIONS[lang]) == 8


def test_guide_phrase_for_chosen_spot(feats, weather):
    ranked = rank_spots(build_spots(feats, USER, 1000), USER, weather)
    assert recommend_text("en", ranked[1], None, 1000, key="guide").startswith("Your chosen spot")
