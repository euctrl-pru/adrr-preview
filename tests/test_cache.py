import pandas as pd
import pytest

from adrr_explorer import build, cache, data


def test_cache_roundtrip(tmp_path):
    r = data.Result(pd.DataFrame({"a": [1]}), "select 1 as a")
    cache.save(tmp_path, "flight/1/points", r)
    got = cache.load(tmp_path, "flight/1/points")
    assert got.sql == "select 1 as a" and got.frame.a.tolist() == [1]


def test_cache_missing(tmp_path):
    with pytest.raises(cache.Missing):
        cache.load(tmp_path, "nothing")


def test_build_writes_manifest(month_dir, tmp_path):
    m = build.build(month_dir.parent, "202509", tmp_path / "cache")
    assert m["month"] == "202509" and "sample_flights" in m["answers"]
    assert "flight/1/points" in m["answers"] and m["fir_cycle"] == "2509"
    assert cache.exists(tmp_path / "cache")
    sizes = cache.load(tmp_path / "cache", "dataset_sizes").frame
    assert (sizes.file_mb >= 0).all() and len(sizes) == 10
