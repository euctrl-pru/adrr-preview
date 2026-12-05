"""Step 2 -- the Flights file: what a row holds, and what it answers alone."""

import streamlit as st

from adrr_explorer import charts, ui

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def quietest_day(heat) -> str:
    """The weekday with the fewest departures (0 = Monday)."""
    return _DAYS[int(heat.groupby("weekday")["flights"].sum().idxmin())]


def busy_hours(heat) -> tuple:
    """First and last UTC hour with at least a quarter of the peak hour's departures."""
    by_hour = heat.groupby("hour")["flights"].sum()
    busy = by_hour[by_hour >= by_hour.max() / 4].index
    return int(busy.min()), int(busy.max())


def render() -> None:
    ui.header(
        "flights",
        "One row of Flights is one IFR flight in the European network. Its 18 "
        "columns put the planned (filed) and actual times side by side, with the "
        "aircraft, operator and market segment.")
    ui.dataset_intro("flights")

    st.subheader("Look at the table")
    sample = ui.ask("sample_flights")
    st.markdown(f"A sample of **{len(sample.frame)} flights**, every column.")
    ui.preview("flights", sample)

    st.header("What Flights answers by itself")

    ui.question("Where do flights depart and arrive?")
    airports = ui.ask("airports")
    top = airports.frame.iloc[0]
    st.markdown(f"**{ui.number(len(airports.frame))} aerodromes** had a departure or "
                f"arrival. The busiest was **{top['icao']}**, with "
                f"{ui.number(top['departures'])} departures and "
                f"{ui.number(top['arrivals'])} arrivals.")
    ui.chart(charts.airport_map(airports.frame), airports, "airports_map",
             "Each circle is an aerodrome, sized by departures plus arrivals. "
             "Positions are in the file: ADEP/ADES Latitude and Longitude.")

    ui.question("Who flies?")
    seg = ui.ask("segments")
    big = seg.frame.iloc[0]
    st.markdown(f"Every flight carries a STATFOR **market segment**. "
                f"**{big['market_segment']}** is the largest, "
                f"{big['share']:.0%} of flights.")
    ui.chart(charts.ranked_bars(seg.frame, "market_segment", "flights", "flights"),
             seg, "segments")

    ui.question("When do flights leave the gate?")
    heat = ui.ask("departure_heat")
    first, last = busy_hours(heat.frame)
    ui.chart(charts.heat(heat.frame, "hour", "weekday", "flights", "flights",
                         y_labels=charts.WEEKDAYS),
             heat, "departure_heat",
             "Flights by actual off-block hour (UTC) and weekday, whole month. "
             f"Most departures fall between {first:02d} and {last:02d} UTC; "
             f"{quietest_day(heat.frame)} is the quietest day.")

    ui.question("How late do flights leave and arrive?")
    hist = ui.ask("offblock_delay_hist")
    dep = ui.ask("delay_by_segment")
    arr = ui.ask("arrival_delay_by_segment")
    on_time = hist.frame.loc[hist.frame["minutes"].between(-15, 10), "flights"].sum() \
        / hist.frame["flights"].sum()
    st.markdown(f"Delay is the actual minus the filed time. **{on_time:.0%}** of "
                "flights left the gate within 15 minutes of their filed off-block time.")
    ui.chart(charts.histogram(hist.frame, "minutes", "flights", "flights",
                              "off-block delay, minutes (5-minute bins, clamped at -30 and 120)"),
             hist, "delay_hist")
    a, b = st.columns(2)
    with a:
        st.markdown("**Off-block delay by segment**")
        ui.chart(charts.range_by_segment(dep.frame, "minutes"), dep, "dep_delay")
    with b:
        st.markdown("**Arrival delay by segment**")
        ui.chart(charts.range_by_segment(arr.frame, "minutes"), arr, "arr_delay")
    st.caption("Bars span the middle half of flights (25th to 75th percentile); the "
               "tick is the median. The last filed plan already absorbs some delay.")

    ui.question("How much further than the great circle do flights fly?")
    extra = ui.ask("extra_distance")
    st.markdown("`Actual Distance Flown` against the great-circle distance between "
                "the two aerodromes: the median extra distance per segment.")
    fig = charts.ranked_bars(extra.frame, "market_segment", "median_extra_pct",
                             "% extra distance (median)")
    ui.chart(fig, extra, "extra_distance",
             "Flights with a great circle of at least 50 NM. Short flights fly "
             "relatively further: climb, descent and approach paths weigh more.")

    ui.question("What cruise levels do airlines ask for?")
    ui.term("flight_level", "Flight level")
    rfl = ui.ask("requested_fl_hist")
    ui.chart(charts.stacked_by_segment(rfl.frame, "fl", "requested flight level (20-FL bins)"),
             rfl, "requested_fl",
             "Requested FL from the flight plan. Jets ask for FL340–380; regional "
             "turboprops for much lower levels.")
    ui.back_next("flights")
