from adrr_explorer import ui


def test_logo_files_exist():
    for path in (ui.LOGO, ui.MARK):
        assert path.exists() and path.stat().st_size > 1000, path


def test_lockup_holds_official_logo_and_wordmark():
    svg = (ui.ASSETS / "adrr-lockup-light.svg").read_text()
    assert "ADRR" in svg and "AVIATION DATA REPOSITORY FOR RESEARCH" in svg
    assert "#2990ea" in svg and 'id="bg"' not in svg  # official drawing, minus its background
