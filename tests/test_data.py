from adrr_explorer import data


def test_month_numbers(con):
    r = data.ANSWERS["month_numbers"](con).frame.iloc[0]
    assert r.flights == 3 and r.airports == 5 and r.operators == 2


def test_answer_keeps_sql(con):
    r = data.ANSWERS["segments"](con)
    assert "market_segment" in r.sql and r.frame.flights.sum() == 3


def test_airports_skip_null_coords(con):
    assert "ZZZZ" not in set(data.ANSWERS["airports"](con).frame.icao)


def test_extra_distance_positive(con):
    f = data.ANSWERS["extra_distance"](con).frame
    assert len(f) == 2 and (f.median_extra_pct > -5).all()


def test_example_flights_excludes_zzz(con):
    f = data.ANSWERS["example_flights"](con).frame
    assert set(f.ectrl_id) == {1, 2}
    assert f.label.iloc[0].startswith(f.adep.iloc[0] + " → ")


def test_offblock_delay_clamped(con):
    f = data.ANSWERS["offblock_delay_hist"](con).frame
    assert f.minutes.between(-30, 120).all() and f.flights.sum() == 3


def test_daily_flights(con):
    assert data.ANSWERS["daily_flights"](con).frame.flights.sum() == 3


def test_null_counts(con):
    f = data.ANSWERS["null_counts"](con).frame.set_index("column")
    assert f.loc["requested_fl", "nulls"] == 1 and f.loc["ac_registration", "nulls"] == 1


def test_per_flight_both_kinds(con):
    r = data.per_flight(con, 1)
    assert set(r["points"].frame.kind) == {"filed", "actual"}
    assert set(r) == {"flight", "points", "firs", "auas"}
    assert len(r["flight"].frame) == 1
