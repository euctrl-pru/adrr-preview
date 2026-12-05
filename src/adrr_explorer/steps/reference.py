"""Step 5 -- the reference files: FIR boundaries, routes and AIRAC cycles."""

import datetime as dt

import pandas as pd
import streamlit as st

from adrr_explorer import charts, ui


def render() -> None:
    ui.header(
        "reference",
        "Three small files describe the airspace for the AIRAC cycles of the "
        "month. They let you draw what the flight files refer to: the FIRs a "
        "flight crossed, and the airways it could fly.")
    ui.term("airac", "AIRAC cycle")
    m = ui.manifest()

    st.header("FIR boundaries")
    ui.dataset_intro("fir")
    upper = st.segmented_control("Layer", ["FIR (lower)", "UIR (upper)"],
                                 default="FIR (lower)", key="outline_layer",
                                 help="Lower and upper airspace have separate boundaries.") \
        == "UIR (upper)"
    st.plotly_chart(charts.fir_outlines(ui.ask_json("fir_geojson"), upper), key="fir_outlines")
    firs = ui.ask("fir_list").frame
    st.caption(f"Cycle {m['fir_cycle']}: {len(firs)} airspaces, "
               f"{(firs.kind == 'FIR').sum()} FIRs and {(firs.kind == 'UIR').sum()} UIRs. "
               "Drawn: those over Europe. Hover one for its vertical limits.")
    ui.preview("fir", ui.ask("sample_fir"), height=260)
    with st.container(key="tip"):
        st.markdown("💡 **Tip:** `FIR ID` in the crossing files is `Airspace ID` here. "
                    "Join them to put each crossing on the map:")
        st.code("SELECT c.ectrl_id, c.fir_id, f.min_fl, f.max_fl\n"
                "FROM firs_actual c\n"
                "JOIN (SELECT DISTINCT airspace_id, min_fl, max_fl FROM fir) f\n"
                "  ON f.airspace_id = c.fir_id", language="sql")

    st.header("Route network")
    ui.dataset_intro("route")
    counts = ui.ask("route_counts").frame.iloc[0]
    ui.numbers({"routes": ui.number(counts["routes"]),
                "route points": ui.number(counts["points"]),
                "AIRAC cycle": m["route_cycle"]})
    lines = ui.ask("route_lines")
    ui.chart(charts.route_network(lines.frame), lines, "routes",
             "Every ATS route lying wholly over Europe, as published for the cycle.")
    ui.preview("route", ui.ask("sample_route"), height=260)

    st.header("AIRAC cycles")
    ui.dataset_intro("airac")
    airac = ui.ask("airac")
    ui.table([(r.cycle, f"{r.date_from:%d %b %Y}", f"{r.date_to:%d %b %Y}")
              for r in airac.frame.itertuples()],
             ["cycle", "from", "to"], ["k", "", ""])
    start = dt.datetime.strptime(m["month"], "%Y%m").date()
    end = (start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    f = airac.frame
    covers = (pd.to_datetime(f["date_from"]).dt.date <= end) & \
             (pd.to_datetime(f["date_to"]).dt.date >= start)
    if not covers.any():
        st.warning(f"This month's AIRAC file lists cycles {', '.join(map(str, f['cycle']))}, "
                   f"none of which is in force in {ui.month_label()}. The FIR and Route "
                   f"files are named for cycle {m['fir_cycle']}: trust the file names.")
    ui.back_next("reference")
