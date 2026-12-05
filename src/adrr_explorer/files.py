"""Find a month's files and open them as DuckDB views with readable columns."""

import hashlib
import re
from pathlib import Path
from typing import Dict, Optional

import duckdb

from adrr_explorer import columns

FLIGHT_FILES = ("flights", "points_filed", "points_actual", "firs_filed",
                "firs_actual", "auas_filed", "auas_actual")
REFERENCE_FILES = ("fir", "route", "airac")

_PATTERN = {
    "flights": "Flights_*.csv.gz",
    "points_filed": "Flight_Points_Filed_*.csv.gz",
    "points_actual": "Flight_Points_Actual_*.csv.gz",
    "firs_filed": "Flight_FIRs_Filed_*.csv.gz",
    "firs_actual": "Flight_FIRs_Actual_*.csv.gz",
    "auas_filed": "Flight_AUAs_Filed_*.csv.gz",
    "auas_actual": "Flight_AUAs_Actual_*.csv.gz",
    "fir": "FIR_*.csv.gz",
    "route": "Route_*.csv.gz",
    "airac": "AIRAC_*.csv.gz",
}

_TS = "%d-%m-%Y %H:%M:%S"
_DUCK_TYPE = {"integer": "BIGINT", "double": "DOUBLE", "string": "VARCHAR",
              "timestamp": "VARCHAR", "date": "VARCHAR"}

#: The CREATE VIEW statement of each dataset, filled by `connect`.
VIEW_SQL: Dict[str, str] = {}


def _cycle(path: Path) -> int:
    return int(re.search(r"_(\d{4})\.csv\.gz$", path.name).group(1))


def month_files(data_dir: Path, month: str) -> Dict[str, Path]:
    """Every dataset of one month folder. Reference files: the highest cycle."""
    folder = Path(data_dir) / month
    found = {}
    for key, pattern in _PATTERN.items():
        matches = sorted(folder.glob(pattern))
        if not matches:
            raise FileNotFoundError(f"No {pattern} in {folder}")
        found[key] = max(matches, key=_cycle) if key in REFERENCE_FILES else matches[0]
    return found


def _select(key: str) -> str:
    out = []
    for c in columns.DATASETS[key].columns:
        src = f'"{c.raw}"'
        if c.type == "timestamp":
            expr = f"strptime({src}, '{_TS}')"
        elif c.type == "date":
            expr = f"strptime({src}, '%d-%b-%y')::DATE"
        elif c.name in ("adep_lat", "adep_lon", "ades_lat", "ades_lon"):
            # Aerodromes without an ICAO code (ZZZZ) are placed at 0,0: unknown.
            pre = c.name[:4]
            expr = (f'CASE WHEN "{pre.upper()} Latitude" = 0 AND "{pre.upper()} Longitude" = 0 '
                    f"THEN NULL ELSE {src} END")
        elif c.type == "string":
            expr = f"nullif({src}, '')"
        else:
            expr = src
        out.append(f"{expr} AS {c.name}")
    return ",\n       ".join(out)


def view_sql(key: str, path: Path) -> str:
    cols = ", ".join(f"'{c.raw}': '{_DUCK_TYPE[c.type]}'" for c in columns.DATASETS[key].columns)
    return (f"CREATE VIEW {key} AS\nSELECT {_select(key)}\n"
            f"FROM read_csv('{path.name}', header = true, columns = {{{cols}}})")


def connect(paths: Dict[str, Path], staging: Optional[Path] = None) -> duckdb.DuckDBPyConnection:
    """An in-memory connection with one view per dataset.

    With *staging*, each file is first converted once to parquet there and the
    view reads the parquet: the month's big files are then scanned in seconds,
    not minutes. `VIEW_SQL` always holds the CSV version, which is what a reader
    would run.
    """
    con = duckdb.connect()
    for key, path in paths.items():
        sql = view_sql(key, path)
        VIEW_SQL[key] = sql
        csv_sql = sql.replace(f"read_csv('{path.name}'", f"read_csv('{path}'")
        if staging is None:
            con.execute(csv_sql)
            continue
        staging.mkdir(parents=True, exist_ok=True)
        # Keyed on the source file and the view: another folder's file of the
        # same name, or a changed column rule, never reuses a stale parquet.
        digest = hashlib.sha1(f"{path.resolve()}\n{csv_sql}".encode()).hexdigest()[:12]
        pq = staging / f"{path.name.removesuffix('.csv.gz')}-{digest}.parquet"
        if not pq.exists() or pq.stat().st_mtime < path.stat().st_mtime:
            body = csv_sql.split(" AS\n", 1)[1]
            tmp = pq.with_suffix(".part")
            con.execute(f"COPY ({body}) TO '{tmp}' (FORMAT parquet)")
            tmp.replace(pq)
        con.execute(f"CREATE VIEW {key} AS SELECT * FROM read_parquet('{pq}')")
    return con
