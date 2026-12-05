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
    assert any("ex-banner" in m.value and ">Start<" in m.value for m in at.markdown)


def test_start_shows_numbers_and_files(built_cache):
    at = run_step("start")
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Flight Points Actual" in text and "ex-numbox" in text
    assert len(at.get("plotly_chart")) >= 1


def test_flights_renders(built_cache):
    at = run_step("flights")
    assert not at.exception
    assert len(at.get("plotly_chart")) >= 6
    assert len(at.dataframe) == 1


def test_preview_config_has_help():
    from adrr_explorer import columns, ui
    cfg = ui.column_config("flights")
    assert set(cfg) == {c.name for c in columns.DATASETS["flights"].columns}
    assert all(v["help"] for v in cfg.values())


def test_trajectories_renders(built_cache):
    at = run_step("trajectories")
    assert not at.exception
    assert at.selectbox and len(at.get("plotly_chart")) >= 4
    assert not at.get("deck_gl_json_chart")


def test_airspaces_renders(built_cache):
    at = run_step("airspaces")
    assert not at.exception
    assert len(at.get("plotly_chart")) >= 5 and len(at.tabs) >= 2


def test_reference_renders(built_cache):
    at = run_step("reference")
    assert not at.exception
    assert len(at.get("plotly_chart")) >= 2
    assert any("2509" in w.value or "AIRAC" in w.value for w in at.warning)


def test_presenter_mode_hides_queries(built_cache):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "tests" / "step_app.py"), default_timeout=30)
    at.query_params["step"] = "flights"
    at.session_state["present"] = True
    at.run()
    assert not at.exception
    assert not [e for e in at.expander if "query" in e.label]


def test_queries_shown_by_default(built_cache):
    at = run_step("flights")
    assert [e for e in at.expander if "query" in e.label]


def test_full_name_is_right(built_cache):
    at = run_step("start")
    text = " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)
    assert "Aviation Data Repository for Research" in text and "R&D" not in text



def test_banner_marks_the_current_step():
    from adrr_explorer import ui
    html = ui.banner_html("trajectories", "Every flight has two paths.")
    assert html.count("class='ex-dot") == 5
    assert "<h1>Trajectories</h1>" in html and "Every flight has two paths." in html
    assert "ex-dot done" in html and "ex-dot on" in html
    # Relative: on Streamlit Cloud the app runs under /~/+/.
    assert "href='flights' target='_self'" in html and "href='./' target='_self'" in html
    assert "href='/" not in html


def test_banner_links_keep_presenter_mode(monkeypatch):
    from adrr_explorer import ui
    monkeypatch.setattr(ui, "presenting", lambda: True)
    html = ui.banner_html("flights", "lead")
    assert "href='trajectories?present' target='_self'" in html and "href='./?present'" in html



def test_static_page_frame_resolves_inside_the_app():
    from adrr_explorer import ui
    page = ui.static_frame_html("app/static/hero-x.html")
    assert "app/static/hero-x.html" in page and "/app/static" not in page
    assert "location.replace" in page and "document.baseURI" in page
