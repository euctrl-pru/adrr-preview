"""Explorer's look: palette, Plotly template, page styling.

EUROCONTROL's own colours, those of the logo: navy for text, headers and
banners, blue for marks and highlights. Headings in Inter, the logo's typeface.
Each step opens with a navy banner textured with real flight paths.

The six market-segment hues were validated with the dataviz skill's checker::

    node scripts/validate_palette.js "#3d6fd9,#d1495b,#00a3a3,#c77d00,#7a4fd0,#3d9a3d" --mode light
    -> ALL CHECKS PASS (worst adjacent CVD pair ΔE 10.4, normal-vision floor ΔE 22.6)

"Other Types" wears the neutral, so it never borrows a real segment's identity.
Filed vs actual is always grey (dashed where a line) vs the accent.
"""

from typing import Dict

from adrr_explorer import config

NAVY = "#003366"    # EUROCONTROL navy
BLUE = "#2990ea"    # EUROCONTROL blue
TINT = "#eef5fd"    # a wash of the blue, for boxes
ACCENT = BLUE       # single-series charts, the flown path, highlights
HEADING = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
#: The banner's texture: real flown paths, drawn by scripts/make_logo.py.
#: Relative to the app: on Streamlit Cloud the app runs under /~/+/.
BANNER_TEXTURE = "app/static/banner-flights.svg"
FILED = "#9ca3af"
ACTUAL = ACCENT
NEUTRAL = "#7a7f87"

#: Market segment -> hue, in fixed order. Colour follows the segment, never rank.
SEGMENT_COLOUR: Dict[str, str] = {
    "Mainline": "#3d6fd9",
    "Lowcost": "#d1495b",
    "Regional Aircraft": "#00a3a3",
    "Business Aviation": "#c77d00",
    "Charter": "#7a4fd0",
    "All-Cargo": "#3d9a3d",
    "Other Types": NEUTRAL,
}
SEGMENTS = list(SEGMENT_COLOUR)

#: Sequential ramp for magnitude (one hue, light to dark).
SEQUENTIAL = [[0.0, "#e8f2fd"], [0.5, "#5aa8ef"], [1.0, "#003366"]]

#: The light basemap of every Plotly map, loaded with the CARTO key.
MAP_STYLE = config.carto_style("positron")


def apply(fig, height: int = 380, legend: bool = True):
    """The explorer template: quiet axes, no chart-junk, room for labels."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=28, b=8),
        font=dict(family="Inter, system-ui, sans-serif", size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        hoverlabel=dict(font_size=13),
        bargap=0.25,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, ticks="outside",
                     ticklen=3, tickcolor="rgba(128,128,128,0.4)")
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)", zeroline=False)
    return fig


def page_css() -> str:
    """Styling that makes explorer read as a guide, not a dashboard."""
    return f"""
<style>
  .block-container {{ max-width: 1180px; padding-top: 5.2rem; padding-bottom: 4rem; }}

  /* The step banner: navy, textured with real flight paths, with the tour's
     progress line, the step's title and its lead. */
  .ex-banner {{ border-radius: 18px; padding: 1.3rem 1.8rem 1.6rem 1.8rem;
                margin: 0 0 0.6rem 0; color: #fff; overflow: hidden;
                background: linear-gradient(90deg, {NAVY} 35%, rgba(0,51,102,0.55) 80%,
                                            rgba(0,51,102,0.35)),
                            url('{BANNER_TEXTURE}') right center / cover no-repeat, {NAVY}; }}
  .ex-progress {{ display: flex; align-items: center; margin-bottom: 1.3rem; }}
  .ex-banner a.ex-dot {{ display: flex; align-items: center; gap: 0.45rem; white-space: nowrap;
                         color: rgba(255,255,255,0.7); text-decoration: none;
                         font-size: 0.82rem; font-weight: 600; }}
  .ex-banner a.ex-dot:hover {{ color: #fff; }}
  .ex-dot i {{ width: 0.75rem; height: 0.75rem; border-radius: 50%; display: inline-block;
               border: 2px solid rgba(255,255,255,0.6); }}
  .ex-dot.done i {{ background: {BLUE}; border-color: {BLUE}; }}
  .ex-banner a.ex-dot.on {{ color: #fff; }}
  .ex-dot.on i {{ background: #fff; border-color: #fff;
                  box-shadow: 0 0 0 4px rgba(41,144,234,0.6); }}
  .ex-line {{ flex: 1; min-width: 1rem; height: 2px; margin: 0 0.6rem;
              background: rgba(255,255,255,0.25); }}
  .ex-line.done {{ background: {BLUE}; }}
  .ex-kicker {{ font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase;
                color: #9cc9f5; font-weight: 700; }}
  .ex-banner h1 {{ color: #fff; font-family: {HEADING}; font-weight: 900;
                   font-size: 2.6rem; line-height: 1.1; margin: 0.15rem 0 0.4rem 0; padding: 0; }}
  .ex-banner p {{ color: rgba(255,255,255,0.88); font-size: 1.08rem; line-height: 1.55;
                  max-width: 52rem; margin: 0; }}

  /* Cards: a navy header strip, not a coloured top border. */
  .ex-card {{ border: 1px solid rgba(0,51,102,0.18); border-radius: 14px; overflow: hidden;
              margin-bottom: 0.9rem; background: #fff;
              box-shadow: 0 1px 3px rgba(0,51,102,0.08); }}
  .ex-card.tall {{ min-height: 13.8rem; }}  /* a row of cards, equal heights */
  .ex-card h4 {{ background: {NAVY}; color: #fff; margin: 0; padding: 0.6rem 1.1rem;
                 font-family: {HEADING}; font-weight: 800; font-size: 1.05rem; }}
  .ex-card p {{ margin: 0.8rem 1.1rem 0 1.1rem; line-height: 1.55; }}
  .ex-card .file {{ font-family: ui-monospace, monospace; font-size: 0.8rem; opacity: 0.7;
                    margin: 0.5rem 1.1rem 0.9rem 1.1rem; }}

  .ex-nums {{ display: flex; flex-wrap: wrap; gap: 0.8rem; margin: 0.4rem 0 1.1rem 0; }}
  .ex-numbox {{ flex: 1 1 9rem; border-radius: 10px; padding: 0.75rem 1rem;
                background: {TINT}; border-left: 4px solid {BLUE}; }}
  .ex-num {{ font-family: {HEADING}; font-size: 1.85rem; font-weight: 800; line-height: 1.15;
             color: {NAVY}; }}
  .ex-numlabel {{ font-size: 0.85rem; opacity: 0.75; }}

  /* Questions: a blue bar at the left. */
  .ex-q {{ font-family: {HEADING}; font-size: 1.35rem; font-weight: 800; color: {NAVY};
           margin: 2.8rem 0 0.4rem 0; padding: 0.15rem 0 0.15rem 0.9rem;
           border-left: 5px solid {BLUE}; }}

  .ex-tag {{ display: inline-block; padding: 0.08rem 0.6rem; border-radius: 999px;
             font-size: 0.8rem; color: white; margin-right: 0.45rem; }}
  .ex-flight {{ border-radius: 14px; padding: 1.1rem 1.4rem; margin: 1.2rem 0 0.6rem 0;
                background: {TINT}; border-left: 5px solid {NAVY}; }}
  .ex-flight .route {{ font-family: {HEADING}; font-size: 1.9rem; font-weight: 800;
                       line-height: 1.2; color: {NAVY}; }}
  .ex-flight .sub {{ opacity: 0.8; margin-top: 0.25rem; }}
  .ex-table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem;
               margin: 0.3rem 0 0.8rem 0; }}
  .ex-table th {{ text-align: left; font-weight: 600; opacity: 0.7; padding: 0.45rem 0.7rem;
                  white-space: nowrap; border-bottom: 1px solid rgba(128,128,128,0.35); }}
  .ex-table td {{ padding: 0.45rem 0.7rem; vertical-align: top;
                  border-bottom: 1px solid rgba(128,128,128,0.16); line-height: 1.45; }}
  .ex-table td.k {{ white-space: nowrap; font-family: ui-monospace, monospace; font-size: 0.86rem; }}
  .ex-table td.n {{ white-space: nowrap; text-align: right; font-variant-numeric: tabular-nums; }}
  .st-key-tip {{ background: {TINT}; color: {NAVY}; border-radius: 0.6rem;
                 border-left: 4px solid {BLUE}; padding: 1rem; gap: 0.5rem; }}
  .st-key-tip p {{ margin-bottom: 0; }}
  .st-key-tip a {{ padding-left: 0; }}
  .st-key-tip a p {{ font-weight: 600; }}
  /* The EUROCONTROL | ADRR lockup is wide and carries small lettering: at
     Streamlit's largest logo size it cannot be read, so it gets more height. */
  [data-testid="stHeaderLogo"], [data-testid="stLogo"] {{ height: 2.9rem; max-width: 15rem; }}
  h2 {{ margin-top: 1.6rem; color: {NAVY}; }}
  h3 {{ margin-top: 1.2rem; color: {NAVY}; }}
  /* Phones: the banner's timeline keeps its dots, only the current step named. */
  @media (max-width: 640px) {{
    .ex-banner {{ padding: 0.9rem 1rem 1.1rem 1rem; border-radius: 14px; }}
    .ex-progress {{ margin-bottom: 0.8rem; }}
    .ex-banner a.ex-dot {{ font-size: 0.75rem; }}
    .ex-banner a.ex-dot:not(.on) {{ font-size: 0; gap: 0; }}
    .ex-line {{ margin: 0 0.35rem; }}
    .ex-banner h1 {{ font-size: 1.8rem; }}
    .ex-banner p {{ font-size: 0.95rem; line-height: 1.45; }}
  }}
</style>
"""
