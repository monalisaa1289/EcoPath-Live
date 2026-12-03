# 🌳 EcoPath-LIVE: Urban Pocket Oasis AI

A voice-guided navigator that finds the nearest **shaded, breezy and calm** spot around you, using **live** map and weather data. It supports live GPS location, place search, a multilingual voice assistant, and crowd-sourced mismatch flags (10 flags pause a spot for 2.5 days).

## Features

| Feature | How it works |
|---|---|
| Live location | Browser GPS (via `streamlit-js-eval`), or place search, presets, or tapping the map |
| Cool spots | Parks, gardens, woods and tree clusters from OpenStreetMap (Overpass API) |
| Shade score | Type of green area + mapped trees nearby + area size |
| Breeze score | Live wind from Open-Meteo + bonuses for water nearby and large open areas |
| Calm score | Distance from major roads |
| Directions | Compass direction, straight-line distance and walking time |
| Wrong-way fix | Re-reads your live location and points you to your chosen spot again |
| Eco Assistant | Typed or spoken commands; replies in English, Hindi, Marathi, Tamil, Telugu, Bengali and Kannada, read aloud with gTTS |
| Crowd flags | Stored in SQLite; 10 flags hide a spot for 2.5 days, then it returns automatically |

No API keys are needed.

## Project structure

```
ecopath-live/
├── streamlit_app.py        # UI only
├── ecopath/                # all logic (no Streamlit imports, fully testable)
│   ├── config.py           # every tunable number lives here
│   ├── geo.py              # distance, bearing, polygons
│   ├── weather.py          # Open-Meteo client
│   ├── geocode.py          # Nominatim place search
│   ├── places.py           # Overpass query + turning OSM data into spots
│   ├── scoring.py          # shade / breeze / calm / comfort scores
│   ├── flags.py            # SQLite flag store with the 10-flag / 2.5-day rule
│   ├── assistant.py        # intent parsing + reply text
│   ├── i18n.py             # translations
│   └── voice.py            # speech-to-text and text-to-speech
├── tests/                  # pytest unit tests with offline fixtures
├── .streamlit/config.toml  # theme
├── requirements.txt        # Python packages
├── packages.txt            # system package (flac) for Streamlit Cloud
└── requirements-dev.txt    # pytest
```

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open http://localhost:8501. Location and microphone only work on `localhost` or HTTPS.

## Run tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Deploy on Streamlit Community Cloud

1. Put all files at the **root** of a GitHub repo (`streamlit_app.py` must be at the top level, not inside a folder).
2. Go to https://share.streamlit.io → **Create app** → choose the repo, branch `main`, main file `streamlit_app.py`.
3. Click **Deploy**. The first build takes 2 to 4 minutes.

## Known limitations

- **Shade is an estimate** from OpenStreetMap, which maps trees well in some cities and poorly in others.
- **Directions are straight-line**, not street routes.
- **Flags reset when the app restarts** on Streamlit Cloud (its disk is temporary). Use a hosted database such as Supabase for permanent flags.
- **Flag abuse protection is basic** (one flag per browser session per spot, 5 per hour). Real deployments need sign-in or device checks.
- The scoring weights are **heuristics** and have not been validated against measured temperatures.

## Data credits

Map data © OpenStreetMap contributors (ODbL). Weather data: Open-Meteo. Place search: Nominatim.
