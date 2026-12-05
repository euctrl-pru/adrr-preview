"""Step 4 -- the four crossing files: which airspaces a flight entered, and when."""

import streamlit as st

from adrr_explorer import charts, ui


def render() -> None:
    ui.header(
        "airspaces",
        "Each crossing file lists the airspaces a flight entered, in order, with "
        "entry and exit times. FIRs are the ICAO regions, usually one per country; "
        "AUAs are the airspaces of single ATC units. Both come filed and flown.")
    ui.term("fir_vs_aua", "FIR vs AUA")
    a, b = st.columns(2)
    with a:
        ui.dataset_intro("firs_actual")
    with b:
        ui.dataset_intro("auas_actual")
    st.caption("Flight FIRs Filed and Flight AUAs Filed have the same columns, from "
               "the last filed flight plan.")

    st.subheader("One flight across Europe")
    f = ui.example_flight_picker("airspaces")
    fid = int(f["ectrl_id"])
    t1, t2 = st.tabs(["FIRs", "AUAs"])
    with t1:
        firs = ui.ask(f"flight/{fid}/firs")
        note = ui.missing_half(firs.frame, "FIR crossings")
        if note:
            st.info(note)
        if not firs.frame.empty:
            st.plotly_chart(charts.crossing_timeline(firs.frame, "fir_id"), key="fir_timeline")
        st.caption("TAXI_OUT and TAXI_IN are not airspaces: they hold the time the "
                   "flight spent taxiing at each end.")
        ui.query(firs)
    with t2:
        auas = ui.ask(f"flight/{fid}/auas")
        note = ui.missing_half(auas.frame, "AUA crossings")
        if note:
            st.info(note)
        if not auas.frame.empty:
            st.plotly_chart(charts.crossing_timeline(auas.frame, "aua_id"), key="aua_timeline")
        st.caption("ATC_UNK marks a stretch where the controlling unit is not known.")
        ui.query(auas)

    st.subheader("Look at the tables")
    p1, p2 = st.tabs(["Flight FIRs Actual", "Flight AUAs Actual"])
    with p1:
        ui.preview("firs_actual", ui.ask("sample_firs_actual"))
    with p2:
        ui.preview("auas_actual", ui.ask("sample_auas_actual"))

    st.header("What crossings answer")

    ui.question("Which FIRs are busiest?")
    traffic = ui.ask("fir_traffic")
    top = traffic.frame.iloc[0]
    st.markdown(f"**{top['fir_id']}** was crossed by the most flights: "
                f"{ui.number(top['flights'])} in the month. A FIR and its UIR are "
                "counted separately, as the files list them.")
    level = st.segmented_control("Airspace", ["FIR (lower)", "UIR (upper)"],
                                 default="FIR (lower)", key="fir_level",
                                 help="FIRs and UIRs overlap on the map; show one layer at a time.")
    suffix = "UIR" if level == "UIR (upper)" else "FIR"
    ui.chart(charts.fir_choropleth(ui.ask_json("fir_geojson"), traffic.frame, suffix),
             traffic, "fir_map",
             "Boundaries from the FIR reference file of the month's AIRAC cycle.")
    st.plotly_chart(charts.ranked_bars(traffic.frame, "fir_id", "flights", "flights"),
                    key="fir_rank")

    ui.question("When are they busy?")
    hourly = ui.ask("fir_hourly")
    ui.chart(charts.heat(hourly.frame, "hour", "fir_id", "flights", "entries",
                         y_order=list(traffic.frame["fir_id"])),
             hourly, "fir_heat",
             "Entries per hour of the day (UTC), the 15 busiest airspaces, busiest on top, whole month.")

    ui.question("Do flights cross the FIRs they filed?")
    match = ui.ask("fir_sequence_match")
    m = match.frame.set_index("outcome")["flights"]
    same = m.get("same", 0) / m.sum()
    ui.numbers({"same FIRs, same order": f"{same:.0%}",
                "a different FIR sequence": f"{1 - same:.0%}"})
    st.markdown("A different sequence means a re-route, or a level change that put "
                "the flight in a UIR instead of a FIR.")
    ui.query(match)

    ui.question("How long is the taxi?")
    taxi = ui.ask("taxi_times")
    t = taxi.frame.set_index("kind")
    ui.numbers({"taxi-out, median": f"{t.loc['out', 'median_min']:.0f} min",
                "taxi-out, 90th percentile": f"{t.loc['out', 'p90_min']:.0f} min",
                "taxi-in, median": f"{t.loc['in', 'median_min']:.0f} min"})
    st.caption("From the TAXI_OUT and TAXI_IN rows. Taxi-in is mostly a standard "
               "value rather than a measured one.")
    ui.query(taxi)

    ui.question("Which ATC units handle the most flights?")
    aua = ui.ask("aua_traffic")
    unknown = ui.ask("aua_unknown_share").frame["share"].iloc[0]
    ui.chart(charts.ranked_bars(aua.frame, "aua_id", "flights", "flights", top=20),
             aua, "aua_rank",
             f"{unknown:.0%} of flights have at least one ATC_UNK stretch, left out here.")
    ui.back_next("airspaces")
