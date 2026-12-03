"""EcoPath-LIVE: find the nearest cool, shaded, calm spot.

Run locally:  streamlit run streamlit_app.py
All logic lives in the `ecopath` package; this file is only the UI.
"""

from __future__ import annotations

import hashlib
import uuid

import folium
import streamlit as st
from streamlit_folium import st_folium
from streamlit_js_eval import get_geolocation

from ecopath import config
from ecopath.assistant import detect_script_language, parse_intent, recommend_text, reroute_text
from ecopath.flags import FlagStore
from ecopath.geo import ARROWS, COMPASS, compass_index
from ecopath.geocode import geocode
from ecopath.i18n import LANGUAGES, t
from ecopath.places import OsmFeatures, build_spots, fetch_overpass, parse_overpass
from ecopath.scoring import RankedSpot, rank_spots
from ecopath.voice import speak, transcribe
from ecopath.weather import Weather, fetch_weather

st.set_page_config(page_title="EcoPath-LIVE", page_icon="🌳", layout="wide")

PRESETS = {
    "Matunga, Mumbai": (19.0269, 72.8479),
    "Dadar TT, Mumbai": (19.0213, 72.8424),
    "Marine Drive, Mumbai": (18.9440, 72.8231),
    "Shinjuku, Tokyo": (35.6895, 139.6917),
    "Soho, London": (51.5136, -0.1365),
}


# ---------------------------------------------------------------------------
# Cached data access (Streamlit caches results; errors are never cached)
# ---------------------------------------------------------------------------
@st.cache_resource
def get_store() -> FlagStore:
    return FlagStore(config.DB_PATH)


@st.cache_data(ttl=600, show_spinner=False)
def cached_weather(lat: float, lon: float) -> Weather:
    return fetch_weather(lat, lon)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=100)
def cached_osm(lat: float, lon: float, radius: int) -> OsmFeatures:
    return parse_overpass(fetch_overpass(lat, lon, radius))


@st.cache_data(ttl=86400, show_spinner=False, max_entries=500)
def cached_geocode(query: str):
    return geocode(query)


@st.cache_data(ttl=86400, show_spinner=False, max_entries=200)
def cached_tts(text: str, lang: str):
    return speak(text, lang)


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
ss = st.session_state
for key, default in {
    "reporter": uuid.uuid4().hex,   # anonymous id used for flag limits
    "loc": None,                    # {"lat", "lon", "label", "source"}
    "geo_pending": None,            # None | "locate" | "wrong_way"
    "geo_request": 0,               # bump to ask the browser again
    "target": None,                 # spot the user is walking to
    "selected_id": None,
    "reply": "",
    "reply_lang": "en",
    "reply_id": 0,
    "played_id": 0,
    "auto_recommend": None,         # text prefix when a fresh recommendation is due
    "last_click": None,
    "last_audio_hash": None,
    "notice": None,
}.items():
    ss.setdefault(key, default)


def say(text: str, lang: str) -> None:
    ss.reply, ss.reply_lang = text, lang
    ss.reply_id += 1


def set_location(lat: float, lon: float, label: str, source: str, prefix: str = "") -> None:
    ss.loc = {"lat": lat, "lon": lon, "label": label, "source": source}
    ss.selected_id = None
    ss.auto_recommend = prefix or " "


def request_live_location(purpose: str) -> None:
    ss.geo_pending = purpose
    ss.geo_request += 1


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    lang = st.selectbox(
        "Assistant language",
        options=list(LANGUAGES),
        format_func=lambda c: LANGUAGES[c][0],
        key="lang",
    )
    radius = st.slider(
        "Search radius (metres)",
        config.MIN_RADIUS_M,
        config.MAX_RADIUS_M,
        config.DEFAULT_RADIUS_M,
        step=100,
    )
    voice_on = st.toggle("Speak replies aloud", value=True)

    with st.expander("How the scores work"):
        st.markdown(
            f"""
- **Shade (0 to 100):** type of green area (wood {config.SHADE_BASE_BY_KIND['wood']},
  park {config.SHADE_BASE_BY_KIND['park']}, garden {config.SHADE_BASE_BY_KIND['garden']}),
  plus {config.SHADE_PER_TREE} per mapped tree within {config.TREE_NEIGHBOURHOOD_M} m
  (max +{config.SHADE_TREE_BONUS_CAP}), plus up to +15 for large areas.
- **Breeze (0 to 100):** live wind speed (full at {config.BREEZE_FULL_WIND_KMH} km/h),
  plus exposure bonuses for water nearby and large open areas.
- **Calm (0 to 100):** distance from motorways and primary or secondary roads
  (fully calm at {config.CALM_FULL_DISTANCE_M} m).
- **Comfort:** {config.W_SHADE}×shade + {config.W_BREEZE}×breeze + {config.W_CALM}×calm
  − {config.DISTANCE_PENALTY_PER_100M} per 100 m walked.

These are transparent heuristics, not a validated thermal-comfort model.
"""
        )
    st.caption(
        "Map data © OpenStreetMap contributors (ODbL). Weather: Open-Meteo. "
        "Place search: Nominatim."
    )

# ---------------------------------------------------------------------------
# Header and location controls
# ---------------------------------------------------------------------------
st.title("🌳 EcoPath-LIVE")
st.caption("Voice-guided navigator to the nearest shaded, breezy and calm spot, using live map and weather data.")

c_live, c_search = st.columns([1, 3])
with c_live:
    if st.button("📍 Use my live location", use_container_width=True, type="primary"):
        request_live_location("locate")
with c_search:
    with st.form("search", clear_on_submit=False, border=False):
        s1, s2 = st.columns([4, 1])
        query = s1.text_input("Search a place", placeholder="e.g. Shivaji Park, Mumbai", label_visibility="collapsed")
        go = s2.form_submit_button("Search", use_container_width=True)
    if go and query.strip():
        try:
            place = cached_geocode(query.strip())
        except Exception:
            place = None
            ss.notice = ("warning", "Place search is busy right now. Try again in a moment, or tap the map.")
        if place:
            set_location(place.lat, place.lon, place.name, "search", t(lang, "moved", place=place.name))
            st.rerun()
        elif ss.notice is None:
            say(t(lang, "not_found", place=query.strip()), lang)

preset_cols = st.columns(len(PRESETS))
for col, (name, (plat, plon)) in zip(preset_cols, PRESETS.items()):
    if col.button(name, use_container_width=True):
        set_location(plat, plon, name, "preset", t(lang, "moved", place=name))
        st.rerun()

# ---- Live location from the browser ---------------------------------------
if ss.geo_pending:
    geo = get_geolocation(component_key=f"geo_{ss.geo_request}")
    if geo is None:
        g1, g2 = st.columns([5, 1])
        g1.info("📡 Waiting for your browser's location. Click **Allow** if your browser asks.")
        if g2.button("Cancel"):
            ss.geo_pending = None
            st.rerun()
    elif "coords" in geo:
        purpose = ss.geo_pending
        ss.geo_pending = None
        lat, lon = geo["coords"]["latitude"], geo["coords"]["longitude"]
        if purpose == "wrong_way":
            ss.loc = {"lat": lat, "lon": lon, "label": "Your live location", "source": "gps"}
            say(reroute_text(lang, (lat, lon), ss.target), lang)
        else:
            set_location(lat, lon, "Your live location", "gps")
        st.rerun()
    else:
        purpose = ss.geo_pending
        ss.geo_pending = None
        msg = geo.get("error", {}).get("message", "unknown error")
        ss.notice = ("warning", f"Could not get your live location ({msg}). Search for a place or tap the map instead.")
        if purpose == "wrong_way" and ss.loc:
            say(reroute_text(lang, (ss.loc["lat"], ss.loc["lon"]), ss.target), lang)

if ss.notice:
    level, text = ss.notice
    getattr(st, level)(text)
    ss.notice = None

if ss.loc is None:
    st.info("👆 Start by sharing your live location, searching for a place, or choosing a preset.")
    st.stop()

# ---------------------------------------------------------------------------
# Live data and ranking
# ---------------------------------------------------------------------------
user = (ss.loc["lat"], ss.loc["lon"])
store = get_store()

weather_ok = True
try:
    weather = cached_weather(round(user[0], 2), round(user[1], 2))
except Exception:
    weather_ok = False
    weather = Weather(0, 0, 0, 0, 0, 0, True, "")

feats = None
with st.spinner("Finding shaded spots from OpenStreetMap…"):
    try:
        feats = cached_osm(round(user[0], 3), round(user[1], 3), int(radius))
    except Exception:
        st.error("The OpenStreetMap data service (Overpass) is busy or timed out. Wait a minute and press Retry.")
        if st.button("🔄 Retry"):
            st.rerun()

spots = build_spots(feats, user, radius) if feats else []
ranked: list[RankedSpot] = rank_spots(spots, user, weather, store.hidden_spot_ids())
top = ranked[:3]

ids = [r.spot.id for r in top]
if ss.selected_id not in ids:
    ss.selected_id = ids[0] if ids else None
selected = next((r for r in top if r.spot.id == ss.selected_id), None)

if ss.auto_recommend is not None and feats is not None:
    prefix = ss.auto_recommend.strip()
    say((prefix + " " if prefix else "") + recommend_text(lang, top[0] if top else None, weather if weather_ok else None, radius), lang)
    ss.auto_recommend = None
    if top:
        ss.target = {"id": top[0].spot.id, "name": top[0].spot.name, "lat": top[0].spot.lat, "lon": top[0].spot.lon}

# ---------------------------------------------------------------------------
# Layout: map on the left, details and assistant on the right
# ---------------------------------------------------------------------------
left, right = st.columns([3, 2], gap="large")

with left:
    m = folium.Map(location=user, zoom_start=16 if radius <= 800 else 15, control_scale=True)
    folium.Circle(user, radius=radius, color="#0f6e4b", weight=1, fill=False, dash_array="6").add_to(m)
    folium.Marker(user, tooltip=ss.loc["label"], icon=folium.Icon(color="orange", icon="user", prefix="fa")).add_to(m)

    for r in ranked[3:]:
        folium.CircleMarker(
            r.spot.latlon, radius=5, color="#7a8b80", fill=True, fill_opacity=0.6,
            tooltip=f"{r.spot.name} · comfort {r.comfort:.0f}",
        ).add_to(m)

    for i, r in enumerate(top):
        is_sel = r.spot.id == ss.selected_id
        popup = (
            f"<b>{r.spot.name}</b><br>Shade {r.shade:.0f} · Breeze {r.breeze:.0f} · Calm {r.calm:.0f}"
            f"<br>{r.distance_m:.0f} m {COMPASS[r.direction_idx]} · ~{r.walk_min} min"
        )
        folium.Marker(
            r.spot.latlon,
            tooltip=f"#{i + 1} {r.spot.name}",
            popup=folium.Popup(popup, max_width=260),
            icon=folium.Icon(color="blue" if is_sel else "green", icon="star" if is_sel else "tree", prefix="fa"),
        ).add_to(m)

    if selected and not selected.spot.user_inside:
        folium.PolyLine([user, selected.spot.latlon], color="#1d6fd8", weight=4, dash_array="8").add_to(m)

    out = st_folium(m, height=540, use_container_width=True, returned_objects=["last_clicked"], key="map")
    st.caption("Tip: tap anywhere on the map to set your position there. The blue dashed line is the straight-line direction, not a street route.")

    click = (out or {}).get("last_clicked")
    if click and click != ss.last_click:
        ss.last_click = click
        set_location(click["lat"], click["lng"], "Map pin", "map")
        st.rerun()

with right:
    st.subheader(f"📍 {ss.loc['label']}")
    st.caption(f"{user[0]:.5f}, {user[1]:.5f} · source: {ss.loc['source']}")

    if weather_ok:
        from_dir = COMPASS[compass_index(weather.wind_from_deg)]
        w1, w2 = st.columns(2)
        w1.metric("Feels like", f"{weather.feels_like_c:.0f}°C", help="Apparent temperature from Open-Meteo")
        w2.metric("Wind", f"{weather.wind_kmh:.0f} km/h", help=f"Blowing from the {from_dir}")
        st.caption(f"Air {weather.temperature_c:.0f}°C · humidity {weather.humidity_pct:.0f}% · wind from the {from_dir}")
        if not weather.is_day:
            st.caption("🌙 It is night time here, so shade matters less right now.")
    else:
        st.warning("Live weather is unavailable, so breeze scores use zero wind.")

    st.markdown("#### 🌿 Top cool spots")
    if not top:
        if feats is not None:
            st.info(t(lang, "no_spots", radius=radius))
    else:
        labels = {
            r.spot.id: f"{ARROWS[r.direction_idx]} {r.spot.name} · {r.distance_m:.0f} m · comfort {r.comfort:.0f}"
            for r in top
        }
        choice = st.radio("Choose a spot", ids, index=ids.index(ss.selected_id), format_func=labels.get, label_visibility="collapsed")
        if choice != ss.selected_id:
            ss.selected_id = choice
            st.rerun()

        s = selected
        st.markdown(f"**{s.spot.name}** · {s.shade_label} · {s.calm_label}")
        b1, b2, b3 = st.columns(3)
        b1.progress(int(s.shade), text=f"Shade {s.shade:.0f}")
        b2.progress(int(s.breeze), text=f"Breeze {s.breeze:.0f}")
        b3.progress(int(s.calm), text=f"Calm {s.calm:.0f}")
        if s.spot.user_inside:
            st.success("You are inside this area.")
        else:
            st.markdown(
                f"Walk **{ARROWS[s.direction_idx]} {COMPASS[s.direction_idx]}** for about "
                f"**{s.distance_m:.0f} m** (~{s.walk_min} min)."
            )

    # ---- Eco Assistant ------------------------------------------------------
    st.markdown("#### 🗣️ Eco Assistant")
    a1, a2 = st.columns(2)
    if a1.button("🔊 Guide me", use_container_width=True, disabled=selected is None):
        ss.target = {"id": selected.spot.id, "name": selected.spot.name, "lat": selected.spot.lat, "lon": selected.spot.lon}
        key = "recommend" if top and selected.spot.id == top[0].spot.id else "guide"
        say(recommend_text(lang, selected, weather if weather_ok else None, radius, key), lang)
    if a2.button("↩️ Wrong way?", help="Re-reads your live location and points you to the chosen spot again", use_container_width=True):
        request_live_location("wrong_way")
        st.rerun()

    def handle_command(text: str) -> None:
        reply_lang = detect_script_language(text, lang)
        intent = parse_intent(text)
        if intent.kind == "wrong_way":
            request_live_location("wrong_way")
            st.rerun()
        elif intent.kind == "recommend":
            best = top[0] if top else None
            if best:
                ss.selected_id = best.spot.id
                ss.target = {"id": best.spot.id, "name": best.spot.name, "lat": best.spot.lat, "lon": best.spot.lon}
            say(recommend_text(reply_lang, best, weather if weather_ok else None, radius), reply_lang)
        else:
            try:
                place = cached_geocode(intent.place)
            except Exception:
                place = None
            if place:
                set_location(place.lat, place.lon, place.name, "search", t(reply_lang, "moved", place=place.name))
                st.rerun()
            say(t(reply_lang, "not_found", place=intent.place), reply_lang)

    with st.form("ask", clear_on_submit=True, border=False):
        q1, q2 = st.columns([4, 1])
        typed = q1.text_input(
            "Ask", placeholder="e.g. best shady spot · I am in Marine Lines · wrong way",
            label_visibility="collapsed",
        )
        if q2.form_submit_button("Send", use_container_width=True) and typed.strip():
            handle_command(typed)

    recording = st.audio_input("🎤 Or speak (tap, talk, tap again)")
    if recording is not None:
        data = recording.getvalue()
        h = hashlib.sha1(data).hexdigest()
        if h != ss.last_audio_hash:
            ss.last_audio_hash = h
            with st.spinner("Listening…"):
                heard, err = transcribe(data, LANGUAGES[lang][1])
            if err:
                st.warning(err)
            else:
                st.caption(f"You said: “{heard}”")
                handle_command(heard)

    if ss.reply:
        st.info(ss.reply)
        if voice_on:
            audio = cached_tts(ss.reply, ss.reply_lang)
            if audio:
                fresh = ss.reply_id != ss.played_id
                st.audio(audio, format="audio/mp3", autoplay=fresh)
                ss.played_id = ss.reply_id
            else:
                st.caption("Voice output is unavailable right now; showing text only.")

    # ---- Crowd flags --------------------------------------------------------
    if selected:
        # Keep the label fixed: a changing label would collapse the expander.
        with st.expander("🚩 Spot doesn't match reality? Flag it"):
            st.caption(
                f"Flagging **{selected.spot.name}**. When a spot gets {config.FLAG_THRESHOLD} flags "
                "it is hidden for 2.5 days, then it comes back automatically."
            )
            result = None
            with st.form("flag", clear_on_submit=True, border=False):
                reason = st.selectbox("What is wrong?", config.FLAG_REASONS)
                note = st.text_input("Note (optional)", max_chars=300)
                if st.form_submit_button("Submit flag"):
                    result = store.add_flag(selected.spot.id, reason, ss.reporter, note)
            status = store.status(selected.spot.id)
            st.progress(min(1.0, status.count / status.threshold), text=f"{status.count}/{status.threshold} flags")
            if result:
                (st.success if result.ok else st.warning)(result.message)

with st.expander("🔎 What the app found around you"):
    if feats is not None:
        st.write(
            f"{len(feats.green)} green areas, {len(feats.trees)} mapped trees, "
            f"{len(feats.roads)} major road segments and {len(feats.water)} water features "
            f"within about {radius} m. {len(ranked)} candidate spots after merging duplicates."
        )
        st.caption("Few mapped trees usually means OpenStreetMap coverage is thin here, not that there are no trees.")
