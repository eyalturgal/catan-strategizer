"""Paired test of Trader dial settings on fresh games (Phase 4 follow-up).

Backs the "Re-testing dial settings on fresh games" entry in docs/FINDINGS.md.
Run from the project folder, for example:

    .venv\\Scripts\\python scripts/paired_dials.py 400000 2000 "T(min_value=1)" "T(max_offers=1)"

Arguments: the first game number, the number of games, then one or more
candidate Traders. Option --base (default T, the tuned dials): the setting
every candidate is compared with. Option --opponents (default: the base): who
sits in the other three seats, for example dealing Traders with a set honesty
(robber deals, T9 and T10). Option --workers N.

Same method as the tuning (scripts/tune_trader.py): the base plays the first
color against three base Traders on games n = first ... first + count - 1;
then each candidate plays that same color against the same three base
Traders on the same games (same board, seating and dice: game seed
1,000,000 + n). The difference in wins, game by game, comes from the dials.

A candidate counts as better only if the whole 95% range of the difference
is above zero, worse only if it is all below zero; otherwise "no clear
difference". Caveat, always: what wins among these bots, not people.
Per-game results go to data/tuning/paired_<first>_<count>.json, with the base
and the opponents added to the name when they aren't the default, so runs on
the same games against different tables don't overwrite each other. The file
is saved after each setting finishes; run the same command again after an
interruption and the settings already played are taken from it.
"""

import argparse
import json
import os
import re
import time
from multiprocessing import Pool
from pathlib import Path

from catan.board.generate import generate_board
from catan.data.store import DATA_ROOT
from catan.sim.runner import COLORS, ensure_hash_seed, run_game
from catan.sim.trader import parse_bot
from catan.stats import paired_diff

GAME_SEED_OFFSET = 1_000_000  # as in scripts/sim_batch.py and scripts/tune_trader.py


def one_game(task) -> int:
    """1 if the first color won game n, else 0."""
    n, first, rest = task  # rest: the bot in the other three seats
    bots = [parse_bot(first)] + [parse_bot(rest)] * 3
    game = run_game(generate_board(n), bots, GAME_SEED_OFFSET + n)
    return int(game.winning_color() == COLORS[0])


def _slug(spec: str) -> str:
    """A bot spec as part of a file name: T(deals=1,honesty=0.5) -> T_deals_1_honesty_0.5."""
    return re.sub(r"[^A-Za-z0-9.-]+", "_", spec).strip("_")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("candidates", nargs="+")
    parser.add_argument("--base", default="T")
    parser.add_argument("--opponents", default=None)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    games = range(args.first, args.first + args.count)
    opponents = args.opponents or args.base
    print(f"base {args.base} and candidates in the first color's seat; opponents {opponents}", flush=True)

    name = f"paired_{args.first}_{args.count}"
    if args.base != "T":
        name += "_" + _slug(args.base)
    if opponents != args.base:
        name += "_vs_" + _slug(opponents)
    out = (args.root or DATA_ROOT) / "tuning" / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    results = {}
    if out.exists():
        saved = json.loads(out.read_text())
        if (saved["base"], saved.get("opponents", saved["base"]), saved["first"], saved["count"]) == \
                (args.base, opponents, args.first, args.count):
            results = saved["wins"]

    def save():
        out.write_text(json.dumps({"base": args.base, "opponents": opponents, "first": args.first,
                                   "count": args.count, "wins": results}))

    start = time.perf_counter()
    with Pool(args.workers) as pool:
        for spec in [args.base, *args.candidates]:
            if spec in results:
                print(f"{spec}: already played, won {sum(results[spec])} of {len(games)}", flush=True)
                continue
            results[spec] = list(pool.imap(one_game, [(n, spec, opponents) for n in games], chunksize=4))
            save()
            print(f"{spec}: won {sum(results[spec])} of {len(games)}, {time.perf_counter() - start:.0f} s", flush=True)

    base = results[args.base]
    print(f"\nbase {args.base}: {100 * sum(base) / len(base):.1f}% in the first color's seat")
    for spec in args.candidates:
        mean, lo, hi = paired_diff(results[spec], base)
        verdict = "better" if lo > 0 else "worse" if hi < 0 else "no clear difference"
        print(f"{spec}: {100 * sum(results[spec]) / len(base):.1f}%, difference {100 * mean:+.1f} points "
              f"(95% range {100 * lo:+.1f} to {100 * hi:+.1f}): {verdict}")

    save()
    print(f"saved {out}")


if __name__ == "__main__":
    ensure_hash_seed()  # every game repeats exactly
    main()
