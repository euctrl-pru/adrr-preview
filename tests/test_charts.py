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
