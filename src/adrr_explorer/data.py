"""Every answer the tour shows, as SQL over the views of `files.connect`.

Each answer is a query a reader can copy: the app shows it under its chart.
"""

from dataclasses import dataclass
from typing import Callable, Dict

import duckdb
import pandas as pd

from adrr_explorer import files


@dataclass
class Result:
    frame: pd.DataFrame
    sql: str


def answer(con: duckdb.DuckDBPyConnection, sql: str) -> Result:
    return Result(con.execute(sql).df(), sql.strip())


#: Europe, roughly: where maps are drawn and example flights are picked.
EUROPE = dict(lat_min=34, lat_max=72, lon_min=-25, lon_max=45)

#: Great-circle distance in NM between two positions, as a SQL expression.
def _gc(lat1, lon1, lat2, lon2) -> str:
    return (f"2 * 3440.065 * asin(sqrt(pow(sin(radians({lat2} - {lat1}) / 2), 2) + "
            f"cos(radians({lat1})) * cos(radians({lat2})) * "
            f"pow(sin(radians({lon2} - {lon1}) / 2), 2)))")


SQL: Dict[str, str] = {}

SQL["month_numbers"] = """
SELECT
  (SELECT count(*) FROM flights) AS flights,
  (SELECT count(DISTINCT a) FROM (SELECT adep AS a FROM flights
                                  UNION SELECT ades FROM flights)
   WHERE a <> 'ZZZZ') AS airports,
  (SELECT count(DISTINCT ac_operator) FROM flights WHERE ac_operator <> 'ZZZ') AS operators,
  (SELECT count(DISTINCT ac_type) FROM flights) AS aircraft_types,
  (SELECT count(DISTINCT ac_registration) FROM flights) AS registrations,
  (SELECT count(DISTINCT fir_id) FROM firs_actual
   WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')) AS airspaces_crossed
"""

SQL["daily_flights"] = """
SELECT CAST(fobt AS DATE) AS day, market_segment, count(*) AS flights
FROM flights
GROUP BY ALL
ORDER BY day, market_segment
"""

SQL["example_flights"] = f"""
WITH n AS (
  SELECT ectrl_id, count(*) AS n_firs
  FROM firs_actual
  WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
  GROUP BY ectrl_id
), candidates AS (
  SELECT f.*, n.n_firs,
         row_number() OVER (PARTITION BY market_segment
                            ORDER BY n.n_firs DESC, f.ectrl_id) AS rank
  FROM flights f JOIN n USING (ectrl_id)
  WHERE adep <> ades AND ac_operator <> 'ZZZ'
    AND market_segment <> 'Other Types'
    AND adep_lat BETWEEN {EUROPE['lat_min']} AND {EUROPE['lat_max']}
    AND adep_lon BETWEEN {EUROPE['lon_min']} AND {EUROPE['lon_max']}
    AND ades_lat BETWEEN {EUROPE['lat_min']} AND {EUROPE['lat_max']}
    AND ades_lon BETWEEN {EUROPE['lon_min']} AND {EUROPE['lon_max']}
)
SELECT ectrl_id, adep, ades, ac_type, ac_operator, market_segment,
       distance_nm, n_firs,
       adep || ' → ' || ades || ' · ' || ac_operator || ' ' || ac_type
         || ' (' || market_segment || ')' AS label
FROM candidates
WHERE rank = 1
ORDER BY n_firs DESC, ectrl_id
"""

SQL["sample_flights"] = """
SELECT * FROM flights ORDER BY hash(ectrl_id) LIMIT 200
"""

SQL["airports"] = """
WITH dep AS (
  SELECT adep AS icao, any_value(adep_lat) AS lat, any_value(adep_lon) AS lon,
         count(*) AS departures
  FROM flights WHERE adep_lat IS NOT NULL GROUP BY adep
), arr AS (
  SELECT ades AS icao, any_value(ades_lat) AS lat, any_value(ades_lon) AS lon,
         count(*) AS arrivals
  FROM flights WHERE ades_lat IS NOT NULL GROUP BY ades
)
SELECT icao, coalesce(dep.lat, arr.lat) AS lat, coalesce(dep.lon, arr.lon) AS lon,
       coalesce(departures, 0) AS departures, coalesce(arrivals, 0) AS arrivals
FROM dep FULL JOIN arr USING (icao)
ORDER BY departures + arrivals DESC
"""

SQL["segments"] = """
SELECT market_segment, count(*) AS flights,
       count(*) / sum(count(*)) OVER () AS share
FROM flights
GROUP BY market_segment
ORDER BY flights DESC
"""

SQL["departure_heat"] = """
SELECT isodow(aobt) - 1 AS weekday, hour(aobt) AS hour, count(*) AS flights
FROM flights
GROUP BY ALL
ORDER BY weekday, hour
"""

SQL["offblock_delay_hist"] = """
SELECT CAST(floor(least(greatest(epoch(aobt - fobt) / 60, -30), 120) / 5) * 5 AS INTEGER) AS minutes,
       count(*) AS flights
FROM flights
GROUP BY minutes
ORDER BY minutes
"""


def _delay_by_segment(actual: str, filed: str) -> str:
    return f"""
SELECT market_segment,
       quantile_cont(delay, 0.25) AS p25,
       median(delay) AS median,
       quantile_cont(delay, 0.75) AS p75
FROM (SELECT market_segment, epoch({actual} - {filed}) / 60 AS delay FROM flights)
GROUP BY market_segment
ORDER BY median DESC
"""


SQL["delay_by_segment"] = _delay_by_segment("aobt", "fobt")
SQL["arrival_delay_by_segment"] = _delay_by_segment("actual_arr", "filed_arr")

SQL["extra_distance"] = f"""
WITH gc AS (
  SELECT market_segment, distance_nm,
         {_gc('adep_lat', 'adep_lon', 'ades_lat', 'ades_lon')} AS great_circle_nm
  FROM flights
  WHERE adep_lat IS NOT NULL AND ades_lat IS NOT NULL
)
SELECT market_segment, count(*) AS flights,
       median(100 * (distance_nm / great_circle_nm - 1)) AS median_extra_pct
FROM gc
WHERE great_circle_nm >= 50
GROUP BY market_segment
ORDER BY median_extra_pct DESC
"""

SQL["requested_fl_hist"] = """
SELECT requested_fl // 20 * 20 AS fl, market_segment, count(*) AS flights
FROM flights
WHERE requested_fl > 0
GROUP BY ALL
ORDER BY fl, market_segment
"""

SQL["null_counts"] = """
SELECT 'requested_fl' AS "column", count(*) FILTER (WHERE requested_fl IS NULL) AS nulls FROM flights
UNION ALL
SELECT 'ac_registration', count(*) FILTER (WHERE ac_registration IS NULL) FROM flights
UNION ALL
SELECT 'adep_lat', count(*) FILTER (WHERE adep_lat IS NULL) FROM flights
UNION ALL
SELECT 'zzz_operator', count(*) FILTER (WHERE ac_operator = 'ZZZ') FROM flights
UNION ALL
SELECT 'zzzz_aerodrome', count(*) FILTER (WHERE adep = 'ZZZZ' OR ades = 'ZZZZ') FROM flights
"""


SQL["zzz_segments"] = """
SELECT market_segment, count(*) AS flights
FROM flights
WHERE ac_operator = 'ZZZ'
GROUP BY market_segment
ORDER BY flights DESC
"""


def _dataset_sizes_sql() -> str:
    parts = []
    for key in files.FLIGHT_FILES + files.REFERENCE_FILES:
        flights = "count(DISTINCT ectrl_id)" if key in files.FLIGHT_FILES else "NULL"
        parts.append(f"SELECT '{key}' AS dataset, count(*) AS rows, "
                     f"{flights} AS flights FROM {key}")
    return "\nUNION ALL\n".join(parts)


SQL["dataset_sizes"] = _dataset_sizes_sql()


def _whole_flights(table: str, rows: int = 200) -> str:
    """Every row of the first flights (by hash of their id) until `rows` are reached."""
    return f"""
WITH ids AS (
  SELECT ectrl_id, count(*) AS n FROM {table} GROUP BY ectrl_id
), pick AS (
  SELECT ectrl_id,
         sum(n) OVER (ORDER BY hash(ectrl_id), ectrl_id ROWS UNBOUNDED PRECEDING) - n AS before
  FROM ids
)
SELECT t.* FROM {table} t JOIN pick USING (ectrl_id)
WHERE pick.before < {rows}
ORDER BY t.ectrl_id, t.seq
"""


for _t in ("points_actual", "points_filed", "firs_actual", "auas_actual"):
    SQL[f"sample_{_t}"] = _whole_flights(_t)

#: H3 resolution for the traffic map: hexagons of about 1,770 km² (edge ≈ 26 km).
H3_RES = 4

SQL["traffic_h3"] = f"""
-- needs DuckDB's community h3 extension: INSTALL h3 FROM community; LOAD h3;
WITH cells AS (
  SELECT h3_latlng_to_cell(lat, lon, {H3_RES}) AS h3, count(*) AS points
  FROM points_actual
  WHERE fl >= 100 AND lat BETWEEN 25 AND 72 AND lon BETWEEN -30 AND 45
  GROUP BY h3
)
SELECT h3_h3_to_string(h3) AS cell, points, h3_cell_to_boundary_wkt(h3) AS boundary
FROM cells
ORDER BY points DESC
"""

_PATH_LENGTHS = f"""
WITH legs AS (
  SELECT 'filed' AS kind, ectrl_id, lat, lon,
         lag(lat) OVER w AS prev_lat, lag(lon) OVER w AS prev_lon
  FROM points_filed WINDOW w AS (PARTITION BY ectrl_id ORDER BY seq)
  UNION ALL
  SELECT 'actual', ectrl_id, lat, lon,
         lag(lat) OVER w, lag(lon) OVER w
  FROM points_actual WINDOW w AS (PARTITION BY ectrl_id ORDER BY seq)
), lengths AS (
  SELECT ectrl_id,
         sum(nm) FILTER (WHERE kind = 'filed') AS filed_nm,
         sum(nm) FILTER (WHERE kind = 'actual') AS actual_nm
  FROM (SELECT kind, ectrl_id, {_gc('prev_lat', 'prev_lon', 'lat', 'lon')} AS nm
        FROM legs WHERE prev_lat IS NOT NULL)
  GROUP BY ectrl_id
), ratio AS (
  SELECT ectrl_id, 100 * (actual_nm / filed_nm - 1) AS pct
  FROM lengths WHERE filed_nm > 0 AND actual_nm > 0
)"""

SQL["path_length_diff"] = _PATH_LENGTHS + """
SELECT CAST(round(least(greatest(pct, -10), 20)) AS INTEGER) AS pct, count(*) AS flights
FROM ratio
GROUP BY 1
ORDER BY 1
"""

SQL["path_length_shares"] = _PATH_LENGTHS + """
SELECT avg(CAST(abs(pct) <= 1 AS DOUBLE)) AS within_1pct,
       avg(CAST(pct < 0 AS DOUBLE)) AS shorter,
       median(pct) AS median_pct
FROM ratio
"""

SQL["fir_traffic"] = """
SELECT fir_id, count(DISTINCT ectrl_id) AS flights,
       sum(epoch(exit_time - entry_time)) / 3600 AS hours
FROM firs_actual
WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
GROUP BY fir_id
ORDER BY flights DESC
"""

SQL["fir_hourly"] = """
WITH top AS (
  SELECT fir_id FROM firs_actual
  WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN')
  GROUP BY fir_id ORDER BY count(DISTINCT ectrl_id) DESC LIMIT 15
)
SELECT fir_id, hour(entry_time) AS hour, count(*) AS flights
FROM firs_actual JOIN top USING (fir_id)
GROUP BY ALL
ORDER BY fir_id, hour
"""

SQL["fir_sequence_match"] = """
WITH filed AS (
  SELECT ectrl_id, string_agg(fir_id, ' > ' ORDER BY seq) AS path
  FROM firs_filed WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN') GROUP BY ectrl_id
), actual AS (
  SELECT ectrl_id, string_agg(fir_id, ' > ' ORDER BY seq) AS path
  FROM firs_actual WHERE fir_id NOT IN ('TAXI_OUT', 'TAXI_IN') GROUP BY ectrl_id
)
SELECT CASE WHEN filed.path IS NOT DISTINCT FROM actual.path THEN 'same' ELSE 'different' END AS outcome,
       count(*) AS flights
FROM filed FULL JOIN actual USING (ectrl_id)
GROUP BY outcome
ORDER BY outcome DESC
"""

SQL["aua_traffic"] = """
SELECT aua_id, count(DISTINCT ectrl_id) AS flights,
       sum(epoch(exit_time - entry_time)) / 3600 AS hours
FROM auas_actual
WHERE aua_id <> 'ATC_UNK'
GROUP BY aua_id
ORDER BY flights DESC
LIMIT 20
"""

SQL["aua_unknown_share"] = """
SELECT count(DISTINCT ectrl_id) FILTER (WHERE aua_id = 'ATC_UNK')
       / count(DISTINCT ectrl_id) AS share
FROM auas_actual
"""

SQL["taxi_times"] = """
SELECT CASE fir_id WHEN 'TAXI_OUT' THEN 'out' ELSE 'in' END AS kind,
       median(epoch(exit_time - entry_time) / 60) AS median_min,
       quantile_cont(epoch(exit_time - entry_time) / 60, 0.9) AS p90_min
FROM firs_actual
WHERE fir_id IN ('TAXI_OUT', 'TAXI_IN')
GROUP BY kind
ORDER BY kind DESC
"""


SQL["fir_list"] = """
SELECT airspace_id,
       CASE WHEN airspace_id LIKE '%FIR' THEN 'FIR'
            WHEN airspace_id LIKE '%UIR' THEN 'UIR' ELSE 'other' END AS kind,
       min(min_fl) AS min_fl, max(max_fl) AS max_fl,
       count(DISTINCT (min_fl, max_fl)) AS layers, count(*) AS vertices
FROM fir
GROUP BY airspace_id
ORDER BY airspace_id
"""

SQL["sample_fir"] = """
SELECT * FROM fir
WHERE airspace_id IN (SELECT airspace_id FROM fir GROUP BY airspace_id
                      HAVING avg(lat) BETWEEN 34 AND 72 AND avg(lon) BETWEEN -25 AND 45)
ORDER BY airspace_id, seq
LIMIT 200
"""

SQL["sample_route"] = """
SELECT * FROM route ORDER BY route_id, seq LIMIT 200
"""

SQL["route_counts"] = """
SELECT count(DISTINCT route_id) AS routes, count(*) AS points FROM route
"""

SQL["airac"] = """
SELECT cycle, date_from, date_to FROM airac ORDER BY cycle
"""

SQL["route_lines"] = """
SELECT route_id, seq, lat, lon
FROM route
WHERE route_id IN (
  SELECT route_id FROM route GROUP BY route_id
  HAVING min(lat) >= 25 AND max(lat) <= 72 AND min(lon) >= -30 AND max(lon) <= 45
)
ORDER BY route_id, seq
"""


def _from_sql(name: str) -> Callable[[duckdb.DuckDBPyConnection], Result]:
    def run(con):
        return answer(con, SQL[name])
    run.__name__ = name
    return run


#: name -> function(con) -> Result. Everything `build` saves, except per flight.
ANSWERS: Dict[str, Callable[[duckdb.DuckDBPyConnection], Result]] = {}


def register_sql_answers() -> None:
    for name in SQL:
        ANSWERS.setdefault(name, _from_sql(name))


register_sql_answers()


def _traffic_h3(con: duckdb.DuckDBPyConnection) -> Result:
    con.execute("INSTALL h3 FROM community; LOAD h3;")
    return answer(con, SQL["traffic_h3"])


ANSWERS["traffic_h3"] = _traffic_h3


def per_flight(con: duckdb.DuckDBPyConnection, ectrl_id: int) -> Dict[str, Result]:
    """One flight in every flight file: its row, points, FIR and AUA crossings."""
    i = int(ectrl_id)

    def both(table: str, cols: str) -> str:
        return (f"SELECT 'filed' AS kind, {cols} FROM {table}_filed WHERE ectrl_id = {i}\n"
                f"UNION ALL\n"
                f"SELECT 'actual' AS kind, {cols} FROM {table}_actual WHERE ectrl_id = {i}\n"
                f"ORDER BY kind, seq")

    return {
        "flight": answer(con, f"SELECT * FROM flights WHERE ectrl_id = {i}"),
        "points": answer(con, both("points", "seq, time_over, fl, lat, lon")),
        "firs": answer(con, both("firs", "seq, fir_id, entry_time, exit_time")),
        "auas": answer(con, both("auas", "seq, aua_id, entry_time, exit_time")),
    }


#: name -> function(con) -> JSON-able object, saved with `cache.save_json`.
JSON_ANSWERS: Dict[str, Callable[[duckdb.DuckDBPyConnection], object]] = {}



def fir_geojson(con: duckdb.DuckDBPyConnection) -> dict:
    """FIR/UIR boundaries as GeoJSON, European ones only.

    Skipped: an airspace whose longitudes span more than 180° (it crosses the
    antimeridian and would be drawn across the whole map) or whose centre lies
    outside lat 25..75, lon -40..50.
    """
    frame = con.execute(
        "SELECT airspace_id, min_fl, max_fl, seq, lat, lon FROM fir "
        "ORDER BY airspace_id, min_fl, max_fl, seq").df()
    features = []
    for airspace_id, a in frame.groupby("airspace_id", sort=True):
        # An airspace can hold several vertical layers, each numbered from 1:
        # draw the layer with the most vertices, labelled with the overall limits.
        layers = a.groupby(["min_fl", "max_fl"], sort=False)
        g = max((layer for _, layer in layers), key=len)
        if g.lon.max() - g.lon.min() > 180:
            continue
        if not (25 <= g.lat.mean() <= 75 and -40 <= g.lon.mean() <= 50):
            continue
        ring = [[float(lon), float(lat)] for lat, lon in zip(g.lat, g.lon)]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        features.append({
            "type": "Feature", "id": airspace_id,
            "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": {"airspace_id": airspace_id, "min_fl": int(a.min_fl.min()),
                           "max_fl": int(a.max_fl.max())},
        })
    return {"type": "FeatureCollection", "features": features}


JSON_ANSWERS["fir_geojson"] = fir_geojson



#: Market segments in the order the replay's colours are indexed by.
SEGMENTS = ["Mainline", "Lowcost", "Regional Aircraft", "Business Aviation",
            "Charter", "All-Cargo", "Other Types"]


def day_trips(con: duckdb.DuckDBPyConnection, every: int = 1) -> dict:
    """The busiest day's flown paths, one flight in *every*, for the animated replay.

    Each trip: `p` positions [lon, lat] rounded to 3 decimals (~100 m), `t` seconds
    since midnight UTC, `s` the index of its market segment in `segments`.
    Points outside the day are clipped.
    """
    day, flights = con.execute("""
        SELECT CAST(aobt AS DATE) AS day, count(*) AS flights FROM flights
        GROUP BY day ORDER BY flights DESC, day LIMIT 1""").fetchone()
    rows = con.execute(f"""
        SELECT p.ectrl_id, f.market_segment,
               list([round(p.lon, 3), round(p.lat, 3)] ORDER BY p.seq) AS path,
               list(CAST(epoch(p.time_over - DATE '{day}') AS INTEGER) ORDER BY p.seq) AS ts
        FROM points_actual p JOIN flights f USING (ectrl_id)
        WHERE CAST(p.time_over AS DATE) = DATE '{day}' AND hash(p.ectrl_id) % {int(every)} = 0
          AND p.lat IS NOT NULL AND p.lon IS NOT NULL
        GROUP BY ALL
        HAVING count(*) >= 2
        ORDER BY p.ectrl_id""").fetchall()
    index = {s: i for i, s in enumerate(SEGMENTS)}
    trips = [{"p": [[float(x), float(y)] for x, y in path], "t": [int(v) for v in ts],
              "s": index.get(seg, len(SEGMENTS) - 1)} for _, seg, path, ts in rows]
    # A jump of more than 30° of longitude between two points is a bad position
    # (or the antimeridian): it would draw a line across the whole map.
    trips = [t for t in trips
             if all(abs(a[0] - b[0]) <= 30 for a, b in zip(t["p"], t["p"][1:]))]
    return {"day": str(day), "flights": int(flights), "every": int(every),
            "segments": SEGMENTS, "trips": trips}


JSON_ANSWERS["day_trips"] = day_trips
