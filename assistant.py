"""Eco Assistant: turns a typed or spoken sentence into an intent and a reply.

It is rule-based on purpose: predictable, free, works offline for the
logic part, and easy to explain. An LLM could replace parse_intent later.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from . import config
from .geo import LatLon, bearing_deg, compass_index, haversine_m
from .i18n import direction_word, t
from .scoring import RankedSpot, walk_minutes
from .weather import Weather

WRONG_WAY_WORDS = [
    "wrong way", "wrong turn", "wrong direction", "lost", "reroute", "re-route",
    "गलत", "रास्ता भटक",            # hi
    "चुकीच", "चुकलो", "चुकले",      # mr
    "தவறு", "தவறான",                # ta
    "తప్పు",                         # te
    "ভুল",                           # bn
    "ತಪ್ಪು",                         # kn
]

# Note: "park" and "garden" are left out on purpose, because they appear in
# place names ("Shivaji Park") that should be searched, not answered.
SHADE_WORDS = [
    "shade", "shady", "cool", "spot", "breeze", "hot", "nearest", "best",
    "छाया", "छांव", "ठंड", "पेड़",   # hi
    "सावली", "थंड", "झाड",          # mr
    "நிழல்", "குளிர்",              # ta
    "నీడ", "చల్ల",                   # te
    "ছায়া", "ঠান্ডা",               # bn
    "ನೆರಳು", "ತಂಪ",                  # kn
]

# Sentences that clearly name a place. Group "p" captures the place.
PLACE_PATTERNS = [
    re.compile(r"^\s*(?:take me to|go to|navigate to|show me)\s+(?P<p>.+)$", re.IGNORECASE),
    re.compile(r"^\s*(?:i am|i'm|im|we are|currently)\s+(?:at|in|near)\s+(?P<p>.+)$", re.IGNORECASE),
    re.compile(r"^\s*मैं\s+(?P<p>.+?)\s+(?:में|पर|के पास)\s+हूँ?\s*[।.]?$"),          # hi
    re.compile(r"^\s*मी\s+(?P<p>.+?)\s*(?:मध्ये|ला|येथे|जवळ)\s+आहे\s*[.]?$"),         # mr
]

SCRIPT_RANGES = {
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "kn": (0x0C80, 0x0CFF),
    "bn": (0x0980, 0x09FF),
}


@dataclass(frozen=True)
class Intent:
    kind: str                 # "wrong_way" | "recommend" | "place"
    place: Optional[str] = None


def detect_script_language(text: str, current: str) -> str:
    """Guess the reply language from the script the user wrote in."""
    for ch in text:
        cp = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                return lang
        if 0x0900 <= cp <= 0x097F:  # Devanagari is shared by Hindi and Marathi
            return current if current in {"hi", "mr"} else "hi"
    return current


def parse_intent(text: str) -> Intent:
    raw = text.strip()
    low = raw.lower()
    if any(w in low for w in WRONG_WAY_WORDS):
        return Intent("wrong_way")
    for pat in PLACE_PATTERNS:
        m = pat.match(raw)
        if m:
            return Intent("place", m.group("p").strip(" .,!?।"))
    if not low or any(w in low for w in SHADE_WORDS):
        return Intent("recommend")
    return Intent("place", raw.strip(" .,!?।"))


def recommend_text(
    lang: str,
    best: Optional[RankedSpot],
    weather: Optional[Weather],
    radius_m: int,
    key: str = "recommend",
) -> str:
    """key="guide" phrases it as the user's own choice instead of the best spot."""
    parts = []
    if best is None:
        parts.append(t(lang, "no_spots", radius=radius_m))
    elif best.spot.user_inside:
        parts.append(t(lang, "inside", name=best.spot.name))
    elif best.distance_m <= config.ARRIVED_DISTANCE_M:
        parts.append(t(lang, "arrived", name=best.spot.name))
    else:
        parts.append(
            t(
                lang,
                key,
                name=best.spot.name,
                dir=direction_word(lang, best.direction_idx),
                dist=int(round(best.distance_m, -1)),
                mins=best.walk_min,
            )
        )
    if weather is not None:
        parts.append(t(lang, "weather", feels=round(weather.feels_like_c), wind=round(weather.wind_kmh)))
    return " ".join(parts)


def reroute_text(lang: str, user: LatLon, target: Optional[dict]) -> str:
    """target is {'name', 'lat', 'lon'} saved when the user picked a spot."""
    if not target:
        return t(lang, "no_target")
    tgt = (target["lat"], target["lon"])
    d = haversine_m(user, tgt)
    if d <= config.ARRIVED_DISTANCE_M:
        return t(lang, "arrived", name=target["name"])
    idx = compass_index(bearing_deg(user, tgt))
    return t(lang, "wrong_way", dir=direction_word(lang, idx), dist=int(round(d, -1)), name=target["name"]) + \
        f" (~{walk_minutes(d)} min)"
