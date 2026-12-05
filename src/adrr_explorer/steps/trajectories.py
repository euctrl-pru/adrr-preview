"""Step 3 -- the two Flight Points files: each flight's path, planned and flown."""

import streamlit as st

from adrr_explorer import charts, deck, ui


def render() -> None:
    ui.header(
        "trajectories",
        "A trajectory is a sequence of 4D points: time, flight level, latitude, "
        "longitude. Every flight has two: the profile of its last filed flight "
        "plan, and the profile it actually flew, rebuilt from radar data.")
    ui.term("filed_vs_actual", "Filed vs Actual")
    a, b = st.columns(2)
    with a:
        ui.dataset_intro("points_filed")
    with b:
        ui.dataset_intro("points_actual")

    st.subheader("One flight, planned and flown")
    f = ui.example_flight_picker("trajectories")
    fid = int(f["ectrl_id"])
    pts = ui.ask(f"flight/{fid}/points")
    points = pts.frame
    flat, tall = st.tabs(["Map", "In 3D"])
    with flat:
        st.plotly_chart(charts.flight_map(points), key="flight_map")
    with tall:
        st.pydeck_chart(deck.flight_3d(points), height=520, key="flight_3d")
        st.caption(f"Altitude drawn {deck.ALTITUDE_EXAGGERATION}× higher than it is. "
                   "Drag to pan, right-drag (or Ctrl-drag) to tilt and rotate.")
    st.plotly_chart(charts.vertical_profile(points), key="vertical_profile")
    filed, actual = points[points.kind == "filed"], points[points.kind == "actual"]
    note = ui.missing_half(points, "profile")
    if note:
        st.caption(note)
    else:
        shift = (actual.time_over.max() - filed.time_over.max()).total_seconds() / 60
        st.caption(f"{len(filed)} filed and {len(actual)} flown points. The flight "
                   f"reached its last point {abs(shift):.0f} minutes "
                   f"{'later' if shift >= 0 else 'earlier'} than planned. "
                   "Grey: filed. Indigo: flown.")
    ui.query(pts, "Show the query for this flight")

    st.subheader("Look at the tables")
    t1, t2 = st.tabs(["Flight Points Actual", "Flight Points Filed"])
    with t1:
        ui.preview("points_actual", ui.ask("sample_points_actual"))
    with t2:
        ui.preview("points_filed", ui.ask("sample_points_filed"))
    st.caption("Whole flights are sampled, so you can follow one from sequence 0.")

    st.header("What trajectories answer")

    ui.question("Where is the traffic?")
    dens = ui.ask("traffic_h3")
    st.markdown(f"Every flown point above FL100 in the month: "
                f"**{ui.number(dens.frame['points'].sum())} points**, counted in "
                f"**{ui.number(len(dens.frame))} H3 hexagons** of about 250 km² each.")
    st.pydeck_chart(deck.traffic_3d(dens.frame), height=620, key="density")
    st.caption("Each column is an H3 hexagon (Uber's hexagonal grid: same shape, nearly "
               "the same area everywhere), raised and lit by the number of points in it. "
               "The tallest run from the UK across central Europe to Turkey; the closed "
               "airspace over Ukraine and Belarus is empty. Right-drag to tilt and rotate.")
    ui.query(dens)

    ui.question("Do flights fly the path they filed?")
    diff = ui.ask("path_length_diff")
    d = diff.frame
    shares = ui.ask("path_length_shares")
    r = shares.frame.iloc[0]
    st.markdown(f"The flown path against the filed one, as a length: "
                f"**{r['within_1pct']:.0%}** of flights are within 1%, and "
                f"**{r['shorter']:.0%}** fly a shorter path than planned (directs "
                "given by ATC, for one).")
    ui.chart(charts.histogram(d, "pct", "flights", "flights",
                              "flown path length vs filed, % (clamped at -10 and 20)"),
             diff, "path_diff",
             "Each path's length is the sum of the great-circle legs between its points.")
    ui.query(shares, "Show the query for the shares")
    ui.back_next("trajectories")
