# ADRR Explorer — design and data notes

## Request

A Streamlit guided tour of the EUROCONTROL Aviation Data Repository for Research (ADRR), styled like
[opdi-explorer](https://github.com/euctrl-pru/opdi-explorer) but in a different
colour. It explains every dataset, previews each one, shows what can be done with
it, and uses help popups for columns. Concise. A 15–30 minute demo.

## Data source

Downloaded with `adrr-download` (`uv run adrr.py --match '202509/*'`) into
`../adrr-download/data/202509/`. The archive runs monthly from 2015-01 to
2025-11, ~1,590 files, ~130 GB. One month folder holds 7 flight files plus
3–5 AIRAC reference files. The demo uses **September 2025** (≈1.5 GB).

All CSVs are gzip-compressed, with a quoted header. Flight files use timestamps
like `01-09-2025 00:02:18` (`%d-%m-%Y %H:%M:%S`, UTC). The AIRAC file uses `08-AUG-24`
(`%d-%b-%y`).

## Datasets (Sept 2025 profile)

| key | file | one row is | rows | per flight |
|---|---|---|---|---|
| flights | `Flights_YYYYMMDD_YYYYMMDD` | one flight | 968,854 | 1 |
| points_filed | `Flight_Points_Filed_…` | a point of the last filed flight plan profile | 36.3 M | 37.5 |
| points_actual | `Flight_Points_Actual_…` | a point of the flown profile (from radar data) | 38.2 M | 39.4 |
| firs_filed | `Flight_FIRs_Filed_…` | one FIR/UIR crossing, as planned | 8.27 M | 8.5 |
| firs_actual | `Flight_FIRs_Actual_…` | one FIR/UIR crossing, as flown | 8.38 M | 8.6 |
| auas_filed | `Flight_AUAs_Filed_…` | one ATC unit airspace crossing, as planned | 6.93 M | 7.1 |
| auas_actual | `Flight_AUAs_Actual_…` | one ATC unit airspace crossing, as flown | 7.22 M | 7.4 |
| fir | `FIR_<cycle>` | one vertex of a FIR/UIR boundary polygon | 60,738 (321 airspaces) | – |
| route | `Route_<cycle>` | one point of an ATS route | 155,150 (28,010 routes) | – |
| airac | `AIRAC_<cycle>` | one AIRAC cycle with its validity dates | 2 | – |

`ECTRL ID` joins every flight file. `FIR ID` in the crossings joins
`Airspace ID` in the FIR reference.

## Column dictionary (source of `columns.py`)

Raw name → snake_case name: help text.

**flights**
- `ECTRL ID` → `ectrl_id`: EUROCONTROL's unique flight identifier. The key that joins all flight files.
- `ADEP` → `adep`: Departure aerodrome, ICAO code. `ZZZZ` means the aerodrome has no ICAO code.
- `ADEP Latitude` / `ADEP Longitude` → `adep_lat` / `adep_lon`: Position of the departure aerodrome, in decimal degrees.
- `ADES` → `ades`: Destination aerodrome, ICAO code. `ZZZZ` means the aerodrome has no ICAO code.
- `ADES Latitude` / `ADES Longitude` → `ades_lat` / `ades_lon`: Position of the destination aerodrome, in decimal degrees.
- `FILED OFF BLOCK TIME` → `fobt`: Off-block time in the last filed flight plan (UTC).
- `FILED ARRIVAL TIME` → `filed_arr`: Arrival time in the last filed flight plan (UTC).
- `ACTUAL OFF BLOCK TIME` → `aobt`: Off-block time actually flown, from the flown profile (UTC).
- `ACTUAL ARRIVAL TIME` → `actual_arr`: Arrival time actually flown, from the flown profile (UTC).
- `AC Type` → `ac_type`: ICAO aircraft type designator, e.g. B738.
- `AC Operator` → `ac_operator`: ICAO three-letter operator code. `ZZZ` means no ICAO designator (mostly general and business aviation).
- `AC Registration` → `ac_registration`: Aircraft registration (tail number), without the dash.
- `ICAO Flight Type` → `flight_type`: `S` scheduled, `N` non-scheduled.
- `STATFOR Market Segment` → `market_segment`: EUROCONTROL STATFOR traffic segment: Mainline, Lowcost, Regional Aircraft, Business Aviation, Charter, All-Cargo, Other Types.
- `Requested FL` → `requested_fl`: Cruise flight level requested in the flight plan (hundreds of feet).
- `Actual Distance Flown (nm)` → `distance_nm`: Length of the flown trajectory, in nautical miles.

**points_filed / points_actual**
- `ECTRL ID` → `ectrl_id`: as above.
- `Sequence Number` → `seq`: Order of the point along the flight, from 0.
- `Time Over` → `time_over`: Time the flight passes the point (UTC).
- `Flight Level` → `fl`: Altitude at the point, hundreds of feet. 0 on the ground.
- `Latitude` / `Longitude` → `lat` / `lon`: Position, decimal degrees.

**firs_* / auas_***
- `ECTRL ID` → `ectrl_id`: as above.
- `Sequence Number` → `seq`: Order of the crossing along the flight. FIR files start at 0 with the `TAXI_OUT` row; AUA files start at 1.
- `FIR ID` → `fir_id`: Airspace crossed: an ICAO FIR (lower) or UIR (upper) code. `TAXI_OUT` and `TAXI_IN` are pseudo-airspaces for time spent taxiing.
- `AUA ID` → `aua_id`: ATC Unit Airspace crossed: the airspace a single ATC unit controls, e.g. EGTTCTA. `ATC_UNK` means the airspace is not known.
- `Entry Time` / `Exit Time` → `entry_time` / `exit_time`: When the flight enters and leaves the airspace (UTC).

**fir**
- `Airspace ID` → `airspace_id`: FIR or UIR code. It matches `FIR ID` in the crossing files.
- `Min Flight Level` / `Max Flight Level` → `min_fl` / `max_fl`: Vertical limits, in flight levels. 999 means unlimited.
- `Sequence Number` → `seq`: Order of the vertex around the boundary.
- `Latitude` / `Longitude` → `lat` / `lon`: Vertex position.

**route**
- `Route ID` → `route_id`: ATS route designator, e.g. UL851.
- `Sequence Number` → `seq`: Order of the point along the route.
- `Latitude` / `Longitude` → `lat` / `lon`: Point position.

**airac**
- `External ID` → `cycle`: AIRAC cycle, YYNN (year, cycle number 01–13).
- `Date From` / `Date To` → `date_from` / `date_to`: First and last day the cycle is in force.

## Observed quirks (shown in the app as "Good to know")

- 196,110 flights (20%) have operator `ZZZ`; 1,078 have no registration; 419 have no requested FL.
- 1,802 flights have `ZZZZ` as an aerodrome.
- The flight files of a month hold slightly more IDs in the points/crossing files (≈969.4k) than in Flights (968.9k): join from Flights.
- AIRAC_2509 lists cycles 2408 and 2409 (2024 dates): show as published, flag it.
- A reference folder holds two cycles (e.g. FIR_2508 and FIR_2509); the app uses the highest.
- FIR polygons outside Europe exist (e.g. AGGGFIR in the Pacific); some cross the antimeridian.

## Design

- Same architecture as opdi-explorer: `scripts/build_cache.py` reads the raw month with DuckDB and saves every chart's answer (parquet + its SQL) in `cache/`. The app reads only the cache, so it starts in seconds.
- Five steps across the top: **1 Start · 2 Flights · 3 Trajectories · 4 Airspace crossings · 5 Reference data**.
- opdi-explorer's layout and CSS (step label, lead, cards, number boxes, question headings, "Show the query" expanders, Back/Next). Accent colour indigo instead of teal. Filed vs actual always means grey (filed) vs accent (actual).
- Help popups: `help=` on every `st.column_config` column in dataframe previews (hover the header), plus `st.popover` "ⓘ" next to dataset titles and key terms (Filed vs Actual, FIR vs AUA, AIRAC).
- Raw files are never committed. The `cache/` (aggregates and samples of ≤ 200 rows) is committed so the app can be deployed: EUROCONTROL publishes ADRR and wants to advertise it. Pages credit EUROCONTROL as the source.
