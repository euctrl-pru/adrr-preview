import pandas as pd

from adrr_explorer import charts, style


def _pts(kinds):
    rows = []
    for kind in kinds:
        for seq, (fl, lat, lon) in enumerate([(0, 50.0, 4.0), (350, 51.0, 5.0)]):
            rows.append(dict(kind=kind, seq=seq, time_over=pd.Timestamp(f"2025-09-01 0{seq}:00"),
                             fl=fl, lat=lat, lon=lon))
    return pd.DataFrame(rows)


def test_flight_map_one_side_missing():
    fig = charts.flight_map(_pts(["actual"]))
    assert len(fig.data) == 1 and fig.data[0].line.color == style.ACTUAL


def test_flight_map_filed_dashed():
    fig = charts.flight_map(_pts(["filed", "actual"]))
    names = {t.name: t for t in fig.data}
    assert set(names) == {"Filed", "Actual"}
    assert names["Filed"].line.color == style.FILED


def test_vertical_profile_minutes_from_start():
    fig = charts.vertical_profile(_pts(["filed", "actual"]))
    assert list(fig.data[0].x) == [0, 60]


def test_crossing_timeline_both_kinds():
    t = pd.Timestamp("2025-09-01 08:00")
    frame = pd.DataFrame(dict(kind=["filed", "actual"], seq=[1, 1], fir_id=["EHAAFIR"] * 2,
                              entry_time=[t, t], exit_time=[t + pd.Timedelta("10min")] * 2))
    fig = charts.crossing_timeline(frame, "fir_id")
    assert {tr.name for tr in fig.data} == {"Filed", "Actual"}


def test_fir_choropleth_matches_ids():
    geo = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": "EHAAFIR", "properties": {"airspace_id": "EHAAFIR"},
         "geometry": {"type": "Polygon", "coordinates": [[[3, 51], [7, 51], [7, 53], [3, 51]]]}}]}
    traffic = pd.DataFrame(dict(fir_id=["EHAAFIR", "XXXXFIR"], flights=[5, 3], hours=[1.0, 2.0]))
    fig = charts.fir_choropleth(geo, traffic)
    assert list(fig.data[0].locations) == ["EHAAFIR"]


def test_route_network_one_trace_with_gaps():
    f = pd.DataFrame(dict(route_id=["A", "A", "B", "B"], seq=[1, 2, 1, 2],
                          lat=[50.0, 51.0, 45.0, 46.0], lon=[1.0, 2.0, 3.0, 4.0]))
    fig = charts.route_network(f)
    assert len(fig.data) == 1 and list(fig.data[0].lat).count(None) == 2


def test_fir_outlines_filters_layer():
    geo = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"airspace_id": i, "min_fl": 0, "max_fl": 999},
         "geometry": {"type": "Polygon", "coordinates": [[[3, 51], [7, 51], [7, 53], [3, 51]]]}}
        for i in ("EHAAFIR", "LFFFUIR")]}
    fig = charts.fir_outlines(geo, upper=True)
    assert list(fig.data[0].locations) == ["LFFFUIR"]


def test_traffic_3d_extrudes_h3_cells():
    from adrr_explorer import deck
    f = pd.DataFrame(dict(cell=["841fa45ffffffff", "841fa47ffffffff"], points=[100, 10000]))
    d = deck.traffic_3d(f)
    layer = d.layers[0]
    assert layer.type == "H3HexagonLayer" and layer.extruded
    assert d.initial_view_state.pitch > 30
    elevations = [r["elevation"] for r in layer.data]
    assert elevations == sorted(elevations) and elevations[0] < elevations[1]  # more points, taller


def test_flight_3d_altitude():
    from adrr_explorer import deck
    d = deck.flight_3d(_pts(["filed", "actual"]))
    paths = [lay for lay in d.layers if lay.type == "PathLayer"]
    assert len(paths) == 2
    actual = next(lay for lay in paths if lay.id == "actual")
    path = actual.data[0]["path"]
    assert path[1][2] == 350 * 100 * 0.3048 * deck.ALTITUDE_EXAGGERATION


def test_flight_3d_one_side():
    from adrr_explorer import deck
    d = deck.flight_3d(_pts(["actual"]))
    assert [lay.id for lay in d.layers if lay.type == "PathLayer"] == ["actual"]


def test_heat_follows_given_row_order():
    f = pd.DataFrame(dict(hour=[0, 0], fir_id=["AAAA", "ZZZZ"], flights=[1, 9]))
    fig = charts.heat(f, "hour", "fir_id", "flights", "entries", y_order=["ZZZZ", "AAAA"])
    assert list(fig.data[0].y) == ["ZZZZ", "AAAA"]


def test_missing_half_note():
    from adrr_explorer import ui
    both = pd.DataFrame(dict(kind=["filed", "actual"]))
    assert ui.missing_half(both, "crossings") is None
    assert ui.missing_half(both[both.kind == "actual"], "crossings") == "No filed crossings for this flight: only the flown ones are drawn."
    assert ui.missing_half(both.iloc[0:0], "crossings") == "No crossings for this flight in either file."


def test_weekday_facts():
    from adrr_explorer.steps import flights
    f = pd.DataFrame([dict(weekday=d, hour=h, flights=(1 if h < 4 or h > 20 else 10) * (5 if d == 5 else 9))
                      for d in range(7) for h in range(24)])
    assert flights.quietest_day(f) == "Saturday"
    assert flights.busy_hours(f) == (4, 20)


def test_traffic_3d_single_point_cells():
    import warnings
    from adrr_explorer import deck
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        d = deck.traffic_3d(pd.DataFrame(dict(cell=["841fa45ffffffff"], points=[1])))
    assert d.layers[0].data[0]["r"] >= 0


def test_flight_3d_curtain_under_flown_path():
    from adrr_explorer import deck
    d = deck.flight_3d(_pts(["filed", "actual"]))
    curtain = next(lay for lay in d.layers if lay.id == "curtain")
    assert curtain.type == "LineLayer" and len(curtain.data) == 2
    top = curtain.data[1]
    assert top["from"][2] == 0 and top["to"][2] == 350 * 100 * 0.3048 * deck.ALTITUDE_EXAGGERATION
