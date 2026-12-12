"""Gate 1: do the bots react to board quality? A controlled test.

Backs the Gate 1 entry in docs/FINDINGS.md (2026-12-08). Run from the project
folder, for example:

    .venv\\Scripts\\python scripts/gate1.py data/sim/gate1_F.parquet 0 1000 F

Arguments: output file (Parquet), first board number, number of boards, bot
for all four players: a Catanatron code (F, AB) or a Trader (T, or
T(table=human,...); quote it in PowerShell). Option --workers N (default: all CPU cores).
Option --summary: only summarize an existing output file.

Each board is played twice, with the same seat and the same dice:
- "strong": red's two setup picks take the most pips still open
- "weak":   red's two setup picks take a below-average inland corner (two
  thirds of the open inland corners are better; rules in src/catan/sim/forced.py)
Everything else (red's roads and later play, the other three players) is the
bot's own play. So the only difference between the two games is red's opening.

Board n: generate_board(n), Colonist-style. Game seed: 2,000,000 + n (the
seat, robber steals, card deck and dice; the same in both versions).

Passes if strong openings win clearly more: the gap is at least 5 points and
its 95% range is above zero.
"""

import argparse
import math
import os
import time
from multiprocessing import Pool

import pandas as pd

from catan.board.generate import generate_board
from catan.sim.forced import MODES, forced_bot
from catan.sim.runner import ensure_hash_seed, play_game, save_rows
from catan.sim.trader import parse_bot
from catan.stats import wilson

GAME_SEED_OFFSET = 2_000_000


def one_board(task):
    n, spec = task
    board = generate_board(n)
    bot = parse_bot(spec)
    rows = []
    for mode in MODES:
        for row in play_game(board, [forced_bot(spec, mode, board), bot, bot, bot],
                             seed=GAME_SEED_OFFSET + n, board_id=f"gen:{n}"):
            rows.append({**row, "version": mode, "forced": row["color"] == "RED"})
    return rows


def pct(x):
    return f"{100 * x:.1f}%"


def summarize(path):
    df = pd.read_parquet(path)
    red = df[df["forced"]].pivot(index="board_id", columns="version", values=["won", "start_pips", "seat"])
    n = len(red)
    strong, weak = red["won"]["strong"].astype(int), red["won"]["weak"].astype(int)
    print(f"{path}: {n} boards, each played twice; bots {sorted(df['bot'].unique())}")
    assert (red["seat"]["strong"] == red["seat"]["weak"]).all(), "seat differs between versions"

    print(f"red's starting pips: strong {red['start_pips']['strong'].mean():.1f}, weak {red['start_pips']['weak'].mean():.1f}")
    for name, wins in (("strong", strong), ("weak", weak)):
        lo, hi = wilson(int(wins.sum()), n)
        print(f"red won with the {name} opening: {pct(wins.mean())} ({pct(lo)} to {pct(hi)})")

    d = strong - weak  # +1: only strong won, -1: only weak won, 0: same result
    gap = d.mean()
    half = 1.96 * d.std(ddof=1) / math.sqrt(n)
    print(f"gap: {100 * gap:+.1f} points (95% range {100 * (gap - half):+.1f} to {100 * (gap + half):+.1f})")
    print(f"boards where only the strong version won: {int((d == 1).sum())}, only the weak: {int((d == -1).sum())}, same: {int((d == 0).sum())}")
    per_seat = red["seat"]["strong"]
    for seat in range(1, 5):
        mask = per_seat == seat
        if mask.any():
            print(f"  seat {seat}: {int(mask.sum())} boards, strong {pct(strong[mask].mean())}, weak {pct(weak[mask].mean())}")
    passed = gap >= 0.05 and gap - half > 0
    print("GATE 1:", "PASSED" if passed else "NOT PASSED", "(needs a gap of at least 5 points with its range above zero)")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output")
    parser.add_argument("first", type=int, nargs="?")
    parser.add_argument("count", type=int, nargs="?")
    parser.add_argument("bot", nargs="?", default="F")
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if not args.summary:
        tasks = [(n, args.bot) for n in range(args.first, args.first + args.count)]
        rows = []
        start = time.perf_counter()
        with Pool(args.workers) as pool:
            for i, board_rows in enumerate(pool.imap_unordered(one_board, tasks, chunksize=2), 1):
                rows += board_rows
                if i % 100 == 0 or i == len(tasks):
                    print(f"{i} of {len(tasks)} boards, {time.perf_counter() - start:.0f} s", flush=True)
        rows.sort(key=lambda r: (r["game_seed"], r["version"], r["seat"]))
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        save_rows(rows, args.output)
    summarize(args.output)


if __name__ == "__main__":
    ensure_hash_seed()  # every game repeats exactly
    main()
