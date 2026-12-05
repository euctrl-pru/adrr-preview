"""ADRR Explorer: a guided tour of the EUROCONTROL Aviation Data Repository for Research (ADRR).

Run with `uv run streamlit run streamlit_app.py`. It serves the answers saved in
`cache/` by `scripts/build_cache.py` and reads nothing else; see README.md.
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import streamlit as st  # noqa: E402

from adrr_explorer import cache, config, style, ui  # noqa: E402

st.set_page_config(page_title="ADRR Explorer", page_icon=str(ui.MARK), layout="wide",
                   initial_sidebar_state="collapsed")

if not cache.exists(config.CACHE_DIR):
    st.markdown(style.page_css(), unsafe_allow_html=True)
    ui.logo()
    st.title("ADRR Explorer")
    st.info("Explorer shows answers saved from one month of ADRR files, and none "
            f"are saved in `{config.CACHE_DIR.name}/`. Build them from a downloaded "
            "month:\n\n```\nuv run scripts/build_cache.py\n```\n\nSee the README.")
    st.stop()

pages = []
for number, (key, title, _) in enumerate(ui.STEPS, start=1):
    try:
        module = importlib.import_module(f"adrr_explorer.steps.{key}")
    except ModuleNotFoundError:
        continue
    page = st.Page(module.render, title=f"{number} {title}", url_path=key,
                   default=(key == "start"))
    ui.PAGES[key] = page
    pages.append(page)

st.navigation(pages, position="top").run()
