"""Run every answer over one month of raw files and save it in the cache."""

import datetime as dt
import time
from pathlib import Path
from typing import Any, Dict, Optional

from adrr_explorer import cache, config, data, files


def build(data_dir: Path, month: str, cache_dir: Path,
          staging: Optional[Path] = None) -> Dict[str, Any]:
    paths = files.month_files(Path(data_dir), month)
    con = files.connect(paths, staging)
    answers: Dict[str, Dict[str, str]] = {}

    def keep(name: str, result: data.Result) -> None:
        answers[name] = {"file": cache.save(cache_dir, name, result), "sql": result.sql}

    for name, fn in data.ANSWERS.items():
        start = time.time()
        result = fn(con)
        if name == "dataset_sizes":
            result.frame["file_mb"] = [
                round(paths[k].stat().st_size / 1e6, 2) for k in result.frame["dataset"]]
        keep(name, result)
        print(f"{name:28s} {len(result.frame):>7,} rows  {time.time() - start:6.1f} s", flush=True)

    for ectrl_id in cache.load(cache_dir, "example_flights").frame["ectrl_id"]:
        for key, result in data.per_flight(con, int(ectrl_id)).items():
            keep(f"flight/{int(ectrl_id)}/{key}", result)
        print(f"flight {ectrl_id} saved", flush=True)

    for name, fn in data.JSON_ANSWERS.items():
        cache.save_json(cache_dir, name, fn(con))
        answers[name] = {"file": f"{name}.json", "sql": ""}

    manifest = {
        "month": month,
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "fir_cycle": paths["fir"].name[4:8],
        "route_cycle": paths["route"].name[6:10],
        "files": {k: p.name for k, p in paths.items()},
        "views": dict(files.VIEW_SQL),
        "answers": answers,
    }
    cache.write_manifest(cache_dir, manifest)
    return manifest


def default_staging() -> Path:
    return config.REPO / ".staging"
