"""Play a batch of games on random Colonist-style boards and save them.

Backs the Phase 2 simulation findings in docs/FINDINGS.md (2026-12-08 on).
Run from the project folder, for example:

    .venv\\Scripts\\python scripts/sim_batch.py data/sim/batch_F.parquet 0 4000 F F F F

Arguments: output file (Parquet), first game number, number of games, then
4 bot codes (see scripts/bot_benchmark.py). Option --workers N (default: all
CPU cores).

Game n is fully fixed by n, so any batch can be replayed exactly:
- board: generate_board(n) from src/catan/board/generate.py, the way Colonist
  builds boards (official spiral from a random corner and direction)
- game seed: 1,000,000 + n (Catanatron's seating, steals, card deck, and our
  dice). Kept apart from the board seed so the board and the seating can't be
  accidentally linked
Output: one row per player (columns in src/catan/sim/runner.py), sorted by game.
"""

import argparse
import os
import time
from multiprocessing import Pool

from catan.board.generate import generate_board
from catan.sim.runner import ensure_hash_seed, play_game, save_rows

GAME_SEED_OFFSET = 1_000_000


def one_game(task):
    n, bots = task
    return play_game(generate_board(n), bots, seed=GAME_SEED_OFFSET + n, board_id=f"gen:{n}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output")
    parser.add_argument("first", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("bots", nargs=4)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()

    tasks = [(n, tuple(args.bots)) for n in range(args.first, args.first + args.count)]
    rows = []
    start = time.perf_counter()
    with Pool(args.workers) as pool:
        for i, game_rows in enumerate(pool.imap_unordered(one_game, tasks, chunksize=4), 1):
            rows += game_rows
            if i % 500 == 0 or i == len(tasks):
                print(f"{i} of {len(tasks)} games, {time.perf_counter() - start:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["game_seed"], r["seat"]))
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    save_rows(rows, args.output)
    print(f"saved {len(rows)} player rows to {args.output}")


if __name__ == "__main__":
    ensure_hash_seed()  # every game repeats exactly from its number
    main()
