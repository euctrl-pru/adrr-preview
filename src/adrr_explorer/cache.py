"""Saved answers: one parquet file and its SQL per answer, plus a manifest."""

import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from adrr_explorer.data import Result

MANIFEST = "manifest.json"


class Missing(Exception):
    """An answer that was not saved."""


def _file(name: str) -> str:
    return name.replace("/", "__")


def save(root: Path, name: str, result: Result) -> str:
    root.mkdir(parents=True, exist_ok=True)
    stem = _file(name)
    result.frame.to_parquet(root / f"{stem}.parquet", index=False)
    (root / f"{stem}.sql").write_text(result.sql)
    return f"{stem}.parquet"


def load(root: Path, name: str) -> Result:
    stem = Path(root) / _file(name)
    try:
        return Result(pd.read_parquet(f"{stem}.parquet"), Path(f"{stem}.sql").read_text())
    except FileNotFoundError as e:
        raise Missing(name) from e


def save_json(root: Path, name: str, obj: Any) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"{_file(name)}.json").write_text(json.dumps(obj, separators=(",", ":")))


def load_json(root: Path, name: str) -> Any:
    try:
        return json.loads((Path(root) / f"{_file(name)}.json").read_text())
    except FileNotFoundError as e:
        raise Missing(name) from e


def exists(root: Path) -> bool:
    return (Path(root) / MANIFEST).exists()


def manifest(root: Path) -> Dict[str, Any]:
    return json.loads((Path(root) / MANIFEST).read_text())


def write_manifest(root: Path, content: Dict[str, Any]) -> None:
    (root / MANIFEST).write_text(json.dumps(content, indent=1, default=str))
