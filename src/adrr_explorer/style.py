"""Explorer's look: palette, Plotly template, page styling.

The layout and CSS follow opdi-explorer; the accent is indigo instead of teal.

The six market-segment hues were validated with the dataviz skill's checker::

    node scripts/validate_palette.js "#3d6fd9,#d1495b,#00a3a3,#c77d00,#7a4fd0,#3d9a3d" --mode light
    -> ALL CHECKS PASS (worst adjacent CVD pair ΔE 10.4, normal-vision floor ΔE 22.6)

"Other Types" wears the neutral, so it never borrows a real segment's identity.
Filed vs actual is always grey (dashed where a line) vs the accent.
"""

from typing import Dict

ACCENT = "#4f46e5"
_RGB = "79,70,229"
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
SEQUENTIAL = [[0.0, "#eef0fd"], [0.5, "#8b86ef"], [1.0, "#312e81"]]

MAP_STYLE = "carto-positron"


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
  .ex-step {{ font-size: 0.8rem; letter-spacing: 0.12em; text-transform: uppercase;
              color: {ACCENT}; font-weight: 700; margin-bottom: 0.1rem; }}
  .ex-lead {{ font-size: 1.12rem; line-height: 1.6; max-width: 60rem;
              margin: 0.2rem 0 1.4rem 0; }}
  .ex-card {{ border: 1px solid rgba(128,128,128,0.25); border-radius: 12px;
              padding: 1.1rem 1.3rem; min-height: 9.2rem; margin-bottom: 0.9rem;
              border-top: 4px solid {ACCENT}; }}
  .ex-card h4 {{ margin: 0 0 0.35rem 0; padding: 0; }}
  .ex-card p {{ margin: 0; line-height: 1.55; }}
  .ex-card .file {{ font-family: ui-monospace, monospace; font-size: 0.8rem;
                    opacity: 0.7; margin-top: 0.5rem; }}
  .ex-nums {{ display: flex; flex-wrap: wrap; gap: 0.8rem; margin: 0.4rem 0 1.1rem 0; }}
  .ex-numbox {{ flex: 1 1 9rem; border-radius: 12px; padding: 0.8rem 1rem;
                background: rgba({_RGB},0.08); }}
  .ex-num {{ font-size: 1.9rem; font-weight: 700; line-height: 1.15; }}
  .ex-numlabel {{ font-size: 0.85rem; opacity: 0.75; }}
  .ex-q {{ font-size: 1.3rem; font-weight: 650; margin: 2.6rem 0 0.3rem 0;
           padding-top: 1.4rem; border-top: 1px solid rgba(128,128,128,0.22); }}
  .ex-tag {{ display: inline-block; padding: 0.08rem 0.6rem; border-radius: 999px;
             font-size: 0.8rem; color: white; margin-right: 0.45rem; }}
  .ex-flight {{ border-radius: 14px; padding: 1.1rem 1.4rem; margin: 1.2rem 0 0.6rem 0;
                background: rgba({_RGB},0.08); border-left: 5px solid {ACCENT}; }}
  .ex-flight .route {{ font-size: 1.9rem; font-weight: 700; line-height: 1.2; }}
  .ex-flight .sub {{ opacity: 0.8; margin-top: 0.25rem; }}
  .ex-table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem;
               margin: 0.3rem 0 0.8rem 0; }}
  .ex-table th {{ text-align: left; font-weight: 600; opacity: 0.7; padding: 0.45rem 0.7rem;
                  white-space: nowrap; border-bottom: 1px solid rgba(128,128,128,0.35); }}
  .ex-table td {{ padding: 0.45rem 0.7rem; vertical-align: top;
                  border-bottom: 1px solid rgba(128,128,128,0.16); line-height: 1.45; }}
  .ex-table td.k {{ white-space: nowrap; font-family: ui-monospace, monospace; font-size: 0.86rem; }}
  .ex-table td.n {{ white-space: nowrap; text-align: right; font-variant-numeric: tabular-nums; }}
  .st-key-tip {{ background: rgba({_RGB},0.08); color: #312e81; border-radius: 0.5rem;
                 padding: 1rem; gap: 0.5rem; }}
  .st-key-tip p {{ margin-bottom: 0; }}
  .st-key-tip a {{ padding-left: 0; }}
  .st-key-tip a p {{ font-weight: 600; }}
  /* The EUROCONTROL | ADRR lockup is wide and carries small lettering: at
     Streamlit's largest logo size it cannot be read, so it gets more height. */
  [data-testid="stHeaderLogo"], [data-testid="stLogo"] {{ height: 2.9rem; max-width: 15rem; }}
  h2 {{ margin-top: 1.6rem; }}
  h3 {{ margin-top: 1.2rem; }}
</style>
"""
