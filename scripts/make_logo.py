"""Draw the ADRR logo files into src/adrr_explorer/assets/.

    uv run scripts/make_logo.py

Writes, each in a light (for white pages) and a dark (for dark pages) version:

- adrr-mark.svg       the round badge alone (favicon, small spaces)
- adrr-logo-*.svg     badge + ADRR wordmark
- adrr-lockup-*.svg   the official EUROCONTROL logo, a divider, then the ADRR logo

The EUROCONTROL logo is the official file from eurocontrol.int
(assets/eurocontrol-logo.svg), used as is apart from dropping its white
background square. The dark version swaps its navy for white; replace it with
EUROCONTROL's own reversed logo if brand guidelines require one.
"""

import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "src" / "adrr_explorer" / "assets"

NAVY = "#003366"   # EUROCONTROL navy
BLUE = "#2990ea"   # EUROCONTROL blue
FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"


def badge(x: float = 0, y: float = 0, size: float = 100, ring: str = "") -> str:
    """The ADRR mark: archive layers with a flight trajectory of points across them."""
    s = size / 100
    stroke = f' stroke="{ring}" stroke-width="2.5"' if ring else ""
    slabs = "".join(
        f'<rect x="{24 + 3 * i}" y="{60 + 9 * i}" width="{52 - 6 * i}" height="6.5" rx="3.25" '
        f'fill="{BLUE}" fill-opacity="{1 - 0.28 * i:.2f}"/>'
        for i in range(3))
    # A climbing trajectory, drawn as the points a flight file records.
    pts = [(17, 57), (29, 50.5), (41, 44.5), (53, 38.5), (65, 32), (77, 25)]
    path = "M17,57 C35,47 58,38 80,23.5"
    dots = "".join(f'<circle cx="{px}" cy="{py}" r="2.6" fill="#fff"/>' for px, py in pts[:-1])
    head = pts[-1]
    return (
        f'<g transform="translate({x},{y}) scale({s})">'
        f'<circle cx="50" cy="50" r="47"{stroke} fill="{NAVY}"/>'
        f"{slabs}"
        f'<path d="{path}" fill="none" stroke="#fff" stroke-width="2" stroke-opacity="0.55"/>'
        f"{dots}"
        f'<circle cx="{head[0]}" cy="{head[1]}" r="6" fill="{BLUE}" fill-opacity="0.45"/>'
        f'<circle cx="{head[0]}" cy="{head[1]}" r="3.6" fill="#fff"/>'
        "</g>")


def wordmark(x: float, y: float, ink: str) -> str:
    return (
        f'<text x="{x}" y="{y + 52}" font-family="{FONT}" font-weight="800" font-size="62" '
        f'letter-spacing="1" fill="{ink}">ADRR</text>'
        f'<text x="{x + 2}" y="{y + 74}" font-family="{FONT}" font-weight="700" font-size="9.6" '
        f'letter-spacing="2.1" fill="{BLUE}">AVIATION DATA REPOSITORY FOR RESEARCH</text>')


def svg(width: float, height: float, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{body}</svg>\n')


def eurocontrol(dark: bool) -> str:
    """The official logo's drawing, without its background square or shadow filter."""
    src = (ASSETS / "eurocontrol-logo.svg").read_text()
    inner = src[src.index(">", src.index("<svg")) + 1:src.rindex("</svg>")]
    inner = re.sub(r"<defs>.*?</defs>", "", inner, flags=re.S)
    # The background group ends with its white square: drop exactly that group.
    inner = re.sub(r'<g id="bg">.*?style="fill: #fff"/>\s*</g>', "", inner, count=1, flags=re.S)
    if dark:
        inner = inner.replace("#036", "#fff")
    return inner


def logo(dark: bool) -> str:
    ink = "#fff" if dark else NAVY
    return svg(400, 100, badge(0, 0, 100, ring=BLUE if dark else "") + wordmark(116, 8, ink))


def lockup(dark: bool) -> str:
    ink = "#fff" if dark else NAVY
    rule = "rgba(255,255,255,0.35)" if dark else "#c5cdd8"
    ec = f'<svg x="0" y="-4" width="108" height="108" viewBox="0 0 100 100">{eurocontrol(dark)}</svg>'
    return svg(540, 100,
               ec + f'<rect x="124" y="14" width="1.5" height="72" fill="{rule}"/>'
               + badge(142, 0, 100, ring=BLUE if dark else "") + wordmark(258, 8, ink))


def main() -> None:
    (ASSETS / "adrr-mark.svg").write_text(svg(100, 100, badge()))
    for dark in (False, True):
        name = "dark" if dark else "light"
        (ASSETS / f"adrr-logo-{name}.svg").write_text(logo(dark))
        (ASSETS / f"adrr-lockup-{name}.svg").write_text(lockup(dark))
    print("written:", ", ".join(sorted(p.name for p in ASSETS.glob("adrr-*.svg"))))


if __name__ == "__main__":
    main()
