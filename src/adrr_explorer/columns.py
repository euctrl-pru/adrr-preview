"""What every ADRR file and column holds: the text behind every help popup.

Help texts follow docs/superpowers/specs/2026-12-05-adrr-explorer-design.md.
"""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class Column:
    raw: str
    name: str
    type: str
    unit: str
    help: str


@dataclass(frozen=True)
class Dataset:
    key: str
    title: str
    file_pattern: str
    grain: str
    summary: str
    columns: Tuple[Column, ...]


_ID = Column("ECTRL ID", "ectrl_id", "integer", "",
             "EUROCONTROL's unique flight identifier. The key that joins all flight files.")


def _points(kind: str, what: str) -> Dataset:
    return Dataset(
        f"points_{kind.lower()}", f"Flight Points {kind}",
        f"Flight_Points_{kind}_YYYYMMDD_YYYYMMDD.csv.gz",
        f"a point of the {what}",
        "Each flight's path as ordered 4D points: time, flight level, latitude, "
        "longitude. About 40 points per flight.",
        (_ID,
         Column("Sequence Number", "seq", "integer", "", "Order of the point along the flight, from 0."),
         Column("Time Over", "time_over", "timestamp", "UTC", "Time the flight passes the point (UTC)."),
         Column("Flight Level", "fl", "integer", "FL", "Altitude at the point, in hundreds of feet. 0 on the ground."),
         Column("Latitude", "lat", "double", "°", "Latitude of the point, in decimal degrees."),
         Column("Longitude", "lon", "double", "°", "Longitude of the point, in decimal degrees.")))


def _crossings(kind: str, family: str) -> Dataset:
    if family == "FIR":
        id_col = Column("FIR ID", "fir_id", "string", "",
                        "Airspace crossed: an ICAO FIR (lower) or UIR (upper) code. "
                        "TAXI_OUT and TAXI_IN are pseudo-airspaces for time spent taxiing.")
        seq_help = "Order of the crossing along the flight, from 0 (the TAXI_OUT row)."
        what = "FIR/UIR crossing"
    else:
        id_col = Column("AUA ID", "aua_id", "string", "",
                        "ATC Unit Airspace crossed: the airspace a single ATC unit controls, "
                        "e.g. EGTTCTA. ATC_UNK means the airspace is not known.")
        seq_help = "Order of the crossing along the flight, from 1."
        what = "ATC unit airspace crossing"
    planned = "as planned in the last filed flight plan" if kind == "Filed" else "as flown"
    return Dataset(
        f"{family.lower()}s_{kind.lower()}", f"Flight {family}s {kind}",
        f"Flight_{family}s_{kind}_YYYYMMDD_YYYYMMDD.csv.gz",
        f"one {what}, {planned}",
        "The airspaces a flight passes through, in order, with the time it enters "
        "and leaves each.",
        (_ID,
         Column("Sequence Number", "seq", "integer", "", seq_help),
         id_col,
         Column("Entry Time", "entry_time", "timestamp", "UTC", "When the flight enters the airspace (UTC)."),
         Column("Exit Time", "exit_time", "timestamp", "UTC", "When the flight leaves the airspace (UTC).")))


def _airport(prefix: str, word: str):
    return (
        Column(prefix, prefix.lower(), "string", "",
               f"{word} aerodrome, ICAO code. ZZZZ means the aerodrome has no ICAO code."),
        Column(f"{prefix} Latitude", f"{prefix.lower()}_lat", "double", "°",
               f"Latitude of the {word.lower()} aerodrome, decimal degrees. Empty for ZZZZ."),
        Column(f"{prefix} Longitude", f"{prefix.lower()}_lon", "double", "°",
               f"Longitude of the {word.lower()} aerodrome, decimal degrees. Empty for ZZZZ."),
    )


_FLIGHTS = Dataset(
    "flights", "Flights", "Flights_YYYYMMDD_YYYYMMDD.csv.gz", "one flight",
    "Where from and to, which aircraft and operator, the market segment, and the "
    "filed and actual times.",
    (_ID, *_airport("ADEP", "Departure"), *_airport("ADES", "Destination"),
     Column("FILED OFF BLOCK TIME", "fobt", "timestamp", "UTC", "Off-block time in the last filed flight plan (UTC)."),
     Column("FILED ARRIVAL TIME", "filed_arr", "timestamp", "UTC", "Arrival time in the last filed flight plan (UTC)."),
     Column("ACTUAL OFF BLOCK TIME", "aobt", "timestamp", "UTC", "Off-block time actually flown, from the flown profile (UTC)."),
     Column("ACTUAL ARRIVAL TIME", "actual_arr", "timestamp", "UTC", "Arrival time actually flown, from the flown profile (UTC)."),
     Column("AC Type", "ac_type", "string", "", "ICAO aircraft type designator, e.g. B738."),
     Column("AC Operator", "ac_operator", "string", "",
            "ICAO three-letter operator code. ZZZ means no ICAO designator (mostly general and business aviation)."),
     Column("AC Registration", "ac_registration", "string", "", "Aircraft registration (tail number), without the dash."),
     Column("ICAO Flight Type", "flight_type", "string", "", "S scheduled, N non-scheduled."),
     Column("STATFOR Market Segment", "market_segment", "string", "",
            "EUROCONTROL STATFOR traffic segment: Mainline, Lowcost, Regional Aircraft, "
            "Business Aviation, Charter, All-Cargo, Other Types."),
     Column("Requested FL", "requested_fl", "integer", "FL", "Cruise flight level requested in the flight plan (hundreds of feet)."),
     Column("Actual Distance Flown (nm)", "distance_nm", "integer", "NM", "Length of the flown trajectory, in nautical miles.")))

_FIR = Dataset(
    "fir", "FIR", "FIR_<cycle>.csv.gz", "one vertex of a FIR/UIR boundary",
    "Each airspace's vertices in order make its boundary polygon, with its vertical limits.",
    (Column("Airspace ID", "airspace_id", "string", "", "FIR or UIR code. It matches FIR ID in the crossing files."),
     Column("Min Flight Level", "min_fl", "integer", "FL", "Lower vertical limit, flight level."),
     Column("Max Flight Level", "max_fl", "integer", "FL", "Upper vertical limit, flight level. 999 means unlimited."),
     Column("Sequence Number", "seq", "integer", "", "Order of the vertex around the boundary."),
     Column("Latitude", "lat", "double", "°", "Latitude of the vertex, decimal degrees."),
     Column("Longitude", "lon", "double", "°", "Longitude of the vertex, decimal degrees.")))

_ROUTE = Dataset(
    "route", "Route", "Route_<cycle>.csv.gz", "one point of an ATS route",
    "Each airway's points in order draw the route network.",
    (Column("Route ID", "route_id", "string", "", "ATS route designator, e.g. UL851."),
     Column("Sequence Number", "seq", "integer", "", "Order of the point along the route."),
     Column("Latitude", "lat", "double", "°", "Latitude of the point, decimal degrees."),
     Column("Longitude", "lon", "double", "°", "Longitude of the point, decimal degrees.")))

_AIRAC = Dataset(
    "airac", "AIRAC", "AIRAC_<cycle>.csv.gz", "one AIRAC cycle",
    "The dates each cycle is in force.",
    (Column("External ID", "cycle", "integer", "", "AIRAC cycle, YYNN (year, cycle number 01–13)."),
     Column("Date From", "date_from", "date", "", "First day the cycle is in force."),
     Column("Date To", "date_to", "date", "", "Last day the cycle is in force.")))

DATASETS: Dict[str, Dataset] = {
    d.key: d for d in (
        _FLIGHTS,
        _points("Filed", "last filed flight plan profile"),
        _points("Actual", "flown profile (from radar data)"),
        _crossings("Filed", "FIR"), _crossings("Actual", "FIR"),
        _crossings("Filed", "AUA"), _crossings("Actual", "AUA"),
        _FIR, _ROUTE, _AIRAC)
}


def rename_map(key: str) -> Dict[str, str]:
    """Raw column name -> snake_case name, for one dataset."""
    return {c.raw: c.name for c in DATASETS[key].columns}


def help_of(key: str, name: str) -> str:
    return next(c.help for c in DATASETS[key].columns if c.name == name)


#: Short explanations of the terms the tour leans on, shown in popovers.
TERMS: Dict[str, str] = {
    "filed_vs_actual": (
        "**Filed** is the flight as planned in its last filed flight plan. "
        "**Actual** is the flight as flown, rebuilt by the Network Manager from radar data. "
        "Comparing the two shows delays, re-routings and level changes."),
    "fir_vs_aua": (
        "A **FIR** (Flight Information Region) is an ICAO region, usually one per country; "
        "a **UIR** is its upper part. An **AUA** (ATC Unit Airspace) is the airspace of a "
        "single control unit, e.g. an area control centre, so it is finer than a FIR."),
    "airac": (
        "Aeronautical data changes on a fixed 28-day schedule, the **AIRAC cycle** "
        "(13 per year, named YYNN). FIR boundaries and routes are published per cycle, "
        "so each month folder carries the cycles in force that month."),
    "ectrl_id": (
        "Every flight gets a unique **ECTRL ID** from EUROCONTROL. It is the key in all "
        "seven flight files: join on it to put a flight's points and crossings beside its row."),
    "flight_level": (
        "A **flight level** is altitude in hundreds of feet on the standard pressure setting: "
        "FL350 is about 35,000 ft. 0 means the aircraft is on the ground."),
}
