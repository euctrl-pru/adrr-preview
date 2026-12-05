"""The pieces every step is built from, as in opdi-explorer."""

import datetime as dt
import html
from pathlib import Path
from typing import Dict, Optional

import streamlit as st

from adrr_explorer import cache, columns, config, data, style

#: The steps, in order: (key, title, one line on what it holds).
STEPS = [
    ("start", "Start", "Ten files, one key"),
    ("flights", "Flights", "One row per flight"),
    ("trajectories", "Trajectories", "Filed and flown 4D profiles"),
    ("airspaces", "Airspace crossings", "FIRs and ATC sectors entered"),
    ("reference", "Reference data", "FIR boundaries, routes, AIRAC"),
]
PAGES: Dict[str, object] = {}

#: The logo files, drawn by scripts/make_logo.py: the EUROCONTROL | ADRR lockup for
#: the top bar, the round ADRR badge for the browser tab.
ASSETS = Path(__file__).resolve().parent / "assets"
LOGO = ASSETS / "adrr-lockup-small-light.png"
MARK = ASSETS / "adrr-mark.png"


def logo() -> None:
    """The lockup at the left of the step menu. The app is set to the light theme,
    so the light version is the one that stands out."""
    st.logo(str(LOGO), size="large")


SOURCE = ("Source: EUROCONTROL Aviation Data Repository for Research (ADRR). "
          "Aggregates and small samples of one month; the full archive is "
          "available to researchers from EUROCONTROL.")


@st.cache_data(show_spinner=False)
def _load(root: str, name: str) -> data.Result:
    return cache.load(Path(root), name)


@st.cache_data(show_spinner=False)
def _load_json(root: str, name: str):
    return cache.load_json(Path(root), name)


def _missing(name: str) -> None:
    st.error(f"This answer was not saved when the cache was built: `{name}`. "
             "Rebuild it with `uv run scripts/build_cache.py`.")
    st.stop()


def ask(name: str) -> data.Result:
    """The saved answer called *name*; stops the page if it was not saved."""
    try:
        return _load(str(config.CACHE_DIR), name)
    except cache.Missing:
        _missing(name)


def ask_json(name: str):
    try:
        return _load_json(str(config.CACHE_DIR), name)
    except cache.Missing:
        _missing(name)


def manifest() -> dict:
    return cache.manifest(config.CACHE_DIR)


def month_label() -> str:
    """The month the cache was built from, e.g. 'September 2025'."""
    return f"{dt.datetime.strptime(manifest()['month'], '%Y%m'):%B %Y}"


def banner_html(key: str, lead: str) -> str:
    """The step's banner: the tour's progress line, the step number, title and lead.

    Each dot links to its step's page (the start page is the site root). The links
    reload the page, so they carry presenter mode along when it is on.
    """
    suffix = "?present" if presenting() else ""
    keys = [k for k, _, _ in STEPS]
    index = keys.index(key)
    parts = []
    for i, (k, title, _) in enumerate(STEPS):
        state = "done" if i < index else "on" if i == index else "todo"
        # Relative links: on Streamlit Cloud the app runs under /~/+/, and a
        # link from the domain's root would open the hosting page in the app.
        href = ("./" if k == "start" else k) + suffix
        if i:
            parts.append(f"<b class='ex-line{' done' if i <= index else ''}'></b>")
        parts.append(f"<a class='ex-dot {state}' href='{href}' target='_self'>"
                     f"<i></i>{html.escape(title)}</a>")
    return (f"<div class='ex-banner'><div class='ex-progress'>{''.join(parts)}</div>"
            f"<div class='ex-kicker'>Step {index + 1} of {len(STEPS)} · {month_label()}</div>"
            f"<h1>{html.escape(STEPS[index][1])}</h1><p>{lead}</p></div>")


def header(key: str, lead: str) -> None:
    """The step's banner, then the presenter-mode switch at the right."""
    st.markdown(style.page_css(), unsafe_allow_html=True)
    logo()
    st.markdown(banner_html(key, lead), unsafe_allow_html=True)
    _, present = st.columns([6, 1.4])
    st.session_state["present"] = present.toggle(
        "Presenter mode", value=presenting(), key=f"present_{key}",
        help="Hides the queries under the charts, for presenting. "
             "Also on with ?present in the address.")


def numbers(values: Dict[str, str]) -> None:
    """A row of big numbers with small labels."""
    boxes = "".join(
        f"<div class='ex-numbox'><div class='ex-num'>{value}</div>"
        f"<div class='ex-numlabel'>{label}</div></div>"
        for label, value in values.items())
    st.markdown(f"<div class='ex-nums'>{boxes}</div>", unsafe_allow_html=True)


def table(rows, headers, classes=None) -> None:
    """A small table whose text wraps: for tables that are read, not sorted."""
    classes = classes or [""] * len(headers)
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td class='{c}'>{html.escape(str(cell))}</td>"
                         for cell, c in zip(row, classes)) + "</tr>"
        for row in rows)
    st.markdown(f"<table class='ex-table'><thead><tr>{head}</tr></thead>"
                f"<tbody>{body}</tbody></table>", unsafe_allow_html=True)


def chart(fig, result: Optional[data.Result], key: str, note: Optional[str] = None) -> None:
    """A figure, an optional line on how to read it, and its query."""
    st.plotly_chart(fig, key=key)
    if note:
        st.caption(note)
    if result is not None:
        query(result)


def static_frame_html(path: str) -> str:
    """A page that sends its frame on to *path*, a file in Streamlit's static
    folder given relative to the app ("app/static/x.html").

    Streamlit's iframe takes a URL only from the domain's root ("/app/..."),
    but on Streamlit Cloud the app runs under /~/+/, and the root shows the
    hosting page instead. This page is embedded as HTML: its relative URL
    resolves against the app's own address, wherever the app is served.
    """
    import json
    target = json.dumps(path)
    return ("<!doctype html><html><head><meta charset='utf-8'><script>"
            f"location.replace(new URL({target}, document.baseURI).href);"
            "</script></head><body style='margin:0;background:#0b0d1a'></body></html>")


def static_frame(path: str, height: int) -> None:
    """Show a page from Streamlit's static folder in a frame on the page."""
    st.iframe(static_frame_html(path), height=height)


def presenting() -> bool:
    """Whether presenter mode is on: queries are hidden."""
    return bool(st.session_state.get("present", "present" in st.query_params))


def query(result: data.Result, label: str = "Show the query") -> None:
    """The SQL behind an answer; hidden in presenter mode."""
    if presenting():
        return
    with st.expander(label):
        st.code(result.sql, language="sql")
        st.caption("DuckDB SQL over views of the month's CSV files, with the "
                   "columns renamed to snake_case. The view definitions are on "
                   "the Start step.")


def question(text: str, answer: Optional[str] = None) -> None:
    st.markdown(f"<div class='ex-q'>{text}</div>", unsafe_allow_html=True)
    if answer:
        st.markdown(answer)


def term(key: str, label: str) -> None:
    """A small button that opens a short explanation of a term."""
    with st.popover(f"ⓘ {label}"):
        st.markdown(columns.TERMS[key])


def tag(text: str, colour: str) -> str:
    return f"<span class='ex-tag' style='background:{colour}'>{html.escape(text)}</span>"


def column_config(key: str) -> dict:
    """Streamlit column settings for a preview: the raw name and a help popup each."""
    config_ = {}
    for c in columns.DATASETS[key].columns:
        common = dict(label=c.raw, help=c.help + (f" Unit: {c.unit}." if c.unit else ""))
        if c.type == "timestamp":
            config_[c.name] = st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm:ss", **common)
        elif c.type == "date":
            config_[c.name] = st.column_config.DateColumn(format="YYYY-MM-DD", **common)
        elif c.type == "double":
            config_[c.name] = st.column_config.NumberColumn(format="%.4f", **common)
        elif c.type == "integer":
            config_[c.name] = st.column_config.NumberColumn(format="%d", **common)
        else:
            config_[c.name] = st.column_config.TextColumn(**common)
    return config_


def preview(key: str, result: data.Result, height: int = 320) -> None:
    """A sample of a dataset, every column with its help popup, and its query."""
    st.dataframe(result.frame, hide_index=True, width="stretch", height=height,
                 column_config=column_config(key))
    st.caption("Hover a column name for what it holds. Click it to sort.")
    query(result, "Show the query for this sample")


def dataset_intro(key: str) -> None:
    """A card on what one file holds, with its columns in an expander."""
    d = columns.DATASETS[key]
    st.markdown(
        f"<div class='ex-card'><h4>{html.escape(d.title)}</h4>"
        f"<p><b>One row is {html.escape(d.grain)}.</b> {html.escape(d.summary)}</p>"
        f"<div class='file'>{html.escape(d.file_pattern)}</div></div>",
        unsafe_allow_html=True)
    with st.expander(f"The {len(d.columns)} columns of {d.title}"):
        table([(c.raw, c.unit, c.help) for c in d.columns],
              ["column", "unit", "what it holds"], ["k", "k", ""])


def back_next(key: str) -> None:
    """Back and Next at the foot of a step, and the source line."""
    keys = [k for k, _, _ in STEPS]
    i = keys.index(key)
    st.divider()
    left, _, right = st.columns([2, 3, 2])
    if i > 0 and keys[i - 1] in PAGES:
        left.page_link(PAGES[keys[i - 1]], label=f"← {i}. {STEPS[i - 1][1]}")
    if i + 1 < len(keys) and keys[i + 1] in PAGES:
        right.page_link(PAGES[keys[i + 1]], label=f"{i + 2}. {STEPS[i + 1][1]} →")
    st.caption(SOURCE)


def number(value, digits: int = 0) -> str:
    """A count as people write it."""
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "–"


def flight_card(f) -> None:
    """One row of the Flights file, as a card."""
    def t(v):
        return "–" if v is None or str(v) == "NaT" else f"{v:%d %b %H:%M}"
    st.markdown(
        f"<div class='ex-flight'><div class='route'>{html.escape(str(f['adep']))} → "
        f"{html.escape(str(f['ades']))}</div>"
        f"<div class='sub'>{html.escape(str(f['ac_type']))} operated by "
        f"{html.escape(str(f['ac_operator']))} · {html.escape(str(f['market_segment']))} · "
        f"<code>ECTRL ID</code> {int(f['ectrl_id'])} · {int(f['distance_nm']):,} NM flown</div>"
        f"<div class='sub'>Off block: filed <b>{t(f['fobt'])}</b>, actual <b>{t(f['aobt'])}</b> · "
        f"Arrival: filed <b>{t(f['filed_arr'])}</b>, actual <b>{t(f['actual_arr'])}</b> (UTC)</div></div>",
        unsafe_allow_html=True)


def example_flight_picker(key: str):
    """The example flights, one per market segment; the choice is shared by all steps."""
    flights = ask("example_flights").frame
    labels = list(flights["label"])
    current = st.session_state.get("flight")
    choice = st.selectbox(
        "Flight", labels, index=labels.index(current) if current in labels else 0,
        key=f"flight_{key}",
        help="Six flights, one per market segment, each the one that crossed the "
             "most FIRs within Europe.")
    st.session_state["flight"] = choice
    return flights[flights["label"] == choice].iloc[0]


def missing_half(frame, what: str):
    """A note when a flight's filed or flown rows are absent, else None."""
    kinds = set(frame["kind"])
    if not kinds:
        return f"No {what} for this flight in either file."
    if kinds == {"actual"}:
        return f"No filed {what} for this flight: only the flown ones are drawn."
    if kinds == {"filed"}:
        return f"No flown {what} for this flight: only the filed ones are drawn."
    return None
