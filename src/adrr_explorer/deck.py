"""3D maps (pydeck / deck.gl): the traffic as extruded H3 hexagons, a flight at altitude.

Dark basemap so light marks glow; the colour ramp runs dark to light indigo, so
the busiest cells are the brightest and the tallest.
"""

import numpy as np
import pydeck as pdk

from adrr_explorer import charts, style

#: Altitudes are drawn this many times higher than they are, or a flight at
#: FL370 would be a hair above the ground at continental scale.
ALTITUDE_EXAGGERATION = 40

_RAMP = np.array([[49, 46, 129], [99, 102, 241], [199, 210, 254], [255, 255, 255]])
_DARK = pdk.map_styles.DARK


def _ramp(t):
    """Colours for values in [0, 1]: dark indigo to white."""
    t = np.clip(np.asarray(t, dtype=float), 0, 1) * (len(_RAMP) - 1)
    i = np.minimum(t.astype(int), len(_RAMP) - 2)
    f = (t - i)[:, None]
    return (_RAMP[i] * (1 - f) + _RAMP[i + 1] * f).astype(int)


def traffic_3d(frame, height_km: float = 220) -> pdk.Deck:
    """H3 cells raised by their number of points (linear, so the busiest airways
    stand out like a skyline) and lit on a log scale (so quiet airspace still shows)."""
    f = frame[["cell", "points"]].copy()
    pts = f["points"].to_numpy(dtype=float)
    f["elevation"] = pts / pts.max() * height_km * 1000
    top = np.log10(f["points"].max())
    rgb = _ramp(np.log10(f["points"]) / top if top > 0 else np.ones(len(f)))
    f["r"], f["g"], f["b"] = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    f["label"] = f["points"].map("{:,}".format)
    f = f.sort_values("points")
    layer = pdk.Layer(
        "H3HexagonLayer", f, id="traffic", get_hexagon="cell", extruded=True,
        get_elevation="elevation", get_fill_color="[r, g, b, 235]", coverage=0.92,
        pickable=True, auto_highlight=True, material=True)
    view = pdk.ViewState(latitude=46, longitude=14, zoom=3.3, pitch=50, bearing=-10)
    return pdk.Deck(layers=[layer], initial_view_state=view, map_provider="carto",
                    map_style=_DARK, tooltip={"html": "<b>{label}</b> points above FL100"})


def flight_3d(points) -> pdk.Deck:
    """A flight's filed (grey) and flown (indigo) paths at their altitude."""
    layers = []
    colours = {"filed": [156, 163, 175], "actual": [129, 140, 248]}
    for kind, name in (("filed", "Filed"), ("actual", "Flown")):
        p = points[points["kind"] == kind]
        if p.empty:
            continue
        path = [[float(lon), float(lat), float(fl) * 100 * 0.3048 * ALTITUDE_EXAGGERATION]
                for lon, lat, fl in zip(p["lon"], p["lat"], p["fl"])]
        layers.append(pdk.Layer(
            "PathLayer", [{"path": path, "name": name}], id=kind, get_path="path",
            get_color=colours[kind], width_min_pixels=4 if kind == "actual" else 3,
            joint_rounded=True, cap_rounded=True, billboard=True, pickable=True))
        if kind == "actual":
            # A curtain of faint lines from the ground up to each flown point.
            layers.insert(0, pdk.Layer(
                "LineLayer", [{"from": [x, y, 0.0], "to": [x, y, z]} for x, y, z in path],
                id="curtain", get_source_position="from", get_target_position="to",
                get_color=[129, 140, 248, 70], get_width=2))
    v = charts._view_for(points["lat"], points["lon"])
    view = pdk.ViewState(latitude=v["center"]["lat"], longitude=v["center"]["lon"],
                         zoom=v["zoom"] + 0.7, pitch=60, bearing=-25)
    return pdk.Deck(layers=layers, initial_view_state=view, map_provider="carto",
                    map_style=_DARK, tooltip={"text": "{name}"})
