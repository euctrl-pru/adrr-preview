from adrr_explorer import style


def test_page_css_uses_indigo():
    css = style.page_css()
    assert "#4f46e5" in css and "0,163,163" not in css and "00a3a3" not in css


def test_segment_colours_cover_all_segments():
    assert set(style.SEGMENT_COLOUR) == {
        "Mainline", "Lowcost", "Regional Aircraft", "Business Aviation",
        "Charter", "All-Cargo", "Other Types"}
    assert style.SEGMENT_COLOUR["Other Types"] == style.NEUTRAL


def test_page_css_enlarges_top_bar_logo():
    css = style.page_css()
    assert "stHeaderLogo" in css or "stLogo" in css
