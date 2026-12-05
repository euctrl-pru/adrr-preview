"""Build the explorer's cache from one month of ADRR files.

    uv run scripts/build_cache.py                 # month 202509 from ../adrr-download/data
    uv run scripts/build_cache.py --month 202506  # another month
"""

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from adrr_explorer import build, config  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=config.DATA_DIR)
    parser.add_argument("--month", default=config.MONTH)
    parser.add_argument("--cache-dir", type=Path, default=config.CACHE_DIR)
    args = parser.parse_args()
    if args.cache_dir.exists():
        shutil.rmtree(args.cache_dir)
    m = build.build(args.data_dir, args.month, args.cache_dir, build.default_staging())
    print(f"\n{len(m['answers'])} answers saved in {args.cache_dir}")


if __name__ == "__main__":
    main()
