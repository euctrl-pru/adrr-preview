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


def test_fir_traffic_excludes_taxi(con):
    f = data.ANSWERS["fir_traffic"](con).frame
    assert not {"TAXI_OUT", "TAXI_IN"} & set(f.fir_id)
    assert f.set_index("fir_id").loc["EBURUIR", "flights"] == 2


def test_sequence_match_counts_all_flights(con):
    f = data.ANSWERS["fir_sequence_match"](con).frame.set_index("outcome")
    assert f.flights.sum() == 3 and f.loc["different", "flights"] == 1


def test_samples_are_whole_flights(con):
    for name in ("sample_points_actual", "sample_points_filed", "sample_firs_actual", "sample_auas_actual"):
        f = data.ANSWERS[name](con).frame
        assert len(f) > 0
        for _, g in f.groupby("ectrl_id"):
            assert list(g.seq) == list(range(g.seq.min(), g.seq.max() + 1))


def test_traffic_h3_above_fl100(con):
    f = data.ANSWERS["traffic_h3"](con).frame
    assert f.points.sum() == 5  # flight 1: FL200, 370, 200; flight 2: FL350, 300
    assert f.cell.str.len().eq(15).all()


def test_path_length_diff(con):
    f = data.ANSWERS["path_length_diff"](con).frame
    assert f.flights.sum() == 3 and f.pct.between(-10, 20).all()


def test_aua_traffic_excludes_unknown(con):
    assert "ATC_UNK" not in set(data.ANSWERS["aua_traffic"](con).frame.aua_id)
    share = data.ANSWERS["aua_unknown_share"](con).frame.share.iloc[0]
    assert abs(share - 1 / 3) < 1e-9


def test_taxi_times(con):
    f = data.ANSWERS["taxi_times"](con).frame.set_index("kind")
    assert f.loc["out", "median_min"] == 5


def test_fir_hourly_top(con):
    f = data.ANSWERS["fir_hourly"](con).frame
    assert set(f.columns) == {"fir_id", "hour", "flights"} and len(f) > 0


def test_geojson_skips_antimeridian(con):
    ids = {f["properties"]["airspace_id"] for f in data.fir_geojson(con)["features"]}
    assert "AGGGFIR" not in ids and ids == {"EHAAFIR", "LFFFUIR"}


def test_geojson_rings_closed(con):
    for f in data.fir_geojson(con)["features"]:
        ring = f["geometry"]["coordinates"][0]
        assert ring[0] == ring[-1] and len(ring) == 5


def test_fir_list_kinds(con):
    f = data.ANSWERS["fir_list"](con).frame.set_index("airspace_id")
    assert f.loc["LFFFUIR", "kind"] == "UIR" and f.loc["EHAAFIR", "vertices"] == 4


def test_route_lines_inside_europe(con):
    f = data.ANSWERS["route_lines"](con).frame
    assert set(f.route_id) == {"UL851"}
    assert data.ANSWERS["route_counts"](con).frame.iloc[0].routes == 2


def test_airac_and_reference_samples(con):
    assert data.ANSWERS["airac"](con).frame.cycle.tolist() == [2408, 2409]
    assert len(data.ANSWERS["sample_fir"](con).frame) == 8
    assert len(data.ANSWERS["sample_route"](con).frame) == 5


def test_build_saves_geojson(month_dir, tmp_path):
    from adrr_explorer import build, cache
    build.build(month_dir.parent, "202509", tmp_path / "c")
    assert cache.load_json(tmp_path / "c", "fir_geojson")["type"] == "FeatureCollection"


def test_sample_fir_is_european(con):
    assert "AGGGFIR" not in set(data.ANSWERS["sample_fir"](con).frame.airspace_id)


def _haversine(a, b):
    import math
    (lat1, lon1), (lat2, lon2) = a, b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 3440.065 * math.asin(math.sqrt(h))


def test_path_length_shares_use_unrounded_ratio(con):
    from conftest import points
    import collections
    tracks = collections.defaultdict(lambda: collections.defaultdict(list))
    for kind in ("Filed", "Actual"):
        for fid, _, _, _, lat, lon in points(kind):
            tracks[fid][kind].append((lat, lon))
    ratios = []
    for fid, t in tracks.items():
        length = {k: sum(_haversine(a, b) for a, b in zip(v, v[1:])) for k, v in t.items()}
        ratios.append(length["Actual"] / length["Filed"] - 1)
    r = data.ANSWERS["path_length_shares"](con).frame.iloc[0]
    assert abs(r.shorter - sum(x < 0 for x in ratios) / 3) < 1e-9
    assert abs(r.within_1pct - sum(abs(x) <= 0.01 for x in ratios) / 3) < 1e-9


def test_zzz_segments(con):
    f = data.ANSWERS["zzz_segments"](con).frame
    assert f.market_segment.tolist() == ["Other Types"] and f.flights.tolist() == [1]


def _layered(month_dir):
    """Add an airspace with two vertical layers, each numbered from 1."""
    import gzip
    path = month_dir / "FIR_2509.csv.gz"
    text = gzip.open(path, "rt").read()
    sq = [(46.0, 10.0), (48.0, 10.0), (48.0, 14.0), (46.0, 14.0)]
    big = [(45.0, 9.0), (49.0, 9.0), (49.0, 15.0), (47.0, 16.0), (45.0, 15.0)]
    for lo, hi, ring in ((0, 195, sq), (195, 999, big)):
        for seq, (lat, lon) in enumerate(ring, start=1):
            text += f'"LOVVFIR","{lo}","{hi}","{seq}","{lat}","{lon}"\n'
    with gzip.open(path, "wt") as f:
        f.write(text)
    from adrr_explorer import files
    return files.connect(files.month_files(month_dir.parent, "202509"))


def test_geojson_layered_airspace_keeps_one_clean_ring(month_dir):
    con = _layered(month_dir)
    feats = [f for f in data.fir_geojson(con)["features"] if f["properties"]["airspace_id"] == "LOVVFIR"]
    assert len(feats) == 1
    ring = feats[0]["geometry"]["coordinates"][0]
    assert len(ring) == 6  # the 5-vertex layer, closed
    assert feats[0]["properties"]["min_fl"] == 0 and feats[0]["properties"]["max_fl"] == 999


def test_fir_list_counts_layers(month_dir):
    con = _layered(month_dir)
    r = data.ANSWERS["fir_list"](con).frame.set_index("airspace_id").loc["LOVVFIR"]
    assert r.layers == 2 and r.min_fl == 0 and r.max_fl == 999


def test_day_trips_shape(con):
    d = data.day_trips(con, every=1)
    assert d["day"] == "2025-09-01" and d["flights"] == 1 and d["every"] == 1
    assert len(d["trips"]) == 1
    trip = d["trips"][0]
    assert len(trip["p"]) == len(trip["t"]) == 5
    assert trip["t"] == sorted(trip["t"]) and 0 <= trip["t"][0] and trip["t"][-1] <= 86400
    assert d["segments"][trip["s"]] == "Mainline"
    assert all(len(pt) == 2 for pt in trip["p"])


def test_traffic_h3_has_boundaries_at_res_4(con):
    f = data.ANSWERS["traffic_h3"](con).frame
    assert f.boundary.str.startswith("POLYGON").all()
    assert data.H3_RES == 4


def test_day_trips_skip_points_without_position(month_dir):
    import gzip
    from adrr_explorer import files
    path = next(month_dir.glob("Flight_Points_Actual_*"))
    with gzip.open(path, "at") as f:
        f.write('"1","5","01-09-2025 13:00:00","0","",""\n')
    con = files.connect(files.month_files(month_dir.parent, "202509"))
    trip = data.day_trips(con, every=1)["trips"][0]
    assert len(trip["p"]) == len(trip["t"]) == 5


def test_day_trips_drop_longitude_jumps(month_dir):
    import gzip
    from adrr_explorer import files
    path = next(month_dir.glob("Flight_Points_Actual_*"))
    with gzip.open(path, "at") as f:
        f.write('"1","5","01-09-2025 13:00:00","350","35.5","139.8"\n')  # jumps to Tokyo
    con = files.connect(files.month_files(month_dir.parent, "202509"))
    assert data.day_trips(con, every=1)["trips"] == []


def test_day_trips_draws_every_flight_by_default(con):
    d = data.day_trips(con)
    assert d["every"] == 1 and len(d["trips"]) == d["flights"] == 1
