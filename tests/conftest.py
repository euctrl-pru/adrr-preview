"""A synthetic month of ADRR files in the exact raw format, for every test."""

import gzip
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

M = "202509"
SPAN = "20250901_20250930"


def write(path: Path, header, rows):
    with gzip.open(path, "wt") as f:
        f.write(",".join(f'"{h}"' for h in header) + "\n")
        for r in rows:
            f.write(",".join(f'"{v}"' for v in r) + "\n")


FLIGHTS_HEADER = ["ECTRL ID", "ADEP", "ADEP Latitude", "ADEP Longitude", "ADES",
                  "ADES Latitude", "ADES Longitude", "FILED OFF BLOCK TIME",
                  "FILED ARRIVAL TIME", "ACTUAL OFF BLOCK TIME",
                  "ACTUAL ARRIVAL TIME", "AC Type", "AC Operator",
                  "AC Registration", "ICAO Flight Type",
                  "STATFOR Market Segment", "Requested FL",
                  "Actual Distance Flown (nm)"]
FLIGHTS = [
    [1, "EHAM", 52.30806, 4.76417, "LEMD", 40.47222, -3.56083,
     "01-09-2025 08:00:00", "01-09-2025 10:20:00", "01-09-2025 08:12:00",
     "01-09-2025 10:35:00", "B738", "KLM", "PHBXA", "S", "Mainline", 370, 800],
    [2, "EDDF", 50.03333, 8.57056, "EGLL", 51.4775, -0.46139,
     "02-09-2025 14:00:00", "02-09-2025 15:30:00", "02-09-2025 13:58:00",
     "02-09-2025 15:25:00", "A20N", "EZY", "GUZHA", "S", "Lowcost", 350, 360],
    [3, "ZZZZ", 0, 0, "LFPG", 49.00972, 2.54778,
     "03-09-2025 06:00:00", "03-09-2025 06:40:00", "03-09-2025 06:05:00",
     "03-09-2025 06:50:00", "S92", "ZZZ", "", "N", "Other Types", "", 60],
]

POINTS_HEADER = ["ECTRL ID", "Sequence Number", "Time Over", "Flight Level",
                 "Latitude", "Longitude"]


def points(kind):
    shift = 0.0 if kind == "Filed" else 0.2
    rows = []
    track = {
        1: [(52.31, 4.76), (50.0, 3.0), (46.0, 0.5), (42.0, -2.0), (40.47, -3.56)],
        2: [(50.03, 8.57), (50.8, 5.0), (51.2, 2.0), (51.48, -0.46)],
        3: [(49.5, 2.0), (49.01, 2.55)],
    }
    fls = {1: [0, 200, 370, 200, 0], 2: [0, 350, 300, 0], 3: [20, 0]}
    for fid, pts in track.items():
        for seq, ((lat, lon), fl) in enumerate(zip(pts, fls[fid])):
            mid = 0 < seq < len(pts) - 1
            rows.append([fid, seq, f"0{fid}-09-2025 {8 + seq:02d}:00:00", fl,
                         lat + (shift if mid else 0), lon])
    return rows


CROSS_FIR_HEADER = ["ECTRL ID", "Sequence Number", "FIR ID", "Entry Time", "Exit Time"]
CROSS_AUA_HEADER = ["ECTRL ID", "Sequence Number", "AUA ID", "Entry Time", "Exit Time"]


def firs(kind):
    seqs = {1: ["EHAAFIR", "EBURUIR", "LFFFUIR", "LECMUIR"],
            2: ["EDGGFIR", "EBURUIR", "EGTTFIR"],
            3: ["LFFFFIR"]}
    if kind == "Filed":
        seqs[2] = ["EDGGFIR", "EHAAFIR", "EGTTFIR"]
    rows = []
    for fid, ids in seqs.items():
        names = ["TAXI_OUT", *ids, "TAXI_IN"]
        for seq, name in enumerate(names):
            rows.append([fid, seq, name, f"0{fid}-09-2025 08:{seq * 5:02d}:00",
                         f"0{fid}-09-2025 08:{seq * 5 + 5:02d}:00"])
    return rows


def auas(kind):
    seqs = {1: ["EHAACTA", "LFFFCTA", "LECMCTA"], 2: ["EDUUUTA", "EGTTCTA"],
            3: ["ATC_UNK"]}
    rows = []
    for fid, ids in seqs.items():
        for seq, name in enumerate(ids, start=1):
            rows.append([fid, seq, name, f"0{fid}-09-2025 09:{seq * 5:02d}:00",
                         f"0{fid}-09-2025 09:{seq * 5 + 5:02d}:00"])
    return rows


FIR_HEADER = ["Airspace ID", "Min Flight Level", "Max Flight Level",
              "Sequence Number", "Latitude", "Longitude"]


def fir_rows():
    polys = {
        "EHAAFIR": (0, 245, [(51.0, 3.0), (53.5, 3.0), (53.5, 7.0), (51.0, 7.0)]),
        "LFFFUIR": (195, 999, [(46.0, -2.0), (50.0, -2.0), (50.0, 4.0), (46.0, 4.0)]),
        "AGGGFIR": (0, 999, [(-4.8, 159.0), (-6.5, 156.0), (-10.0, -170.0)]),
    }
    rows = []
    for name, (lo, hi, pts) in polys.items():
        for seq, (lat, lon) in enumerate(pts, start=1):
            rows.append([name, lo, hi, seq, lat, lon])
    return rows


ROUTE_HEADER = ["Route ID", "Sequence Number", "Latitude", "Longitude"]
ROUTES = [["UL851", 1, 50.0, 2.0], ["UL851", 2, 48.0, 1.0], ["UL851", 3, 45.0, 0.0],
          ["A1", 1, 30.0, 120.0], ["A1", 2, 31.0, 121.0]]


@pytest.fixture
def month_dir(tmp_path) -> Path:
    d = tmp_path / "data" / M
    d.mkdir(parents=True)
    write(d / f"Flights_{SPAN}.csv.gz", FLIGHTS_HEADER, FLIGHTS)
    for kind in ("Filed", "Actual"):
        write(d / f"Flight_Points_{kind}_{SPAN}.csv.gz", POINTS_HEADER, points(kind))
        write(d / f"Flight_FIRs_{kind}_{SPAN}.csv.gz", CROSS_FIR_HEADER, firs(kind))
        write(d / f"Flight_AUAs_{kind}_{SPAN}.csv.gz", CROSS_AUA_HEADER, auas(kind))
    write(d / "FIR_2508.csv.gz", FIR_HEADER, fir_rows()[:3])
    write(d / "FIR_2509.csv.gz", FIR_HEADER, fir_rows())
    write(d / "Route_2509.csv.gz", ROUTE_HEADER, ROUTES)
    write(d / "AIRAC_2509.csv.gz", ["External ID", "Date From", "Date To"],
          [[2408, "08-AUG-24", "04-SEP-24"], [2409, "05-SEP-24", "02-OCT-24"]])
    return d


@pytest.fixture
def con(month_dir):
    from adrr_explorer import files
    return files.connect(files.month_files(month_dir.parent, M))


@pytest.fixture
def built_cache(month_dir, tmp_path, monkeypatch):
    """A cache built from the synthetic month, which the app then reads."""
    from adrr_explorer import build, config
    root = tmp_path / "cache"
    build.build(month_dir.parent, M, root)
    monkeypatch.setattr(config, "CACHE_DIR", root)
    monkeypatch.setattr(config, "STATIC_DIR", tmp_path / "static")
    import streamlit as st
    st.cache_data.clear()
    return root


def run_step(step: str):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "tests" / "step_app.py"), default_timeout=30)
    at.query_params["step"] = step
    return at.run()
