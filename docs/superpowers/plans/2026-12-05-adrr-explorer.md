# ADRR Explorer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A five-step Streamlit guided tour of one month of ADRR data, in opdi-explorer's style with an indigo accent, which explains, previews and demonstrates every dataset.

**Architecture:** `scripts/build_cache.py` opens the raw month folder with DuckDB, defines snake_case views over the CSVs, runs every named answer, and saves each as parquet with its SQL in `cache/`. The Streamlit app reads only `cache/`: one module per step, sharing `ui.py` (layout pieces), `style.py` (palette, CSS, Plotly template), `charts.py` (figures) and `columns.py` (the dictionary that drives help popups).

**Tech Stack:** Python 3.12 (uv-managed), streamlit>=1.50, duckdb>=1.3, plotly>=6.0, pandas>=2.0, pyarrow>=15, pytest.

**Spec:** `docs/superpowers/specs/2026-12-05-adrr-explorer-design.md` (dataset table, column dictionary, quirks). Reference implementation for style: https://github.com/euctrl-pru/opdi-explorer (`src/opdi_explorer/style.py`, `ui.py`, `steps/start.py`).

## Global Constraints

- Repo: `adrr-preview/`. Work on branch `feature/explorer`. Package at `src/adrr_explorer/`, entry `streamlit_app.py` (adds `src/` to `sys.path` as opdi does).
- Run everything with `uv run` (a `pyproject.toml` with the deps above, plus a matching `requirements.txt`). Do not use the system/conda Python: its numpy is broken.
- Raw data default: `../adrr-download/data`, overridable with env `ADRR_DATA_DIR`; month default `202509`, overridable with `--month`.
- `.gitignore` must contain `data/`, `*.csv.gz`: raw files never go in git. `cache/` (aggregates and samples of ≤ 200 rows) **is committed** so the app deploys like opdi-explorer (EUROCONTROL publishes ADRR and wants to advertise it). Keep `cache/` under 50 MB. Every page footer credits "Source: EUROCONTROL R&D Data Archive (ADRR)".
- Commits: brief subject, short body only where needed. **No `Co-Authored-By` or "Generated with" lines** (user's global rule).
- Accent `#4f46e5` (indigo). Filed = `#9ca3af` (grey, dashed where a line), Actual = accent. Categorical palette for market segments validated with the `dataviz` skill's checker before use (Task 6).
- `.streamlit/config.toml`: `toolbarMode = "minimal"`, `gatherUsageStats = false`, `theme.base = "light"`, `theme.primaryColor = "#4f46e5"`.
- Tone: concise. Lead paragraph ≤ 3 sentences per step; each question's answer ≤ 2 sentences, with numbers computed from the cache, never hard-coded.
- Every dataframe preview gets `column_config` with `help=` from `columns.py`: no column without a help text.

## Review Focus

1. **Cache missing or partial** → app shows an `st.info` telling you to run `uv run scripts/build_cache.py` (no traceback). Test: Task 6 `test_app_without_cache`.
2. **A picked example flight has no filed (or no actual) points/crossings** → the chart draws what exists and a caption says which half is missing. Test: Task 8 `test_flight_map_one_side_missing`.
3. **FIR polygons that cross the antimeridian or lie far outside Europe** → excluded from the GeoJSON, never smeared across the map. Test: Task 5 `test_geojson_skips_antimeridian`.
4. **Nulls in `requested_fl`, `ac_registration`, coords of `ZZZZ` aerodromes** → aggregates ignore them and say how many were left out; maps skip null coordinates. Test: Task 3 `test_airports_skip_null_coords`.
5. **Month folder holds two reference cycles (FIR_2508 + FIR_2509) or a missing file** → highest cycle is used; a missing flight file fails the build naming the file. Tests: Task 1 `test_month_files_picks_highest_cycle`, `test_month_files_missing_raises`.

---

### Task 1: Project scaffold, file discovery and views

**Files:**
- Create: `pyproject.toml`, `requirements.txt`, `.gitignore`, `.streamlit/config.toml`
- Create: `src/adrr_explorer/__init__.py`, `src/adrr_explorer/config.py`, `src/adrr_explorer/files.py`
- Test: `tests/conftest.py`, `tests/test_files.py`

**Interfaces:**
- Produces:
  - `config.DATA_DIR: Path`, `config.CACHE_DIR: Path` (= repo `cache/`), `config.MONTH = "202509"`
  - `files.FLIGHT_FILES = ("flights","points_filed","points_actual","firs_filed","firs_actual","auas_filed","auas_actual")`, `files.REFERENCE_FILES = ("fir","route","airac")`
  - `files.month_files(data_dir: Path, month: str) -> dict[str, Path]`: keys are all ten dataset keys. Raises `FileNotFoundError` naming the pattern when one is absent.
  - `files.connect(paths: dict[str, Path]) -> duckdb.DuckDBPyConnection`: in-memory connection with one view per key, columns renamed per the spec's dictionary (via `columns.rename_map(key)`, Task 2. Until then a local dict) and timestamps parsed (`%d-%m-%Y %H:%M:%S`; AIRAC dates `%d-%b-%y` → DATE).
  - `files.VIEW_SQL: dict[str, str]`: the `CREATE VIEW` text per key, shown in the app.
  - Fixture `month_dir(tmp_path) -> Path`: a synthetic `202509/` with all files in the exact raw format (quoted header, same column names), 3 flights (ids 1, 2, 3; flight 3 has `ADEP` = `ZZZZ` with null coords and null `Requested FL`), plus both `FIR_2508` and `FIR_2509`, one FIR polygon crossing the antimeridian (`AGGGFIR` lon 159 → -170).

- [ ] **Step 1: Create branch `feature/explorer`; write scaffold files** (pyproject, requirements, .gitignore, config.toml per Global Constraints).
- [ ] **Step 2: Write failing tests**

```python
def test_month_files_finds_all(month_dir):
    paths = files.month_files(month_dir.parent, "202509")
    assert set(paths) == set(files.FLIGHT_FILES + files.REFERENCE_FILES)

def test_month_files_picks_highest_cycle(month_dir):
    assert files.month_files(month_dir.parent, "202509")["fir"].name == "FIR_2509.csv.gz"

def test_month_files_missing_raises(month_dir):
    next(month_dir.glob("Flights_*")).unlink()
    with pytest.raises(FileNotFoundError, match="Flights_"):
        files.month_files(month_dir.parent, "202509")

def test_views_rename_and_parse(month_dir):
    con = files.connect(files.month_files(month_dir.parent, "202509"))
    row = con.sql("select ectrl_id, aobt, market_segment from flights where ectrl_id=1").fetchone()
    assert isinstance(row[1], datetime.datetime)
    assert con.sql("select count(*) from points_actual").fetchone()[0] > 0
    assert con.sql("select typeof(date_from) from airac limit 1").fetchone()[0] == "DATE"
```

- [ ] **Step 3: Run** `uv run pytest tests/test_files.py -v` → FAIL (module missing).
- [ ] **Step 4: Implement `files.py`.** Glob per key (`Flights_*.csv.gz`, `Flight_Points_Filed_*`, …, `FIR_*`, `Route_*`, `AIRAC_*`); for reference keys pick the max by the 4-digit suffix. Views use `read_csv(path, header=true, timestampformat=...)` with explicit `columns=` types where auto-detect could guess wrong (`ECTRL ID` BIGINT, `Requested FL` INTEGER).
- [ ] **Step 5: Run** tests → PASS.
- [ ] **Step 6: Commit** `feat: scaffold explorer, discover month files, define views`.

### Task 2: Column dictionary

**Files:**
- Create: `src/adrr_explorer/columns.py`
- Modify: `src/adrr_explorer/files.py` (use `rename_map`)
- Test: `tests/test_columns.py`

**Interfaces:**
- Produces:
  - `Column(raw: str, name: str, type: str, unit: str, help: str)` (frozen dataclass)
  - `Dataset(key, title, file_pattern, grain, summary, columns: tuple[Column, ...])`. `title`/`grain` as in the spec's dataset table; `summary` one sentence.
  - `DATASETS: dict[str, Dataset]` for all ten keys, help texts copied verbatim from the spec's dictionary.
  - `rename_map(key) -> dict[str, str]` raw → name; `help_of(key, name) -> str`.
  - `TERMS: dict[str, str]` for popovers: keys `"filed_vs_actual"`, `"fir_vs_aua"`, `"airac"`, `"ectrl_id"`, `"flight_level"`; each ≤ 3 sentences.

- [ ] **Step 1: Write failing tests**

```python
def test_every_raw_column_documented(month_dir):
    paths = files.month_files(month_dir.parent, "202509")
    for key, path in paths.items():
        header = gzip.open(path, "rt").readline().strip().replace('"', "").split(",")
        assert header == [c.raw for c in columns.DATASETS[key].columns], key

def test_help_texts_present():
    for ds in columns.DATASETS.values():
        assert all(len(c.help) > 10 for c in ds.columns)
```

- [ ] **Step 2: Run** → FAIL. **Step 3: Implement**; switch `files.connect` to `rename_map`. **Step 4: Run** `uv run pytest -v` → PASS.
- [ ] **Step 5: Commit** `feat: column dictionary for all ADRR datasets`.

### Task 3: Answers for Start and Flights, cache, build script

**Files:**
- Create: `src/adrr_explorer/data.py`, `src/adrr_explorer/cache.py`, `src/adrr_explorer/build.py`, `scripts/build_cache.py`
- Test: `tests/test_data.py`, `tests/test_cache.py`

**Interfaces:**
- Consumes: `files.connect`, `files.month_files`.
- Produces:
  - `data.Result(frame: pd.DataFrame, sql: str)` (dataclass).
  - `data.answer(con, sql: str) -> Result`: runs and wraps.
  - `data.ANSWERS: dict[str, Callable[[con], Result]]`. Every function's SQL is a module constant so the app can show it. This task adds (columns in parentheses, exact names):
    - `dataset_sizes` (dataset, rows, flights, file_mb). `file_mb` is filled by `build.py` from file sizes.
    - `month_numbers` (flights, airports, operators, aircraft_types, registrations, airspaces_crossed)
    - `daily_flights` (day DATE, market_segment, flights)
    - `example_flights` (ectrl_id, adep, ades, ac_type, ac_operator, market_segment, distance_nm, n_firs, label): one flight per market segment (except Other Types); `adep<>ades`, both coords non-null, operator ≠ `ZZZ`; pick max `n_firs` (actual FIRs excluding TAXI_*), tie → lowest id. `label` = `"{adep} → {ades} · {ac_operator} {ac_type} ({market_segment})"`.
    - `sample_flights`: 200 rows `ORDER BY hash(ectrl_id)` all columns. Same rule for every `sample_*`.
    - `airports` (icao, lat, lon, departures, arrivals) excluding null coords.
    - `segments` (market_segment, flights, share)
    - `departure_heat` (weekday 0=Mon, hour, flights) from `aobt`.
    - `offblock_delay_hist` (minutes bucket of 5, flights) with `aobt - fobt` clamped to [-30, 120].
    - `delay_by_segment` (market_segment, p25, median, p75) of off-block delay; `arrival_delay_by_segment` same for `actual_arr - filed_arr`.
    - `extra_distance` (market_segment, flights, median_extra_pct) where extra = `distance_nm / great_circle_nm - 1`, great circle by haversine on ADEP/ADES coords (R = 3440.065 nm), only flights with great circle ≥ 50 nm.
    - `requested_fl_hist` (fl bucket of 20, market_segment, flights), `null_counts` (column, nulls) for requested_fl, ac_registration, adep_lat.
  - `data.per_flight(con, ectrl_id: int) -> dict[str, Result]` with keys `flight` (one row of flights), `points` (kind 'filed'|'actual', seq, time_over, fl, lat, lon), `firs` (kind, seq, fir_id, entry_time, exit_time), `auas` (kind, seq, aua_id, entry_time, exit_time).
  - `cache.save(root: Path, name: str, result: Result)`, `cache.load(root, name) -> Result` (raises `cache.Missing`), `cache.save_json(root, name, obj)`, `cache.load_json(root, name)`, `cache.exists(root) -> bool` (manifest present), `cache.manifest(root) -> dict` with `month`, `built_at`, `fir_cycle`, `route_cycle`, `answers: {name: {"file": ..., "sql": ...}}`. Per-flight names: `flight/{id}/{key}`; file names replace `/` with `__`.
  - `build.build(data_dir: Path, month: str, cache_dir: Path) -> dict`: runs all `ANSWERS`, then `per_flight` for each example flight, writes manifest, returns it. Prints one line per answer with its seconds.
  - `scripts/build_cache.py`: argparse `--data-dir` (default `config.DATA_DIR`), `--month` (default `config.MONTH`), `--cache-dir`.

- [ ] **Step 1: Write failing tests** (against `month_dir`):

```python
def test_month_numbers(con):
    r = data.ANSWERS["month_numbers"](con).frame.iloc[0]
    assert r.flights == 3

def test_airports_skip_null_coords(con):
    assert "ZZZZ" not in set(data.ANSWERS["airports"](con).frame.icao)

def test_extra_distance_positive(con):
    f = data.ANSWERS["extra_distance"](con).frame
    assert (f.median_extra_pct > -5).all()

def test_example_flights_excludes_zzz(con):
    assert "ZZZ" not in set(data.ANSWERS["example_flights"](con).frame.ac_operator)

def test_per_flight_both_kinds(con):
    p = data.per_flight(con, 1)["points"].frame
    assert set(p.kind) == {"filed", "actual"}

def test_cache_roundtrip(tmp_path):
    r = data.Result(pd.DataFrame({"a": [1]}), "select 1 as a")
    cache.save(tmp_path, "flight/1/points", r)
    assert cache.load(tmp_path, "flight/1/points").sql == "select 1 as a"

def test_build_writes_manifest(month_dir, tmp_path):
    m = build.build(month_dir.parent, "202509", tmp_path / "cache")
    assert m["month"] == "202509" and "sample_flights" in m["answers"]
    assert cache.exists(tmp_path / "cache")
```

(`con` fixture in conftest = `files.connect(files.month_files(month_dir.parent, "202509"))`.)
- [ ] **Step 2: Run** `uv run pytest -v` → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: flight answers, cache and build script`.

### Task 4: Answers for Trajectories and Airspace crossings

**Files:**
- Modify: `src/adrr_explorer/data.py`
- Test: `tests/test_data.py`

**Interfaces:**
- Produces (added to `ANSWERS`):
  - `sample_points_actual`, `sample_points_filed`, `sample_firs_actual`, `sample_auas_actual`: 200 rows each, taken as **whole flights** (all rows of the first N ids by `hash`, until ≥ 200 rows), ordered by id, seq.
  - `traffic_density` (lat_bin, lon_bin, points): actual points with `fl >= 100`, 0.5° bins, bbox lat 25..72, lon -30..45.
  - `path_length_diff` (pct bucket of 1, flights): per flight, filed and actual path length = sum of haversine between consecutive points; `actual/filed - 1` in %, clamped to [-10, 20].
  - `fir_traffic` (fir_id, flights, hours) from `firs_actual`, excluding `TAXI_OUT`/`TAXI_IN`, all FIRs.
  - `fir_hourly` (fir_id, hour, flights) for the 15 FIRs with most flights, hour from `entry_time`.
  - `fir_sequence_match` (outcome, flights): outcome `'same'` when the ordered list of actual fir_id (no TAXI_*) equals the filed list, else `'different'`.
  - `aua_traffic` (aua_id, flights, hours) top 20 excluding `ATC_UNK`; plus `aua_unknown_share` (share).
  - `taxi_times` (kind 'out'|'in', median_min, p90_min) from `firs_actual` TAXI_* rows.

- [ ] **Step 1: Write failing tests**

```python
def test_fir_traffic_excludes_taxi(con):
    assert not {"TAXI_OUT", "TAXI_IN"} & set(data.ANSWERS["fir_traffic"](con).frame.fir_id)

def test_sequence_match_counts_all_flights(con):
    assert data.ANSWERS["fir_sequence_match"](con).frame.flights.sum() == 3

def test_samples_are_whole_flights(con):
    f = data.ANSWERS["sample_points_actual"](con).frame
    for _, g in f.groupby("ectrl_id"):
        assert list(g.seq) == list(range(g.seq.min(), g.seq.max() + 1))
```

- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: trajectory and airspace answers`.

### Task 5: Reference-data answers and FIR GeoJSON

**Files:**
- Modify: `src/adrr_explorer/data.py`, `src/adrr_explorer/build.py`
- Test: `tests/test_data.py`

**Interfaces:**
- Produces:
  - `ANSWERS`: `fir_list` (airspace_id, kind 'FIR'|'UIR'|'other' by suffix, min_fl, max_fl, vertices), `sample_fir`, `sample_route` (first 200 rows by route_id, seq), `route_counts` (routes, points), `airac` (cycle, date_from, date_to).
  - `ANSWERS["route_lines"]` (route_id, seq, lat, lon), only routes with every point inside lat 25..72, lon -30..45.
  - `data.fir_geojson(con) -> dict`: FeatureCollection, one Polygon per airspace_id (ring closed, `[lon, lat]`), `properties: {airspace_id, min_fl, max_fl}`. Skip an airspace when its lon span > 180 or its centroid is outside lat 25..75, lon -40..50. `build` saves it with `cache.save_json(root, "fir_geojson", ...)`.

- [ ] **Step 1: Write failing tests**

```python
def test_geojson_skips_antimeridian(con):
    ids = {f["properties"]["airspace_id"] for f in data.fir_geojson(con)["features"]}
    assert "AGGGFIR" not in ids and ids

def test_geojson_rings_closed(con):
    for f in data.fir_geojson(con)["features"]:
        ring = f["geometry"]["coordinates"][0]
        assert ring[0] == ring[-1]
```

- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: reference answers and FIR boundaries`.

### Task 6: Style, UI pieces, app shell and Start step

**Files:**
- Create: `src/adrr_explorer/style.py`, `src/adrr_explorer/ui.py`, `src/adrr_explorer/charts.py`, `src/adrr_explorer/steps/__init__.py`, `src/adrr_explorer/steps/start.py`, `streamlit_app.py`
- Test: `tests/test_app.py`, `tests/test_style.py`, `tests/step_app.py`

**Interfaces:**
- Consumes: `cache.*`, `columns.DATASETS`, `columns.TERMS`.
- Produces:
  - `style.ACCENT="#4f46e5"`, `style.FILED="#9ca3af"`, `style.ACTUAL=ACCENT`, `style.SEGMENT_COLOUR: dict[str,str]` (7 segments; Other Types gets neutral `#7a7f87`; the six others validated with the dataviz skill's checker; record the checker command and result in the module docstring, as opdi does), `style.SEQUENTIAL` (indigo ramp, light → dark), `style.apply(fig, height=380, legend=True)`, `style.page_css() -> str`: opdi's CSS with every `0,163,163` / `#00a3a3` replaced by the indigo equivalent; same class names (`ex-step`, `ex-lead`, `ex-card`, `ex-nums`, `ex-numbox`, `ex-q`, `ex-table`, `st-key-tip`), drop the `ex-flight .route` maplibre rules only if unused.
  - `ui.STEPS = [("start","Start","Ten files, one key"), ("flights","Flights","One row per flight"), ("trajectories","Trajectories","Filed and flown 4D profiles"), ("airspaces","Airspace crossings","FIRs and ATC sectors entered"), ("reference","Reference data","FIR boundaries, routes, AIRAC")]`, `ui.PAGES`.
  - `ui.ask(name) -> data.Result` (cached `st.cache_data`; on `cache.Missing` → `st.error` + `st.stop()`), `ui.ask_json(name)`.
  - `ui.header(key, lead) -> None`: step label, title, right column shows `Month: September 2025` (from manifest) as a static caption with `help="Every chart on this page is computed from this month's files."`.
  - `ui.numbers(dict)`, `ui.table(rows, headers, classes)`, `ui.chart(fig, result, key, note=None)`, `ui.query(result, label="Show the query")`, `ui.question(text, answer=None)`, `ui.back_next(key)`, `ui.number(value, digits=0)`: as in opdi `ui.py`.
  - `ui.term(key, label)`: `st.popover(f"ⓘ {label}")` showing `columns.TERMS[key]`.
  - `ui.column_config(dataset_key) -> dict`; `ui.preview(dataset_key, result, height=320)`: `st.dataframe` with `column_config` built from `columns.DATASETS[key]`: a `help=` on every column; DatetimeColumn for timestamps; NumberColumn for lat/lon with format `%.4f`.
  - `ui.dataset_intro(key)`: a card (`ex-card`) with title, grain, summary, file pattern, plus `ui.table` of columns (name, type/unit, meaning) inside an expander "The columns".
  - `charts.daily_flights(frame)`: stacked bars by segment, `SEGMENT_COLOUR`.
  - `tests/step_app.py`: a test-only script that puts `src/` on the path and calls `importlib.import_module(f"adrr_explorer.steps.{st.query_params['step']}").render()`. Page tests use `at = AppTest.from_file("tests/step_app.py"); at.query_params["step"] = "<key>"; at.run()`.
- Start page (`steps/start.py::render`) content, in order:
  1. Lead: "The R&D Data Archive (ADRR) is EUROCONTROL's monthly archive of IFR flights in the European network: what was planned and what was flown. Each month is ten files joined by one key. This tour shows what is in each and what you can do with it."
  2. "Four families" — 4 `ex-card`s in a row: **Flights** (1 file), **Trajectories** (Points Filed/Actual), **Airspace crossings** (FIRs and AUAs, Filed/Actual), **Reference data** (FIR, Route, AIRAC). Under them `ui.term("filed_vs_actual", "Filed vs Actual")` and `ui.term("ectrl_id", "ECTRL ID")`.
  3. "The files of one month": `ui.table` from `dataset_sizes` (file, one row is, rows, per flight, size MB) + `ui.query`.
  4. "One flight in every file": first example flight: a flight card (route, operator, type, segment, times), then one line per file with its row count for that id (e.g. "Points Actual: 41 rows"), and a tip box linking to Trajectories.
  5. "September 2025 in numbers": `ui.numbers` from `month_numbers`; `charts.daily_flights` from `daily_flights`, with a note on the weekday rhythm.
  6. "Good to know" expander: the spec's quirks as bullets, the numbers from `null_counts`/`month_numbers`.
  7. Tour cards (as opdi) + `back_next`.
  - `streamlit_app.py`: as opdi's: `set_page_config(page_title="ADRR Explorer", page_icon="✈️", layout="wide", initial_sidebar_state="collapsed")`, a no-cache info page, then `st.navigation(pages, position="top")`.

- [ ] **Step 1: Run the `dataviz` skill's palette checker** on the six segment hues; adjust until all checks pass; paste result into `style.py` docstring.
- [ ] **Step 2: Write failing tests** (`streamlit.testing.v1.AppTest`; conftest fixture `built_cache` = `build.build(month_dir…)` into tmp, monkeypatching `config.CACHE_DIR`):

```python
def test_app_without_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "none")
    at = AppTest.from_file("streamlit_app.py").run()
    assert not at.exception and "build_cache.py" in at.info[0].value

def test_start_renders(built_cache):
    at = AppTest.from_file("streamlit_app.py").run()
    assert not at.exception and at.title[0].value == "Start"

def test_page_css_uses_indigo():
    css = style.page_css()
    assert "#4f46e5" in css and "0,163,163" not in css
```

- [ ] **Step 3: Run** → FAIL. **Step 4: Implement.** **Step 5: Run** `uv run pytest -v` → PASS.
- [ ] **Step 6: Commit** `feat: app shell, styling and Start step`.

### Task 7: Flights step

**Files:**
- Create: `src/adrr_explorer/steps/flights.py`
- Modify: `src/adrr_explorer/charts.py`, `streamlit_app.py` (register), `tests/test_app.py`

**Interfaces:**
- Consumes: answers from Task 3; `ui.*`.
- Produces `charts.airport_map(frame)` (Scattermap, `carto-positron`, size ∝ sqrt(departures+arrivals), hover icao/deps/arrs), `charts.ranked_bars(frame, x, y, label)`, `charts.heat(frame, x, y, z, label)`, `charts.histogram(frame, x, y, label, colour=ACCENT)`, `charts.box_by_segment(frame)` (p25/median/p75 as bars with error whiskers, coloured by segment).
- Content: lead (one row = one flight; 18 columns; planned and actual times side by side) → `ui.dataset_intro("flights")` → "Look at the table" `ui.preview("flights", sample_flights)` with caption "Hover a column name for what it holds." → questions:
  1. "Where do flights depart and arrive?" `airport_map`.
  2. "Who flies?" segment bars from `segments`.
  3. "When do flights leave the gate?" `heat` of `departure_heat` (weekday × hour UTC).
  4. "How late do flights leave and arrive?" `offblock_delay_hist` + `delay_by_segment` / `arrival_delay_by_segment` side by side; note: "Delay = actual minus last filed time; the last filed plan already absorbs some delay."
  5. "How much further than the great circle do flights fly?" `extra_distance` bars; note how it is computed.
  6. "What cruise levels do airlines ask for?" `requested_fl_hist` stacked by segment, with `ui.term("flight_level", "Flight level")`.
  - Each question `ui.chart(..., result, key)` so its SQL shows.

- [ ] **Step 1: Write failing test** `test_flights_renders(built_cache)` via `tests/step_app.py` with step `flights`: assert no exception, ≥ 6 Plotly charts (`at.get("plotly_chart")`), and a unit test `test_preview_config_has_help()` asserting `ui.column_config("flights")` (the dict `ui.preview` passes on) has a non-empty `help` for every column of `columns.DATASETS["flights"]`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: Flights step`.

### Task 8: Trajectories step

**Files:**
- Create: `src/adrr_explorer/steps/trajectories.py`
- Modify: `src/adrr_explorer/charts.py`, `streamlit_app.py`, `tests/test_app.py`, `tests/test_charts.py`

**Interfaces:**
- Consumes: `flight/{id}/points`, `example_flights`, Task 4 answers.
- Produces `charts.flight_map(points: pd.DataFrame) -> Figure` (two Scattermap lines, filed dashed `FILED`, actual solid `ACTUAL`, hover time/FL; fits bounds to the points), `charts.vertical_profile(points)` (x = minutes since first actual point, y = FL, filed vs actual), `charts.density_map(frame)` (Densitymap or Scattermap squares with `SEQUENTIAL`).
- Content: lead (a trajectory is a sequence of 4D points: time, FL, lat, lon; two versions per flight) + `ui.term("filed_vs_actual", "Filed vs Actual")` → two `dataset_intro` cards side by side (points_filed, points_actual) → "One flight, planned and flown": `st.selectbox` of `example_flights.label` (help: "Six flights, one per market segment, chosen for crossing many FIRs.") → `flight_map` + `vertical_profile` + caption stating point counts per kind and the difference in arrival time → preview tabs Filed | Actual (`ui.preview`) → questions:
  1. "Where is the traffic?" `density_map` of `traffic_density` ("Actual points above FL100, whole month.")
  2. "Do flights fly the path they filed?" `histogram` of `path_length_diff`; one-sentence answer with the median.

- [ ] **Step 1: Write failing tests**

```python
def test_flight_map_one_side_missing():
    pts = pd.DataFrame({"kind": ["actual"]*2, "seq": [0, 1], "time_over": pd.to_datetime(["2025-09-01 00:00", "2025-09-01 01:00"]),
                        "fl": [0, 350], "lat": [50.0, 51.0], "lon": [4.0, 5.0]})
    fig = charts.flight_map(pts)
    assert len(fig.data) == 1

def test_trajectories_renders(built_cache):  # via tests/step_app.py, step "trajectories"
    assert not at.exception and at.selectbox and len(at.get("plotly_chart")) >= 4
```

- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (caption "No filed profile for this flight." when one kind is absent). **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: Trajectories step`.

### Task 9: Airspace crossings step

**Files:**
- Create: `src/adrr_explorer/steps/airspaces.py`
- Modify: `src/adrr_explorer/charts.py`, `streamlit_app.py`, `tests/test_app.py`

**Interfaces:**
- Consumes: `flight/{id}/firs`, `flight/{id}/auas`, Task 4 answers, `fir_geojson`.
- Produces `charts.crossing_timeline(frame, id_col)` (Gantt via `px.timeline`, y = airspace, colour filed/actual, filed bar offset so both visible), `charts.fir_choropleth(geojson, fir_traffic)` (Choroplethmap, `featureidkey="properties.airspace_id"`, `SEQUENTIAL`, hover id/flights/hours).
- Content: lead (each crossing file lists the airspaces a flight enters, with entry and exit times; FIRs are the ICAO regions, AUAs the airspaces of single ATC units) + `ui.term("fir_vs_aua", "FIR vs AUA")` → `dataset_intro` for firs_actual and auas_actual (state that the Filed versions have identical columns) → "One flight across Europe": same flight selectbox (keep selection in `st.session_state["flight"]` across steps) → tabs FIRs | AUAs, each a `crossing_timeline`; caption explains `TAXI_OUT`/`TAXI_IN`/`ATC_UNK` → preview → questions:
  1. "Which FIRs are busiest?" `fir_choropleth` + `ranked_bars` top 15 of `fir_traffic`. Note that UIR and FIR are counted separately.
  2. "When are they busy?" `heat` of `fir_hourly`.
  3. "Do flights cross the FIRs they filed?" share from `fir_sequence_match` as `ui.numbers`, one-sentence interpretation.
  4. "How long is the taxi?" `ui.numbers` from `taxi_times`.
  5. "Which ATC units handle most flights?" `ranked_bars` of `aua_traffic`, caption with `aua_unknown_share`.

- [ ] **Step 1: Write failing test** `test_airspaces_renders(built_cache)`: no exception, ≥ 5 charts, a `tabs` element. **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: Airspace crossings step`.

### Task 10: Reference data step

**Files:**
- Create: `src/adrr_explorer/steps/reference.py`
- Modify: `src/adrr_explorer/charts.py`, `streamlit_app.py`, `tests/test_app.py`

**Interfaces:**
- Consumes: Task 5 answers, `fir_geojson`, manifest `fir_cycle`/`route_cycle`.
- Produces `charts.fir_outlines(geojson, upper: bool)` (outline-only Choroplethmap, FIR vs UIR toggle), `charts.route_network(frame)` (one Scattermap trace, segments separated by `None`, thin accent lines).
- Content: lead (three small files describe the airspace for the month's AIRAC cycle; they let you draw what the flight files reference) + `ui.term("airac", "AIRAC cycle")` → **FIR**: `dataset_intro("fir")`, `st.segmented_control` "Lower (FIR) | Upper (UIR)" → `fir_outlines`; `ui.preview("fir", sample_fir)`; tip: "join `fir_id` in the crossings to `airspace_id` here", with a 3-line SQL example in `st.code`. → **Route**: `dataset_intro("route")`, `route_network` of `route_lines`, numbers from `route_counts`, preview. → **AIRAC**: `dataset_intro("airac")`, `ui.table` of `airac`, `st.warning` if no cycle row covers the month (true for Sept 2025: the file lists 2408/2409). → `back_next`.

- [ ] **Step 1: Write failing test** `test_reference_renders(built_cache)`: no exception, ≥ 2 charts, warning present for the fixture's AIRAC mismatch. **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: Reference data step`.

### Task 11: Build the real cache, check in the browser, README

**Files:**
- Create: `README.md` (replace stub)

- [ ] **Step 1: Build** `uv run scripts/build_cache.py --month 202509`. Expected: one line per answer, total < 10 min, `cache/manifest.json` present, `du -sh cache` < 100 MB.
- [ ] **Step 2: Run** `uv run streamlit run streamlit_app.py --server.headless true` and open each of the five steps (use the `run` skill to screenshot). Check: no exception, all charts populated, maps centred on Europe, help tooltips show on preview column headers, popovers open.
- [ ] **Step 3: Timing check**: each step renders in < 3 s after first load.
- [ ] **Step 4: README**: what it is (2 lines), run it (`uv run streamlit run streamlit_app.py`, cache is committed), rebuild the cache (download one month with adrr-download, `scripts/build_cache.py`), what is shipped (aggregates and small samples, no raw files), the five steps.
- [ ] **Step 5a: Commit the cache** (`git add cache/`) after checking `du -sh cache` < 50 MB.
- [ ] **Step 5: Run** `uv run pytest -v` → all PASS. **Commit** `docs: README and run instructions`.
