"""Step 3 -- the two Flight Points files: each flight's path, planned and flown."""

import streamlit as st

from adrr_explorer import charts, ui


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
    kinds = set(points["kind"])
    st.plotly_chart(charts.flight_map(points), key="flight_map")
    st.plotly_chart(charts.vertical_profile(points), key="vertical_profile")
    filed, actual = points[points.kind == "filed"], points[points.kind == "actual"]
    if kinds == {"filed", "actual"}:
        shift = (actual.time_over.max() - filed.time_over.max()).total_seconds() / 60
        st.caption(f"{len(filed)} filed and {len(actual)} flown points. The flight "
                   f"reached its last point {abs(shift):.0f} minutes "
                   f"{'later' if shift >= 0 else 'earlier'} than planned. "
                   "Grey: filed. Indigo: flown.")
    else:
        missing = "filed" if "filed" not in kinds else "flown"
        st.caption(f"No {missing} profile for this flight.")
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
                f"**{ui.number(len(dens.frame))} H3 hexagons** of about 1,770 km² each.")
    ui.chart(charts.h3_map(dens.frame), dens, "density",
             "H3 is Uber's hexagonal grid: every cell has the same shape and nearly "
             "the same area, so counts compare fairly across the map. Shaded on a log "
             "scale; the darkest band runs from the UK across central Europe to Turkey, "
             "and the closed airspace over Ukraine and Belarus stands out empty.")

    ui.question("Do flights fly the path they filed?")
    diff = ui.ask("path_length_diff")
    d = diff.frame
    total = d["flights"].sum()
    shorter = d.loc[d["pct"] < 0, "flights"].sum() / total
    within = d.loc[d["pct"].between(-1, 1), "flights"].sum() / total
    st.markdown(f"The flown path against the filed one, as a length: "
                f"**{within:.0%}** of flights are within 1%, and **{shorter:.0%}** fly "
                "a shorter path than planned (directs given by ATC).")
    ui.chart(charts.histogram(d, "pct", "flights", "flights",
                              "flown path length vs filed, % (clamped at -10 and 20)"),
             diff, "path_diff",
             "Each path's length is the sum of the great-circle legs between its points.")
    ui.back_next("trajectories")
