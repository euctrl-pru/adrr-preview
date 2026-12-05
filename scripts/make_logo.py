"""Draw the ADRR logo files into src/adrr_explorer/assets/.

    uv run scripts/make_logo.py

The idea: the letters ADRR are woven from real flights. About 1,400 flown
paths of the busiest day of the month (cache/day_trips.json), laid over Europe,
fill the letters, and one flight in EUROCONTROL blue threads through all four:
one flight among the million the repository holds.

Writes, each in a light (for white pages) and a dark (for dark pages) version:

- adrr-logo-*.svg     the woven wordmark and "AVIATION DATA REPOSITORY FOR RESEARCH"
- adrr-lockup-*.svg   the official EUROCONTROL logo, a divider, then the wordmark
- adrr-lockup-small-* the lockup for a few dozen pixels high (fewer, fainter flights)
- adrr-mark.svg       a round badge of the same flights, for small spaces (favicon)
- static/banner-flights.svg  faint flights for the app's step banners

All lettering is converted to outlines (Inter, SIL Open Font License, in
static/fonts/), so the files look the same everywhere. The EUROCONTROL logo is
the official file from eurocontrol.int (assets/eurocontrol-logo.svg), used as is
apart from dropping its white background square; the dark version swaps its
navy for white: replace it with EUROCONTROL's own reversed logo if brand
guidelines require one.
"""

import json
import random
import re
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

REPO = Path(__file__).resolve().parent.parent
ASSETS = REPO / "src" / "adrr_explorer" / "assets"
FONTS = REPO / "static" / "fonts"
TRIPS = REPO / "cache" / "day_trips.json"

NAVY = "#003366"   # EUROCONTROL navy
BLUE = "#2990ea"   # EUROCONTROL blue
PALE = "#b9dcfb"
SUBTITLE = "AVIATION DATA REPOSITORY FOR RESEARCH"

#: Europe, as the frame the flights are laid out in.
LONS, LATS = (-11.0, 34.0), (35.0, 61.0)


# ---------------------------------------------------------------- lettering

def outline(font_file: Path, text: str, size: float, x: float, baseline: float,
            tracking: float = 0.0):
    """*text* as one SVG path in *font_file* at *size* px. Returns (d, width)."""
    font = TTFont(font_file)
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs)
    cursor = x
    for ch in text:
        name = cmap[ord(ch)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, cursor, baseline)))
        cursor += glyphs[name].width * scale + tracking
    return pen.getCommands(), cursor - tracking - x


# ---------------------------------------------------------------- flights

def _trips():
    trips = [t for t in json.loads(TRIPS.read_text())["trips"] if len(t["p"]) >= 12]
    return trips


def _frame(x0, x1, y0, y1):
    """Lay Europe out over the box x0..x1, y0..y1."""
    def place(lon, lat):
        return (x0 + (lon - LONS[0]) / (LONS[1] - LONS[0]) * (x1 - x0),
                y1 - (lat - LATS[0]) / (LATS[1] - LATS[0]) * (y1 - y0))
    return place


def _d(place, trip) -> str:
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in (place(*p) for p in trip["p"]))


def network(place, n: int, colour: str, width: float, opacity: float, seed: int = 11) -> str:
    random.seed(seed)
    paths = "".join(f'<path d="{_d(place, t)}"/>' for t in random.sample(_trips(), n))
    return (f'<g fill="none" stroke="{colour}" stroke-width="{width}" '
            f'stroke-opacity="{opacity}" stroke-linecap="round">{paths}</g>')


def threaded_flight(place, x0: float, x1: float) -> dict:
    """The flight whose path spans the most of the word from west to east."""
    def span(t):
        xs = [place(*p)[0] for p in t["p"]]
        return min(max(xs), x1) - max(min(xs), x0)
    return max(_trips(), key=span)


# ---------------------------------------------------------------- pieces

def wordmark(dark: bool, x: float = 0, y: float = 0, small: bool = False) -> str:
    """The woven ADRR and the subtitle; 330 x 124 at the origin.

    *small*: for use a few dozen pixels high (the app's top bar). Fewer, fainter
    flights and a heavier threaded one, so the letters stay solid at that size.
    """
    letters, width = outline(FONTS / "Inter-Black.otf", "ADRR", 112, 0, 92, tracking=3)
    sub, sub_w = outline(FONTS / "Inter-Bold.otf", SUBTITLE, 10.4, 0, 116, tracking=2.15)
    base, lines, line_op = ("#164a86", PALE, 0.55) if dark else (NAVY, PALE, 0.45)
    place = _frame(0, width, 6, 96)
    flight = threaded_flight(place, 0, width)
    cid = f"letters-{'dark' if dark else 'light'}{'-small' if small else ''}"
    n, op, thread = (450, line_op * 0.6, 5) if small else (1400, line_op, 2.6)
    return (
        f'<g transform="translate({x},{y})">'
        f'<defs><clipPath id="{cid}"><path d="{letters}"/></clipPath></defs>'
        f'<g clip-path="url(#{cid})">'
        f'<rect x="-2" y="0" width="{width + 4}" height="100" fill="{base}"/>'
        f"{network(place, n, lines, 0.6, op)}"
        f'<path d="{_d(place, flight)}" fill="none" stroke="{BLUE}" stroke-width="{thread}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        "</g>"
        f'<path d="{sub}" fill="{BLUE}" transform="translate({(width - sub_w) / 2:.1f},0)"/>'
        "</g>")


WORD_W, WORD_H = 330, 124


def badge() -> str:
    """The round mark: the same flights in a circle, ringed in blue."""
    place = _frame(4, 96, 8, 92)
    return ('<defs><clipPath id="badge"><circle cx="50" cy="50" r="46"/></clipPath></defs>'
            f'<circle cx="50" cy="50" r="49" fill="{NAVY}"/>'
            f'<g clip-path="url(#badge)">{network(place, 700, PALE, 0.45, 0.35)}</g>'
            f'<circle cx="50" cy="50" r="46.5" fill="none" stroke="{BLUE}" stroke-width="3"/>')


def banner_texture() -> str:
    """Faint flight paths over a wide Europe, for the step banners' right side."""
    w, h = 1200, 300
    place = _frame(380, 1200, -10, 310)
    random.seed(5)
    paths = "".join(
        "<path d=\"M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in (place(*p) for p in t["p"])) + "\"/>"
        for t in random.sample(_trips(), 900))
    return svg(w, h, f'<g fill="none" stroke="{PALE}" stroke-width="0.9" stroke-opacity="0.28" '
                     f'stroke-linecap="round">{paths}</g>')


def eurocontrol(dark: bool) -> str:
    """The official logo's drawing, without its background square or shadow filter."""
    src = (ASSETS / "eurocontrol-logo.svg").read_text()
    inner = src[src.index(">", src.index("<svg")) + 1:src.rindex("</svg>")]
    inner = re.sub(r"<defs>.*?</defs>", "", inner, flags=re.S)
    # The background group ends with its white square: drop exactly that group.
    inner = re.sub(r'<g id="bg">.*?style="fill: #fff"/>\s*</g>', "", inner, count=1, flags=re.S)
    return inner.replace("#036", "#fff") if dark else inner


def svg(width: float, height: float, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{body}</svg>\n')


def lockup(dark: bool, small: bool = False) -> str:
    rule = "rgba(255,255,255,0.35)" if dark else "#c5cdd8"
    ec = f'<svg x="0" y="4" width="116" height="116" viewBox="0 0 100 100">{eurocontrol(dark)}</svg>'
    return svg(500, WORD_H,
               ec + f'<rect x="138" y="18" width="1.5" height="88" fill="{rule}"/>'
               + wordmark(dark, x=162, small=small))


def main() -> None:
    for dark in (False, True):
        name = "dark" if dark else "light"
        (ASSETS / f"adrr-logo-{name}.svg").write_text(svg(WORD_W, WORD_H, wordmark(dark)))
        (ASSETS / f"adrr-lockup-{name}.svg").write_text(lockup(dark))
        (ASSETS / f"adrr-lockup-small-{name}.svg").write_text(lockup(dark, small=True))
    (ASSETS / "adrr-mark.svg").write_text(svg(100, 100, badge()))
    (REPO / "static" / "banner-flights.svg").write_text(banner_texture())
    print("written:", ", ".join(sorted(p.name for p in ASSETS.glob("adrr-*.svg"))))


if __name__ == "__main__":
    main()
