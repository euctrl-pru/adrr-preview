"""The tour's figures. Each takes a saved answer's frame and returns a Plotly figure."""

import plotly.express as px

from adrr_explorer import style


def daily_flights(frame):
    fig = px.bar(frame, x="day", y="flights", color="market_segment",
                 color_discrete_map=style.SEGMENT_COLOUR,
                 category_orders={"market_segment": style.SEGMENTS},
                 labels={"day": "", "flights": "flights", "market_segment": "segment"})
    fig.update_traces(marker_line_width=0)
    return style.apply(fig, height=360)


import numpy as np  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
EUROPE_VIEW = dict(center=dict(lat=50, lon=10), zoom=2.9)


def _map_layout(fig, height=520, view=None):
    fig.update_layout(map=dict(style=style.MAP_STYLE, **(view or EUROPE_VIEW)),
                      height=height, margin=dict(l=0, r=0, t=0, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", showlegend=False)
    return fig


def airport_map(frame):
    """Each airport a circle sized by its movements."""
    moves = frame["departures"] + frame["arrivals"]
    fig = go.Figure(go.Scattermap(
        lat=frame["lat"], lon=frame["lon"], mode="markers",
        marker=dict(size=np.clip(np.sqrt(moves) / 4, 3, 40), color=style.ACCENT,
                    opacity=0.55),
        customdata=np.stack([frame["icao"], frame["departures"], frame["arrivals"]], axis=1),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:,} departures"
                      "<br>%{customdata[2]:,} arrivals<extra></extra>"))
    return _map_layout(fig)


def ranked_bars(frame, x: str, y: str, label: str, colour: str = style.ACCENT, top: int = 15):
    """Horizontal bars, largest on top. *x* is the category, *y* the value."""
    f = frame.nlargest(top, y).iloc[::-1]
    colours = [style.SEGMENT_COLOUR.get(v, colour) for v in f[x]] if x == "market_segment" else colour
    fig = go.Figure(go.Bar(x=f[y], y=f[x], orientation="h", marker_color=colours,
                           hovertemplate=f"%{{y}}: %{{x:,.0f}} {label}<extra></extra>"))
    fig.update_xaxes(title_text=label)
    return style.apply(fig, height=max(260, 26 * len(f) + 60), legend=False)


def heat(frame, x: str, y: str, z: str, label: str, y_labels=None, y_order=None):
    """A grid of cells shaded by *z*; rows in *y_order* when given."""
    grid = frame.pivot_table(index=y, columns=x, values=z, aggfunc="sum").fillna(0)
    if y_order is not None:
        grid = grid.reindex([v for v in y_order if v in grid.index])
    ys = [y_labels[i] for i in grid.index] if y_labels else list(grid.index)
    fig = go.Figure(go.Heatmap(
        z=grid.values, x=list(grid.columns), y=ys, colorscale=style.SEQUENTIAL,
        xgap=2, ygap=2, colorbar=dict(title=label, thickness=12),
        hovertemplate=f"%{{y}}, {x} %{{x}}: %{{z:,.0f}} {label}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(title_text=f"{x} (UTC)" if x == "hour" else x, dtick=2 if x == "hour" else None)
    return style.apply(fig, height=max(300, 24 * len(ys) + 90), legend=False)


def histogram(frame, x: str, y: str, label: str, x_title: str, colour: str = style.ACCENT):
    fig = go.Figure(go.Bar(x=frame[x], y=frame[y], marker_color=colour,
                           hovertemplate=f"{x_title} %{{x}}: %{{y:,}} {label}<extra></extra>"))
    fig.update_xaxes(title_text=x_title)
    fig.update_yaxes(title_text=label)
    return style.apply(fig, height=340, legend=False)


def range_by_segment(frame, x_title: str):
    """Per segment, a bar from the 25th to the 75th percentile and a tick at the median."""
    f = frame.iloc[::-1]
    colours = [style.SEGMENT_COLOUR.get(s, style.NEUTRAL) for s in f["market_segment"]]
    fig = go.Figure()
    fig.add_bar(x=f["p75"] - f["p25"], base=f["p25"], y=f["market_segment"], orientation="h",
                marker_color=colours, opacity=0.45, name="middle half",
                hovertemplate="%{y}: %{base:.0f} to %{x:.0f} min<extra></extra>")
    fig.add_scatter(x=f["median"], y=f["market_segment"], mode="markers", name="median",
                    marker=dict(symbol="line-ns", size=18, line=dict(width=3, color="#111827")),
                    hovertemplate="%{y}: median %{x:.0f} min<extra></extra>")
    fig.add_vline(x=0, line_color="rgba(128,128,128,0.6)", line_width=1)
    fig.update_xaxes(title_text=x_title)
    return style.apply(fig, height=300, legend=False)


def stacked_by_segment(frame, x: str, x_title: str, label: str = "flights"):
    fig = px.bar(frame, x=x, y="flights", color="market_segment",
                 color_discrete_map=style.SEGMENT_COLOUR,
                 category_orders={"market_segment": style.SEGMENTS},
                 labels={x: x_title, "flights": label, "market_segment": "segment"})
    fig.update_traces(marker_line_width=0)
    return style.apply(fig, height=360)


_KINDS = (("filed", "Filed", style.FILED), ("actual", "Actual", style.ACTUAL))


def _view_for(lat, lon):
    """Centre and zoom that fit the positions."""
    span = max(float(lat.max() - lat.min()), float(lon.max() - lon.min()) / 1.6, 0.5)
    zoom = float(np.clip(np.log2(180 / span) - 0.3, 1, 9))
    return dict(center=dict(lat=float(lat.mean()), lon=float(lon.mean())), zoom=zoom)


def flight_map(points):
    """A flight's filed path in grey and its flown path in the accent."""
    fig = go.Figure()
    for kind, name, colour in _KINDS:
        p = points[points["kind"] == kind]
        if p.empty:
            continue
        filed = kind == "filed"
        fig.add_trace(go.Scattermap(
            lat=p["lat"], lon=p["lon"], name=name,
            mode="lines+markers" if filed else "lines",
            line=dict(color=colour, width=5 if filed else 2.5),
            marker=dict(size=6, color=colour),
            customdata=np.stack([p["time_over"].dt.strftime("%H:%M"), p["fl"]], axis=1),
            hovertemplate=f"<b>{name}</b> %{{customdata[0]}} UTC · FL%{{customdata[1]}}<extra></extra>"))
    _map_layout(fig, height=480, view=_view_for(points["lat"], points["lon"]))
    fig.update_layout(showlegend=True, legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.8)"))
    return fig


def vertical_profile(points):
    """Flight level against minutes since the first flown point: filed vs actual."""
    actual = points[points["kind"] == "actual"]
    t0 = (actual if not actual.empty else points)["time_over"].min()
    fig = go.Figure()
    for kind, name, colour in _KINDS:
        p = points[points["kind"] == kind]
        if p.empty:
            continue
        minutes = ((p["time_over"] - t0).dt.total_seconds() / 60).round(1)
        fig.add_scatter(x=list(minutes), y=p["fl"], name=name, mode="lines+markers",
                        line=dict(color=colour, width=2, dash="dash" if kind == "filed" else "solid"),
                        marker=dict(size=5),
                        hovertemplate=f"{name}: %{{x:.0f}} min, FL%{{y}}<extra></extra>")
    fig.update_xaxes(title_text="minutes since the first flown point")
    fig.update_yaxes(title_text="flight level")
    return style.apply(fig, height=320)


def _wkt_ring(wkt: str):
    """The outer ring of a WKT polygon as [[lon, lat], ...], closed."""
    inner = wkt[wkt.index("((") + 2:wkt.index("))")]
    ring = [[float(v) for v in pair.split()] for pair in inner.split(",")]
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    return ring


def h3_map(frame):
    """H3 hexagons shaded by the number of points inside, on a log scale."""
    geojson = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": c, "properties": {},
         "geometry": {"type": "Polygon", "coordinates": [_wkt_ring(b)]}}
        for c, b in zip(frame["cell"], frame["boundary"])]}
    fig = go.Figure(go.Choroplethmap(
        geojson=geojson, locations=frame["cell"], z=np.log10(frame["points"]),
        colorscale=style.SEQUENTIAL, marker=dict(opacity=0.8, line=dict(width=0)),
        colorbar=dict(title="points", thickness=12,
                      tickvals=[1, 2, 3, 4, 5], ticktext=["10", "100", "1k", "10k", "100k"]),
        customdata=frame["points"],
        hovertemplate="H3 %{location}<br>%{customdata:,} points<extra></extra>"))
    return _map_layout(fig, height=560)


def crossing_timeline(frame, id_col: str):
    """Airspaces of one flight on a time axis, filed and flown side by side."""
    order = (frame.sort_values(["kind", "seq"], ascending=[True, True])
             .drop_duplicates(id_col)[id_col].tolist())
    fig = go.Figure()
    for kind, name, colour in _KINDS:
        p = frame[frame["kind"] == kind]
        if p.empty:
            continue
        dur = (p["exit_time"] - p["entry_time"]).dt.total_seconds() * 1000
        fig.add_bar(
            y=p[id_col], x=dur, base=p["entry_time"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            orientation="h", name=name, marker_color=colour, offsetgroup=kind,
            customdata=np.stack([p["entry_time"].dt.strftime("%H:%M"),
                                 p["exit_time"].dt.strftime("%H:%M")], axis=1),
            hovertemplate=f"<b>%{{y}}</b> {name}: %{{customdata[0]}}–%{{customdata[1]}} UTC<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.05)
    fig.update_xaxes(type="date", title_text="UTC")
    fig.update_yaxes(categoryorder="array", categoryarray=order[::-1], autorange=True)
    return style.apply(fig, height=max(300, 28 * len(order) + 90))


def fir_choropleth(geojson, traffic, suffix=None):
    """Airspaces shaded by the number of flights that crossed them."""
    known = {f["properties"]["airspace_id"] for f in geojson["features"]}
    t = traffic[traffic["fir_id"].isin(known)]
    if suffix:
        t = t[t["fir_id"].str.endswith(suffix)]
    fig = go.Figure(go.Choroplethmap(
        geojson=geojson, featureidkey="properties.airspace_id",
        locations=t["fir_id"], z=t["flights"], colorscale=style.SEQUENTIAL,
        marker=dict(opacity=0.75, line=dict(width=0.6, color="white")),
        colorbar=dict(title="flights", thickness=12),
        customdata=t["hours"],
        hovertemplate="<b>%{location}</b><br>%{z:,} flights<br>%{customdata:,.0f} hours flown inside<extra></extra>"))
    return _map_layout(fig, height=540)


def fir_outlines(geojson, upper: bool):
    """FIR (or UIR) boundaries, lightly filled so each can be hovered."""
    suffix = "UIR" if upper else "FIR"
    feats = [f for f in geojson["features"] if f["properties"]["airspace_id"].endswith(suffix)]
    ids = [f["properties"]["airspace_id"] for f in feats]
    limits = [f"FL{f['properties']['min_fl']:03d}–" +
              ("unlimited" if f["properties"]["max_fl"] >= 999 else f"FL{f['properties']['max_fl']:03d}")
              for f in feats]
    fig = go.Figure(go.Choroplethmap(
        geojson={"type": "FeatureCollection", "features": feats},
        featureidkey="properties.airspace_id", locations=ids, z=[1] * len(ids),
        colorscale=[[0, style.ACCENT], [1, style.ACCENT]], showscale=False,
        marker=dict(opacity=0.12, line=dict(width=1.2, color=style.ACCENT)),
        customdata=limits,
        hovertemplate="<b>%{location}</b><br>%{customdata}<extra></extra>"))
    return _map_layout(fig, height=520)


def route_network(frame):
    """Every route as a thin line, all in one trace (gaps between routes)."""
    lat, lon = [], []
    for _, g in frame.groupby("route_id", sort=False):
        lat += g["lat"].tolist() + [None]
        lon += g["lon"].tolist() + [None]
    fig = go.Figure(go.Scattermap(lat=lat, lon=lon, mode="lines",
                                  line=dict(width=0.6, color=style.ACCENT),
                                  opacity=0.6, hoverinfo="skip"))
    return _map_layout(fig, height=520)
