"""Test-only: render one step, named by the `step` query parameter."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st  # noqa: E402

importlib.import_module(f"adrr_explorer.steps.{st.query_params['step']}").render()
