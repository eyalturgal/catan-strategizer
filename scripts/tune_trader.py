"""Tune the Trader's dials by playing games and keeping what wins (Phase 4).

Backs the tuning entry in docs/FINDINGS.md. Run from the project folder:

    .venv\\Scripts\\python scripts/tune_trader.py

How it learns (design: docs/superpowers/specs/2026-12-11-phase4-trading-design.md, 5.4):
- Start from the starting dials. Try one dial at a time, each of its values
  in GRID.
- A candidate plays the first color against three Traders with the current
  best dials. The baseline is four Traders with the current best dials, on
  the same game numbers: same boards, same seating, same dice. Comparing
  the first color's wins game by game (a paired comparison) cancels most
  of the luck.
- A value is kept only if it wins more and its 95% range excludes "no
  difference". Of the kept values for a dial, the best one becomes the new
  current best.
- Round 1 uses 500 games (game numbers 100000 on), round 2 uses 1,000.
- Held-out check: the final dials against the starting dials on 2,000
  fresh games (200000 on), never used for tuning. If the gain shrinks
  there, the tuning overfitted: it learned the tuning games, not Catan.

Bank-and-harbor trades are on as usual; the table is "open" throughout.
Results go to data/tuning/<date and time>.json. Caveat, always: this is
what wins among these bots.
Options: --games 500,1000 (per round), --rounds 2, --only <dial>,
--held-out 2000, --workers N, --root PATH (another data folder, for tests).
"""

import argparse
import json
import os
import time
from dataclasses import asdict, replace
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from catan.board.generate import generate_board
from catan.data.store import DATA_ROOT
from catan.sim.runner import COLORS, ensure_hash_seed, run_game
from catan.sim.trader import Dials, parse_bot
from catan.stats import paired_diff

GAME_SEED_OFFSET = 1_000_000
TUNING_FIRST, HELD_OUT_FIRST = 100_000, 200_000
GRID = {
    "caution": [0, 0.5, 1, 2],
    "push": [0, 0.5, 1],
    "desperation": [0, 0.5, 1],
    "min_value": [1, 2, 5],
    "max_offers": [1, 2, 3],
    "team_up": [0, 0.5, 1],
}


def keep_change(diffs: list[int]) -> bool:
    """Keep a candidate only if it beats the current best beyond luck (95% range above 0)."""
    _, lo, _ = paired_diff(diffs, [0] * len(diffs))
    return lo > 0


def one_game(task) -> int:
    """1 if the first color won game n, else 0."""
    n, first, rest = task
    bots = [parse_bot(first)] + [parse_bot(rest)] * 3
    game = run_game(generate_board(n), bots, GAME_SEED_OFFSET + n)
    return int(game.winning_color() == COLORS[0])


def play(pool, first: str, rest: str, games: range) -> list[int]:
    return list(pool.imap(one_game, [(n, first, rest) for n in games], chunksize=4))


def pct(x: float) -> str:
    return f"{100 * x:+.1f} points"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--games", default="500,1000")
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--only", choices=list(GRID), default=None)
    parser.add_argument("--held-out", type=int, default=2000)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    sizes = [int(x) for x in args.games.split(",")]
    dials_to_tune = [args.only] if args.only else list(GRID)

    start = Dials()
    best = start
    candidates = []
    clock = time.perf_counter()
    with Pool(args.workers) as pool:
        for r in range(args.rounds):
            games = range(TUNING_FIRST, TUNING_FIRST + sizes[min(r, len(sizes) - 1)])
            print(f"round {r + 1}: {len(games)} games per candidate", flush=True)
            baseline = play(pool, best.name(), best.name(), games)
            for dial in dials_to_tune:
                kept = []
                for value in GRID[dial]:
                    if getattr(best, dial) == value:
                        continue
                    candidate = replace(best, **{dial: value})
                    wins = play(pool, candidate.name(), best.name(), games)
                    diffs = [a - b for a, b in zip(wins, baseline)]
                    mean, lo, hi = paired_diff(diffs, [0] * len(diffs))
                    keep = keep_change(diffs)
                    candidates.append({
                        "round": r + 1, "dial": dial, "value": value, "games": len(games),
                        "best_before": best.name(), "candidate": candidate.name(),
                        "candidate_win_rate": sum(wins) / len(wins), "best_win_rate": sum(baseline) / len(baseline),
                        "paired_mean": mean, "low": lo, "high": hi, "kept": keep,
                    })
                    print(f"   {dial}={value}: {pct(mean)} (range {pct(lo)} to {pct(hi)})"
                          f"{'  kept' if keep else ''}   [{time.perf_counter() - clock:.0f} s]", flush=True)
                    if keep:
                        kept.append((mean, candidate))
                if kept:
                    best = max(kept, key=lambda k: k[0])[1]
                    print(f"   new best: {best.name()}", flush=True)
                    baseline = play(pool, best.name(), best.name(), games)

        held = range(HELD_OUT_FIRST, HELD_OUT_FIRST + args.held_out)
        final_wins = play(pool, best.name(), start.name(), held)
        start_wins = play(pool, start.name(), start.name(), held)
        mean, lo, hi = paired_diff(final_wins, start_wins)

    result = {
        "start": start.name(), "final": best.name(), "final_dials": asdict(best),
        "candidates": candidates,
        "held_out": {"games": len(held), "first_game": HELD_OUT_FIRST, "paired_mean": mean, "low": lo, "high": hi,
                     "final_win_rate": sum(final_wins) / len(held), "start_win_rate": sum(start_wins) / len(held)},
        "seconds": time.perf_counter() - clock,
    }
    folder = Path(args.root or DATA_ROOT) / "tuning"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{datetime.now():%Y-%m-%d_%H%M%S}.json"
    path.write_text(json.dumps(result, indent=1))
    print(f"\nfinal dials: {best.name()}")
    print(f"held-out check ({len(held)} fresh games, final vs starting dials in the same seat): "
          f"{pct(mean)} (range {pct(lo)} to {pct(hi)})")
    print(f"saved {path}")


if __name__ == "__main__":
    ensure_hash_seed()
    main()
