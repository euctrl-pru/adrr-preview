import datetime

import pytest

from adrr_explorer import files


def test_month_files_finds_all(month_dir):
    paths = files.month_files(month_dir.parent, "202509")
    assert set(paths) == set(files.FLIGHT_FILES + files.REFERENCE_FILES)


def test_month_files_picks_highest_cycle(month_dir):
    assert files.month_files(month_dir.parent, "202509")["fir"].name == "FIR_2509.csv.gz"


def test_month_files_missing_raises(month_dir):
    next(month_dir.glob("Flights_*")).unlink()
    with pytest.raises(FileNotFoundError, match="Flights_"):
        files.month_files(month_dir.parent, "202509")


def test_views_rename_and_parse(con):
    row = con.execute("select ectrl_id, aobt, market_segment from flights where ectrl_id=1").fetchone()
    assert isinstance(row[1], datetime.datetime)
    assert row[2] == "Mainline"
    assert con.execute("select count(*) from points_actual").fetchone()[0] > 0
    assert con.execute("select typeof(date_from) from airac limit 1").fetchone()[0] == "DATE"


def test_unknown_aerodrome_position_is_null(con):
    lat, lon, rfl = con.execute("select adep_lat, adep_lon, requested_fl from flights where ectrl_id=3").fetchone()
    assert lat is None and lon is None and rfl is None


def test_connect_with_staging_reads_parquet(month_dir, tmp_path):
    paths = files.month_files(month_dir.parent, "202509")
    con = files.connect(paths, tmp_path / "stage")
    assert list((tmp_path / "stage").glob("FIR_2509-*.parquet"))
    assert con.execute("select count(*) from flights").fetchone()[0] == 3
    assert "read_csv('Flights_" in files.VIEW_SQL["flights"]


def test_staging_keyed_on_source(month_dir, tmp_path):
    import shutil
    other = tmp_path / "other" / "202509"
    shutil.copytree(month_dir, other)
    import gzip
    with gzip.open(next(other.glob("Flights_*")), "at") as f:
        f.write('"4","EHAM","52.3","4.7","EGLL","51.4","-0.4","04-09-2025 08:00:00","04-09-2025 09:00:00",'
                '"04-09-2025 08:00:00","04-09-2025 09:00:00","A320","KLM","PHX","S","Mainline","300","200"\n')
    stage = tmp_path / "stage"
    files.connect(files.month_files(month_dir.parent, "202509"), stage)
    con = files.connect(files.month_files(other.parent, "202509"), stage)
    assert con.execute("select count(*) from flights").fetchone()[0] == 4
