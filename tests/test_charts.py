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


def test_h3_map_one_feature_per_cell():
    f = pd.DataFrame(dict(cell=["841fa45ffffffff"], points=[100],
                          boundary=["POLYGON ((4.1 50.1, 4.3 50.2, 4.2 50.4, 4.1 50.1))"]))
    fig = charts.h3_map(f)
    assert fig.data[0].type == "choroplethmap" and list(fig.data[0].locations) == ["841fa45ffffffff"]
    ring = fig.data[0].geojson["features"][0]["geometry"]["coordinates"][0]
    assert ring[0] == [4.1, 50.1] and ring[0] == ring[-1]
