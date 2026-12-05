"""The tour's figures. Each takes a saved answer's frame and returns a Plotly figure."""

import plotly.express as px

from adrr_explorer import style


def daily_flights(frame):
    fig = px.bar(frame, x="day", y="flights", color="market_segment",
                 color_discrete_map=style.SEGMENT_COLOUR,
                 category_orders={"market_segment": style.SEGMENTS},
                 labels={"day": "", "flights": "flights", "market_segment": "segment"})
    fig.update_traces(marker_line_width=0)
    return style.apply(fig, height=360)
