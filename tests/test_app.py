from streamlit.testing.v1 import AppTest

from adrr_explorer import config
from conftest import ROOT, run_step

APP = str(ROOT / "streamlit_app.py")


def test_app_without_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "none")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert "build_cache.py" in at.info[0].value


def test_start_renders(built_cache):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "Start"


def test_start_shows_numbers_and_files(built_cache):
    at = run_step("start")
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Flight Points Actual" in text and "ex-numbox" in text
    assert len(at.get("plotly_chart")) >= 1
