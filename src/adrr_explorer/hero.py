"""The opening animation: one day of flights over Europe, replayed in the browser.

A self-contained page, served from Streamlit's static folder: deck.gl's TripsLayer on a
dark MapLibre basemap, a UTC clock, and a running count of flights in the air.
Needs internet for the libraries and the basemap tiles.
"""

import datetime as dt
import hashlib
import json
from pathlib import Path

from adrr_explorer import config, style

_DECK = "https://unpkg.com/deck.gl@9.1.14/dist.min.js"
_MAPLIBRE = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl"
_BASEMAP = config.carto_style("dark-matter")


def _rgb(hex_colour: str):
    h = hex_colour.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


#: The EUROCONTROL | ADRR logo, on a white panel over the dark map: the woven
#: navy letters and EUROCONTROL's colours need a light ground to read.
LOGO = Path(__file__).resolve().parent / "assets" / "adrr-lockup-small-light.png"


def _logo_uri() -> str:
    import base64
    return "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode()


def html(trips: dict, start_hour: int = 4) -> str:
    """The replay page for *trips* (see `data.day_trips`)."""
    day = dt.date.fromisoformat(trips["day"])
    colours = [_rgb(style.SEGMENT_COLOUR.get(s, style.NEUTRAL)) for s in trips["segments"]]
    payload = json.dumps({"trips": trips["trips"], "colours": colours,
                          "segments": trips["segments"], "every": trips["every"]})
    payload = payload.replace("</", "<\\/")
    # With every flight drawn the count is exact; with a sample it is scaled up.
    every = int(trips["every"])
    drawn = "every flight drawn" if every == 1 else f"one in {every} drawn"
    air_label = "flights in the air" if every == 1 else "flights in the air (estimate)"
    legend = "".join(
        f"<button class='seg on' data-s='{i}'>"
        f"<i class='dot' style='background:rgb({r},{g},{b})'></i>{_esc(s)}</button>"
        for i, (s, (r, g, b)) in enumerate(zip(trips["segments"], colours)))
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="{_DECK}"></script>
<script src="{_MAPLIBRE}.js"></script>
<link href="{_MAPLIBRE}.css" rel="stylesheet">
<style>
  html, body {{ margin: 0; height: 100%; background: #0b0d1a; overflow: hidden;
               font-family: Inter, system-ui, sans-serif; }}
  #map {{ position: absolute; inset: 0; }}
  #logo {{ position: absolute; left: 20px; bottom: 42px; height: 40px; padding: 5px 10px;
           background: rgba(255,255,255,.94); border-radius: 10px; pointer-events: none;
           box-shadow: 0 2px 10px rgba(0,0,0,.45); }}
  .hud {{ position: absolute; left: 24px; top: 18px; color: #fff; pointer-events: none; }}
  .kicker {{ font-size: 12px; letter-spacing: .14em; text-transform: uppercase;
             color: #9cc9f5; font-weight: 700; }}
  .clock {{ font-size: 64px; font-weight: 700; line-height: 1.05;
            font-variant-numeric: tabular-nums; }}
  .clock small {{ font-size: 18px; font-weight: 600; opacity: .7; margin-left: 6px; }}
  .sub {{ opacity: .75; font-size: 14px; margin-top: 4px; }}
  .count {{ position: absolute; right: 24px; top: 18px; text-align: right; color: #fff;
            pointer-events: none; }}
  .count .n {{ font-size: 44px; font-weight: 700; font-variant-numeric: tabular-nums;
               line-height: 1.05; }}
  .count .l {{ font-size: 13px; opacity: .75; }}
  .legend {{ position: absolute; left: 24px; bottom: 16px; display: flex; flex-wrap: wrap;
             gap: 12px; color: #e5e7eb; font-size: 12px; }}
  /* Each segment is a switch: click to hide or show its flights. */
  .seg {{ background: none; border: 0; padding: 0; margin: 0; font: inherit; color: inherit;
          cursor: pointer; display: inline-flex; align-items: center; }}
  .seg:not(.on) {{ opacity: .4; text-decoration: line-through; }}
  .seg:hover {{ color: #fff; }}
  .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 50%;
          margin-right: 5px; }}
  .ctl {{ position: absolute; right: 24px; top: 96px; display: flex; gap: 6px; }}
  .ctl button {{ background: rgba(255,255,255,.12); color: #fff; font: inherit; font-size: 13px;
                 border: 1px solid rgba(255,255,255,.25); border-radius: 8px;
                 padding: 4px 10px; cursor: pointer; }}
  .ctl button.on {{ background: {style.ACCENT}; border-color: {style.ACCENT}; }}
  /* Phones: clock and counter side by side, buttons below them, a smaller legend. */
  @media (max-width: 640px) {{
    .hud {{ left: 12px; top: 10px; right: 12px; }}
    .kicker {{ font-size: 9px; letter-spacing: .1em; }}
    .clock {{ font-size: 34px; }}
    .clock small {{ font-size: 12px; }}
    .sub {{ font-size: 10.5px; max-width: 58%; }}
    .count {{ right: 12px; top: 26px; }}
    .count .n {{ font-size: 24px; }}
    .count .l {{ font-size: 10px; max-width: 120px; margin-left: auto; }}
    .ctl {{ left: 12px; right: 12px; top: 108px; }}
    .ctl button {{ font-size: 11px; padding: 4px 9px; }}
    .legend {{ left: 12px; right: 12px; bottom: 34px; gap: 4px 8px; font-size: 10px; }}
    #logo {{ left: 12px; bottom: 92px; height: 26px; padding: 3px 7px; }}
  }}
  /* Phones held sideways (also full screen): a compact layout. Never matches the
     desktop page, whose frame is 580 px tall. */
  @media (max-height: 480px) {{
    .hud {{ left: 14px; top: 8px; }}
    .kicker {{ font-size: 9px; letter-spacing: .1em; }}
    .clock {{ font-size: 30px; }}
    .clock small {{ font-size: 11px; }}
    .sub {{ font-size: 10.5px; max-width: 55%; }}
    .count {{ right: 14px; top: 8px; }}
    .count .n {{ font-size: 22px; }}
    .count .l {{ font-size: 10px; }}
    .ctl {{ right: 14px; top: 62px; }}
    .ctl button {{ font-size: 11px; padding: 3px 8px; }}
    .legend {{ left: 14px; right: 210px; bottom: 8px; gap: 3px 8px; font-size: 10px; }}
    #logo {{ left: 14px; bottom: 48px; height: 26px; padding: 3px 7px; }}
  }}
</style></head>
<body>
<div id="map"></div>
<img id="logo" src="{_logo_uri()}" alt="EUROCONTROL ADRR">
<div class="hud">
  <div class="kicker">A day over Europe · {day:%A} {day.day} {day:%B %Y}</div>
  <div class="clock"><span id="clock">04:00</span><small>UTC</small></div>
  <div class="sub">{trips['flights']:,} flights that day · {drawn}, from Flight Points Actual</div>
</div>
<div class="count"><div class="n" id="air">0</div><div class="l">{air_label}</div></div>
<div class="legend">{legend}</div>
<div class="ctl">
  <button id="play">Pause</button>
  <button data-speed="10" title="10 minutes of the day per second">10×</button>
  <button data-speed="20" class="on" title="20 minutes of the day per second">20×</button>
  <button data-speed="30" title="30 minutes of the day per second">30×</button>
  <button id="full" title="Full screen (Esc to leave)">⛶ Full screen</button>
</div>
<script>
const DATA = {payload};
// Speed N×: N minutes of the day per second (10×: the day in 2 min 24 s,
// 20×: 1 min 12 s, 30×: 48 s). A 25-minute tail.
const DAY = 86400, TRAIL = 1500, BASE = 60;
let time = {start_hour} * 3600, speed = 20, playing = true, last = performance.now();
// The market segments shown; the legend switches them on and off.
const shown = new Set(DATA.segments.map((_, i) => i));
let trips = DATA.trips, starts = [], ends = [];
function pick() {{
  trips = DATA.trips.filter(d => shown.has(d.s));
  starts = trips.map(d => d.t[0]); ends = trips.map(d => d.t[d.t.length - 1]);
}}
pick();

const map = new maplibregl.Map({{
  container: 'map', style: '{_BASEMAP}', center: [13, 47.5], zoom: innerWidth <= 640 ? 2.6 : 3.6,
  pitch: 30, bearing: 0, attributionControl: {{compact: true}}
}});
// The flights are drawn inside the map, under its place names: land, sea and
// borders below them, labels above; the logo and readouts sit over it all.
const deckgl = new deck.MapboxOverlay({{interleaved: true, layers: []}});
map.addControl(deckgl);
let labelsFrom;   // the first label layer of the basemap; the flights go just below it
map.on('load', () => {{
  const first = map.getStyle().layers.find(l => l.type === 'symbol');
  labelsFrom = first && first.id;
}});

function layer() {{
  return new deck.TripsLayer({{
    id: 'trips', beforeId: labelsFrom, data: trips, getPath: d => d.p, getTimestamps: d => d.t,
    // Thin, see-through comets: with every flight drawn, the busy corridors
    // build up their colour without turning into a solid tangle.
    getColor: d => DATA.colours[d.s], opacity: 0.6, widthMinPixels: 1.2,
    capRounded: true, jointRounded: true, fadeTrail: true,
    trailLength: TRAIL, currentTime: time
  }});
}}

function frame(now) {{
  const dt = (now - last) / 1000; last = now;
  if (playing) time = (time + dt * BASE * speed) % DAY;
  deckgl.setProps({{layers: [layer()]}});
  const h = Math.floor(time / 3600), m = Math.floor(time % 3600 / 60);
  document.getElementById('clock').textContent =
    String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0');
  let n = 0;
  for (let i = 0; i < starts.length; i++) if (starts[i] <= time && time <= ends[i]) n++;
  document.getElementById('air').textContent = (n * DATA.every).toLocaleString('en');
  requestAnimationFrame(frame);
}}
requestAnimationFrame(frame);

document.getElementById('play').onclick = e => {{
  playing = !playing; e.target.textContent = playing ? 'Pause' : 'Play';
}};
// Full screen: the frame allows it. Should a browser refuse, open the page in
// its own tab instead.
const fullBtn = document.getElementById('full');
// iPhones have no full screen for pages: there the button opens the replay in a
// tab of its own, and in that tab, where it can do nothing more, it is hidden.
const root = document.documentElement;
const goFull = root.requestFullscreen || root.webkitRequestFullscreen;
const framed = window.self !== window.top;
if (!goFull && !framed) fullBtn.style.display = 'none';
fullBtn.onclick = () => {{
  const fullEl = document.fullscreenElement || document.webkitFullscreenElement;
  if (fullEl) {{ (document.exitFullscreen || document.webkitExitFullscreen).call(document); return; }}
  if (!goFull) {{ window.open(location.href, '_blank'); return; }}
  const asked = goFull.call(root);
  if (asked && asked.catch) asked.catch(() => window.open(location.href, '_blank'));
}};
document.addEventListener('webkitfullscreenchange', () => {{ fullBtn.textContent = fullLabel(); }});
const narrow = () => innerWidth <= 640;
const fullLabel = () => (document.fullscreenElement || document.webkitFullscreenElement) ? (narrow() ? 'Exit' : 'Exit full screen')
                                                    : (narrow() ? '⛶' : '⛶ Full screen');
fullBtn.textContent = fullLabel();
document.addEventListener('fullscreenchange', () => {{ fullBtn.textContent = fullLabel(); }});
window.addEventListener('resize', () => {{ fullBtn.textContent = fullLabel(); }});
function showSegments() {{
  document.querySelectorAll('.seg').forEach(x => x.classList.toggle('on', shown.has(+x.dataset.s)));
  pick();
}}
// Double click: only that segment; double click it again to show them all.
// (A double click also fires two clicks, which cancel each other out.)
function solo(s) {{
  const alone = shown.size === 1 && shown.has(s);
  shown.clear();
  if (alone) DATA.segments.forEach((_, i) => shown.add(i)); else shown.add(s);
  showSegments();
}}
document.querySelectorAll('.seg').forEach(b => {{
  b.onclick = () => {{ const s = +b.dataset.s; shown.has(s) ? shown.delete(s) : shown.add(s); showSegments(); }};
  b.ondblclick = () => solo(+b.dataset.s);
  b.title = 'Click to show or hide; double-click to show only this one';
}});
document.querySelectorAll('[data-speed]').forEach(b => b.onclick = () => {{
  speed = +b.dataset.speed;
  document.querySelectorAll('[data-speed]').forEach(x => x.classList.toggle('on', x === b));
}});
</script>
</body></html>"""


def _esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def publish(trips: dict, static_dir: Path) -> str:
    """Write the replay page into Streamlit's static folder; return its URL.

    Served as a real page, not inline: inside Streamlit's inline component frame
    the basemap does not draw. The name carries a hash of the page, so a new
    cache or a code change gives a new URL and the browser never shows a stale one.
    """
    page = html(trips)
    name = f"hero-{hashlib.sha1(page.encode()).hexdigest()[:12]}.html"
    static_dir.mkdir(parents=True, exist_ok=True)
    target = static_dir / name
    if not target.exists():
        for old in static_dir.glob("hero-*.html"):
            old.unlink()
        tmp = target.with_suffix(".part")
        tmp.write_text(page)
        tmp.replace(target)
    return f"app/static/{name}"
