from adrr_explorer import ui


def test_logo_files_exist():
    for path in (ui.LOGO, ui.MARK):
        assert path.exists() and path.stat().st_size > 1000, path


def test_lockup_is_outlines_woven_from_flights():
    svg = (ui.ASSETS / "adrr-lockup-light.svg").read_text()
    assert "<text" not in svg  # lettering converted to outlines: looks the same everywhere
    assert "clip-path" in svg and svg.count("<path") > 1000  # the letters are filled with flights
    assert "#2990ea" in svg and 'id="bg"' not in svg  # official logo, minus its background


def test_font_licence_ships_with_the_fonts():
    from adrr_explorer import config
    assert (config.STATIC_DIR / "fonts" / "Inter-LICENSE.txt").exists()
