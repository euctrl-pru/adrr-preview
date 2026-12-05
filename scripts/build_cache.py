"""Build the explorer's cache from one month of ADRR files.

    uv run scripts/build_cache.py                 # month 202509 from ../adrr-download/data
    uv run scripts/build_cache.py --month 202506  # another month

The new cache is built next to the old one and swapped in only when complete,
so a failed build leaves the committed cache as it was.
"""

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from adrr_explorer import build, config, files  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=config.DATA_DIR)
    parser.add_argument("--month", default=config.MONTH)
    parser.add_argument("--cache-dir", type=Path, default=config.CACHE_DIR)
    parser.add_argument("--staging", type=Path, default=build.default_staging(),
                        help="where the CSVs are staged as parquet (default .staging/)")
    args = parser.parse_args()
    try:
        files.month_files(args.data_dir, args.month)
    except FileNotFoundError as e:
        sys.exit(f"{e}\nDownload the month with adrr-download first; the cache is unchanged.")

    new = args.cache_dir.with_name(args.cache_dir.name + ".new")
    if new.exists():
        shutil.rmtree(new)
    m = build.build(args.data_dir, args.month, new, args.staging)
    if args.cache_dir.exists():
        shutil.rmtree(args.cache_dir)
    new.rename(args.cache_dir)
    print(f"\n{len(m['answers'])} answers saved in {args.cache_dir}")


if __name__ == "__main__":
    main()
