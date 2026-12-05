# ADRR Explorer

A guided tour of the [EUROCONTROL R&D Data Archive (ADRR)](https://www.eurocontrol.int/dashboard/rnd-data-archive):
what is in each of its ten monthly files, a preview of every one, and what you
can work out from them. Styled after [opdi-explorer](https://github.com/euctrl-pru/opdi-explorer).

## Run it

```sh
uv run streamlit run streamlit_app.py
```

The app reads only `cache/`, which is committed: aggregates and samples of at
most 200 rows from one month (September 2025). No raw ADRR files are in this
repository.

## The tour

1. **Start**: the four families of files, one flight in all of them, the month in numbers.
2. **Flights**: one row per flight; airports, segments, departure times, delays, extra distance, requested levels.
3. **Trajectories**: filed vs flown 4D profiles; where the traffic is; flown vs filed path length.
4. **Airspace crossings**: FIRs and ATC unit airspaces entered; busiest FIRs, hourly load, re-routes, taxi times.
5. **Reference data**: FIR boundaries, the route network, AIRAC cycles.

Every preview column has a help popup (hover its name), and every chart shows the
DuckDB query behind it.

## Rebuild the cache

Download a month with [adrr-download](../adrr-download) (an ADRR account is needed):

```sh
cd ../adrr-download && uv run adrr.py --match '202509/*'
cd ../adrr-preview && uv run scripts/build_cache.py --month 202509
```

`--data-dir` points elsewhere (default `../adrr-download/data`, or `$ADRR_DATA_DIR`).
The build stages the CSVs as parquet in `.staging/` (about 1.5 GB, ignored by git)
and takes under a minute.

## Develop

```sh
uv run pytest
```

Tests run against a synthetic month in the raw file format (`tests/conftest.py`).

Source: EUROCONTROL R&D Data Archive (ADRR).
