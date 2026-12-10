"""Rebuild a batch's summary tables from its saved move records, without replaying any game.

Run from the project folder, for example:

    .venv\\Scripts\\python scripts/build_tables.py F_0_4000

Use it after adding or changing a summary column (src/catan/data/summaries.py).
It rebuilds players, boards and games under data/processed/<batch>/ and runs
every check (src/catan/data/checks.py). Takes seconds, not the minutes or hours
of playing the games again. Option --root PATH: another data folder (tests).
"""

import argparse
import time
from pathlib import Path

from catan.data.build import build_batch


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batch")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()

    start = time.perf_counter()
    try:
        summaries = build_batch(args.batch, root=args.root)
    except (FileNotFoundError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    rows = ", ".join(f"{len(df)} {name}" for name, df in summaries.items())
    print(f"batch {args.batch}: {rows} rows, all checks passed, {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()
