from adrr_explorer import hero

TRIPS = {"day": "2025-09-05", "flights": 33815, "every": 6,
         "segments": ["Mainline", "Lowcost"],
         "trips": [{"p": [[4.7, 52.3], [2.5, 49.0]], "t": [3600, 7200], "s": 0}]}


def test_hero_html_embeds_trips_and_layer():
    html = hero.html(TRIPS)
    assert "TripsLayer" in html and '"t": [3600, 7200]' in html
    assert "Friday 5 September 2025" in html and "33,815" in html


def test_hero_html_cannot_close_its_script():
    evil = dict(TRIPS, segments=["</script><b>x</b>", "Lowcost"])
    html = hero.html(evil)
    assert "</script><b>" not in html


def test_hero_colours_follow_segments():
    html = hero.html(TRIPS)
    assert "[61, 111, 217]" in html  # Mainline #3d6fd9


def test_hero_page_written_once_per_content(tmp_path):
    url = hero.publish(TRIPS, tmp_path)
    assert url.startswith("app/static/hero-") and url.endswith(".html")
    page = tmp_path / url.rsplit("/", 1)[1]
    assert "TripsLayer" in page.read_text()
    assert hero.publish(TRIPS, tmp_path) == url and len(list(tmp_path.iterdir())) == 1


def test_controls_clear_of_map_credit():
    import re
    css = re.search(r"\.ctl \{([^}]*)\}", hero.html(TRIPS).replace("{{", "{").replace("}}", "}")).group(1)
    assert "top:" in css and "bottom:" not in css  # the credit owns the bottom-right corner


def test_replay_starts_at_2x():
    page = hero.html(TRIPS)
    assert "speed = 2," in page
    assert '<button data-speed="1">1×</button>' in page
    assert '<button data-speed="2" class="on">2×</button>' in page
    assert '<button data-speed="3">3×</button>' in page
    # 1× is the old half speed: the whole day in 150 seconds.
    assert "BASE = DAY / 150" in page


def test_replay_has_a_fullscreen_button():
    page = hero.html(TRIPS)
    assert 'id="full"' in page and "requestFullscreen" in page and "exitFullscreen" in page


def test_replay_has_a_phone_layout():
    assert "@media (max-width: 640px)" in hero.html(TRIPS)


def test_replay_shows_the_adrr_logo():
    page = hero.html(TRIPS)
    assert 'id="logo"' in page and "data:image/png;base64," in page


def test_replay_works_full_screen_on_phones():
    page = hero.html(TRIPS)
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in page
    assert "@media (max-height: 480px)" in page
    assert "webkitRequestFullscreen" in page
    assert "window.self !== window.top" in page


def test_segments_can_be_switched_on_and_off():
    page = hero.html(TRIPS)
    assert page.count("<button class='seg on' data-s=") == len(TRIPS["segments"])
    assert "shown.has(d.s)" in page                     # the layer draws only shown segments
    assert ".legend {" in page and "pointer-events: none" not in page.split(".legend {")[1].split("}")[0]


def test_flights_are_drawn_below_the_map_labels():
    page = hero.html(TRIPS)
    assert "interleaved: true" in page and "beforeId: labelsFrom" in page


def test_double_click_shows_only_that_segment():
    page = hero.html(TRIPS)
    assert "b.ondblclick" in page and "solo(" in page


def test_texts_say_every_flight_when_all_are_drawn():
    page = hero.html(dict(TRIPS, every=1))
    assert "every flight drawn" in page and "one in 1" not in page
    assert "flights in the air</div>" in page and "(estimate)" not in page


def test_texts_say_a_sample_when_some_are_drawn():
    page = hero.html(dict(TRIPS, every=6))
    assert "one in 6 drawn" in page and "flights in the air (estimate)" in page


def test_flights_are_thin_comets_that_keep_their_colour():
    page = hero.html(TRIPS)
    assert "TRAIL = 1500" in page                      # a 25-minute tail
    assert "blendColorDstFactor: 'one'" not in page    # additive glow burnt the hubs to white
