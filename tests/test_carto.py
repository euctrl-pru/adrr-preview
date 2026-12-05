"""Every CARTO basemap is loaded with the project's key."""
import re
from pathlib import Path

import pandas as pd

from adrr_explorer import charts, config, hero

KEY = "cb1_26a6_1_c0c99e3e59f889dd51fd730d"
SRC = Path(__file__).resolve().parent.parent / "src"


def test_key_is_configured():
    assert config.CARTO_KEY == KEY
    assert config.carto_style("positron") == (
        f"https://basemaps.cartocdn.com/gl/positron-gl-style/style.json?key={KEY}")


def test_plotly_maps_use_keyed_style():
    f = pd.DataFrame(dict(icao=["EHAM"], lat=[52.3], lon=[4.76], departures=[10], arrivals=[9]))
    assert charts.airport_map(f).layout.map.style == config.carto_style("positron")


def test_replay_uses_keyed_style():
    trips = {"day": "2025-09-05", "flights": 1, "every": 1, "segments": ["Mainline"],
             "trips": [{"p": [[4.7, 52.3], [2.5, 49.0]], "t": [0, 60], "s": 0}]}
    assert config.carto_style("dark-matter") in hero.html(trips)


def test_no_carto_url_or_style_name_without_the_key():
    for path in SRC.rglob("*.py"):
        text = path.read_text()
        assert '"carto-' not in text, f"{path}: Plotly's built-in CARTO style loads without the key"
        for url in re.findall(r"https://basemaps\.cartocdn\.com[^\"' ]*", text):
            assert "{" in url or "key=" in url, f"{path}: {url}"
