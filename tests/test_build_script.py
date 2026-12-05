import runpy
import sys

import pytest

from conftest import ROOT


def test_build_without_data_keeps_cache(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "manifest.json").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["build_cache.py", "--data-dir", str(tmp_path / "none"),
                                      "--cache-dir", str(cache)])
    with pytest.raises(SystemExit):
        runpy.run_path(str(ROOT / "scripts" / "build_cache.py"), run_name="__main__")
    assert (cache / "manifest.json").exists()


def test_build_replaces_cache(month_dir, tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "stale.parquet").write_text("x")
    monkeypatch.setattr(sys, "argv", ["build_cache.py", "--data-dir", str(month_dir.parent), "--staging", str(tmp_path / "stage"),
                                      "--cache-dir", str(cache)])
    runpy.run_path(str(ROOT / "scripts" / "build_cache.py"), run_name="__main__")
    assert (cache / "manifest.json").exists() and not (cache / "stale.parquet").exists()
