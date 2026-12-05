from adrr_explorer import style


def test_page_css_uses_eurocontrol_colours():
    css = style.page_css()
    assert style.NAVY == "#003366" and style.BLUE == "#2990ea"
    assert style.NAVY in css and style.BLUE in css
    assert "#4f46e5" not in css and "79,70,229" not in css and "00a3a3" not in css


def test_cards_have_a_navy_header_strip_not_a_top_border():
    css = style.page_css()
    card = css[css.index(".ex-card {"):css.index("}", css.index(".ex-card {"))]
    assert "border-top" not in card
    assert ".ex-card h4" in css and style.NAVY in css[css.index(".ex-card h4"):][:200]


def test_theme_uses_navy_and_inter_headings():
    import tomllib
    from adrr_explorer import config
    cfg = tomllib.loads((config.REPO / ".streamlit" / "config.toml").read_text())
    assert cfg["theme"]["primaryColor"] == style.NAVY
    assert cfg["theme"]["headingFont"].startswith("Inter")
    for face in cfg["theme"]["fontFaces"]:
        assert (config.STATIC_DIR / "fonts" / face["url"].rsplit("/", 1)[1]).exists()


def test_segment_colours_cover_all_segments():
    assert set(style.SEGMENT_COLOUR) == {
        "Mainline", "Lowcost", "Regional Aircraft", "Business Aviation",
        "Charter", "All-Cargo", "Other Types"}
    assert style.SEGMENT_COLOUR["Other Types"] == style.NEUTRAL


def test_page_css_enlarges_top_bar_logo():
    css = style.page_css()
    assert "stHeaderLogo" in css or "stLogo" in css


def test_banner_has_a_phone_layout():
    css = style.page_css()
    phone = css[css.index("@media (max-width: 640px)"):]
    assert ".ex-banner" in phone and ".ex-dot" in phone



def test_static_files_are_addressed_relative_to_the_app():
    css = style.page_css()
    assert "url('app/static/" in css and "url('/app" not in css
