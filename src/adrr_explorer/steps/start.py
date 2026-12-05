"""Step 1 -- the ten files, one flight in all of them, and the month in numbers."""

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from adrr_explorer import charts, columns, config, hero, ui

_FAMILIES = [
    ("Flights", "flights",
     "<b>One row is one flight.</b> From where to where, which aircraft and "
     "operator, and its filed and actual times."),
    ("Trajectories", "points_filed · points_actual",
     "<b>One row is one point</b> of a flight's 4D path: time, flight level, "
     "position. Filed and flown, about 40 points per flight."),
    ("Airspace crossings", "firs_&#42; · auas_&#42;",
     "<b>One row is one airspace entered</b>: a FIR or an ATC unit's airspace, "
     "with entry and exit time. Filed and flown."),
    ("Reference data", "fir · route · airac",
     "<b>The map behind the flights</b>: FIR boundaries and the route network "
     "for the AIRAC cycle, and the cycle dates."),
]


def render() -> None:
    ui.header(
        "start",
        "The Aviation Data Repository for Research (ADRR) is EUROCONTROL's monthly "
        "archive of the IFR "
        "flights in the European network: what was planned and what was flown. "
        "Each month is ten files, joined by one key. This tour shows what is in "
        "each and what you can do with it.")

    components.iframe(hero.publish(ui.ask_json("day_trips"), config.STATIC_DIR), height=580)

    st.subheader("Four families of files")
    for col, (title, keys, text) in zip(st.columns(4), _FAMILIES):
        col.markdown(f"<div class='ex-card tall'><h4>{title}</h4><p>{text}</p>"
                     f"<div class='file'>{keys}</div></div>", unsafe_allow_html=True)
    a, b, _ = st.columns([1, 1, 4])
    with a:
        ui.term("filed_vs_actual", "Filed vs Actual")
    with b:
        ui.term("ectrl_id", "ECTRL ID")

    st.subheader("The files of one month")
    sizes = ui.ask("dataset_sizes")
    rows = []
    for r in sizes.frame.itertuples():
        d = columns.DATASETS[r.dataset]
        per = "–" if pd.isna(r.flights) or not r.flights else f"{r.rows / r.flights:.1f}"
        rows.append((d.title, d.grain, ui.number(r.rows), per, f"{r.file_mb:,.1f}"))
    ui.table(rows, ["file", "one row is", "rows", "per flight", "MB (gzip)"],
             ["k", "", "n", "n", "n"])
    ui.query(sizes)

    st.subheader("One flight in every file")
    example = ui.ask("example_flights").frame
    if example.empty:
        st.info("No example flight was saved.")
    else:
        fid = int(example.iloc[0]["ectrl_id"])
        flight = ui.ask(f"flight/{fid}/flight").frame
        st.markdown("**In Flights** it is one row:")
        ui.flight_card(flight.iloc[0])
        counts = []
        for key, title in (("points", "Flight Points"), ("firs", "Flight FIRs"),
                           ("auas", "Flight AUAs")):
            frame = ui.ask(f"flight/{fid}/{key}").frame
            for kind in ("filed", "actual"):
                counts.append((f"{title} {kind.title()}",
                               ui.number((frame["kind"] == kind).sum())))
        st.markdown(f"**In the six other flight files** the same `ECTRL ID` {fid} has:")
        ui.table(counts, ["file", "rows"], ["k", "n"])
        with st.container(key="tip"):
            st.markdown("💡 **Tip:** the Trajectories and Airspace crossings steps "
                        "draw this flight's rows, planned against flown.")
            if "trajectories" in ui.PAGES:
                st.page_link(ui.PAGES["trajectories"], label="Go to Trajectories →")

    st.subheader(f"{ui.month_label()} in numbers")
    n = ui.ask("month_numbers")
    row = n.frame.iloc[0]
    ui.numbers({
        "flights": ui.number(row["flights"]),
        "airports": ui.number(row["airports"]),
        "operators": ui.number(row["operators"]),
        "aircraft types": ui.number(row["aircraft_types"]),
        "aircraft (registrations)": ui.number(row["registrations"]),
        "FIRs and UIRs crossed": ui.number(row["airspaces_crossed"]),
    })
    ui.query(n)
    daily = ui.ask("daily_flights")
    ui.chart(charts.daily_flights(daily.frame), daily, "daily_flights",
             "Flights per day by filed off-block date, coloured by STATFOR market "
             "segment. The weekly rhythm shows: fewer flights on Saturdays.")

    nulls = ui.ask("null_counts").frame.set_index("column")["nulls"]
    zzz = ui.ask("zzz_segments").frame
    zzz_top = (f" This month most of them are {zzz.iloc[0]['market_segment']} flights."
               if not zzz.empty else "")
    with st.expander("Good to know before you use the files"):
        st.markdown(
            f"- **{ui.number(nulls['zzz_operator'])} flights** have operator `ZZZ`: "
            f"the operator is not identified in the archive.{zzz_top}\n"
            f"- **{ui.number(nulls['zzzz_aerodrome'])} flights** have `ZZZZ` as an "
            "aerodrome (no ICAO code). Their position is written as 0,0; treat it as unknown.\n"
            f"- **{ui.number(nulls['ac_registration'])}** flights have no registration and "
            f"**{ui.number(nulls['requested_fl'])}** no requested flight level.\n"
            "- The points and crossing files hold a few hundred IDs that are not in "
            "Flights: start joins from Flights.\n"
            "- A month folder can hold two AIRAC cycles of reference files (e.g. "
            "FIR_2508 and FIR_2509): the cycles in force that month.\n"
            "- All times are UTC.")
    with st.expander("How the files are read: the views behind every query"):
        st.markdown("Each query on these pages runs on a view that renames the "
                    "columns to snake_case and parses the times. In DuckDB:")
        st.code("\n\n".join(f"{sql};" for sql in ui.manifest()["views"].values()),
                language="sql")

    st.subheader("The tour")
    for col, (key, title, what) in zip(st.columns(len(ui.STEPS) - 1), ui.STEPS[1:]):
        with col.container(border=True):
            number = [k for k, _, _ in ui.STEPS].index(key) + 1
            st.markdown(f"**{number}. {title}**")
            st.caption(what)
            if key in ui.PAGES:
                st.page_link(ui.PAGES[key], label="Open →")
    ui.back_next("start")
