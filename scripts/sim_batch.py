"""Play a batch of games on random Colonist-style boards, record them, and build their tables.

Backs the simulated findings in docs/FINDINGS.md (from 2026-12-08). Run from the
project folder, for example:

    .venv\\Scripts\\python scripts/sim_batch.py F_0_4000 0 4000 F F F F

Arguments: the batch name (letters, digits, _ and -), the first game number,
the number of games, then 4 bots: Catanatron codes (F, AB ...; see
scripts/bot_benchmark.py) or Traders: T, or T(caution=0.5,table=human,...)
with any of the dials in src/catan/sim/trader.py (quote it in PowerShell).
Options: --workers N (default: all CPU cores), --part-size N (games per saved
part, default 250), --overwrite (replace an existing batch of that name),
--root PATH (another data folder; used by the tests).

Game n is fully fixed by n, so any batch can be replayed exactly:
- board: generate_board(n) from src/catan/board/generate.py, the way Colonist
  builds boards (official spiral from a random corner and direction)
- game seed: 1,000,000 + n (Catanatron's seating, steals, card deck, and our
  dice). Kept apart from the board seed so the board and the seating can't be
  accidentally linked

Saves every move, card change and turn under data/raw/sim/<batch>/, then
builds the summary tables (players, boards, games) under data/processed/<batch>/
and checks that everything adds up (src/catan/data/checks.py). Load them with
`from catan.data import load`. Tables: docs/DATA_SCHEMA.md.
"""

import argparse
import os
import time
from multiprocessing import Pool
from pathlib import Path

from catan.board.generate import generate_board
from catan.data.build import build_batch
from catan.data.store import save_part, start_batch, to_frames
from catan.sim.recorder import record_game
from catan.sim.runner import ensure_hash_seed
from catan.sim.trader import parse_bot

GAME_SEED_OFFSET = 1_000_000


def one_game(task):
    n, specs, batch = task
    bots = [parse_bot(spec) for spec in specs]  # specs travel as text; bots are built here
    return record_game(generate_board(n), bots, GAME_SEED_OFFSET + n, f"gen:{n}", batch).tables


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batch")
    parser.add_argument("first", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("bots", nargs=4)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--part-size", type=int, default=250)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()

    try:
        start_batch(args.batch, overwrite=args.overwrite, root=args.root)
    except (FileExistsError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    tasks = [(n, tuple(args.bots), args.batch) for n in range(args.first, args.first + args.count)]
    start = time.perf_counter()
    part, done = [], 0
    with Pool(args.workers) as pool:
        for tables in pool.imap(one_game, tasks, chunksize=4):  # in game order
            part.append(tables)
            done += 1
            if len(part) == args.part_size or done == len(tasks):
                save_part(args.batch, (done - 1) // args.part_size, to_frames(part), root=args.root)
                part = []
            if done % 500 == 0 or done == len(tasks):
                print(f"{done} of {len(tasks)} games, {time.perf_counter() - start:.0f} s", flush=True)

    summaries = build_batch(args.batch, root=args.root)
    rows = ", ".join(f"{len(df)} {name}" for name, df in summaries.items())
    print(f"batch {args.batch}: {rows} rows, all checks passed, {time.perf_counter() - start:.0f} s in all")


if __name__ == "__main__":
    ensure_hash_seed()  # every game repeats exactly from its number
    main()
