"""Where the raw month lives and where the cache goes."""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

#: The folder that holds the month folders downloaded by adrr-download.
DATA_DIR = Path(os.environ.get("ADRR_DATA_DIR", REPO.parent / "adrr-download" / "data"))

#: The saved answers the app reads. Committed: aggregates and small samples only.
CACHE_DIR = REPO / "cache"

#: The month the tour shows, as its folder name.
MONTH = "202509"

#: Streamlit serves this folder at /app/static/ (server.enableStaticServing).
STATIC_DIR = REPO / "static"

#: The CARTO basemaps key. Every map loads its basemap with it: CARTO adds it to
#: each tile, font and icon URL inside the style. It is sent from the browser, so
#: it is visible to anyone who opens the app; restrict it to the app's domain in
#: CARTO's dashboard.
CARTO_KEY = "cb1_26a6_1_c0c99e3e59f889dd51fd730d"


def carto_style(name: str) -> str:
    """The URL of a CARTO basemap style (positron, dark-matter, ...) with the key."""
    return f"https://basemaps.cartocdn.com/gl/{name}-gl-style/style.json?key={CARTO_KEY}"
