"""Where the raw month lives and where the cache goes."""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

#: The folder that holds the month folders downloaded by adrr-download.
DATA_DIR = Path(os.environ.get("ADRR_DATA_DIR", REPO.parent / "adrr-download" / "data"))

#: The saved answers the app reads. Committed: aggregates and small samples only.
CACHE_DIR = REPO / "cache"

#: The month the tour shows, as its folder name.
MONTH = "202509"

#: Streamlit serves this folder at /app/static/ (server.enableStaticServing).
STATIC_DIR = REPO / "static"
