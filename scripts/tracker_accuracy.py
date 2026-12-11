"""How well does each Trader's card tracker know the other hands?

Backs the tracker accuracy entry in docs/FINDINGS.md (Phase 4). Run from the
project folder, for example:

    .venv\\Scripts\\python scripts/tracker_accuracy.py 0 50

Plays games of 4 Traders (game n: generate_board(n), seed 1,000,000 + n) and,
after every move, compares every Trader's estimate of every opponent's hand
with the real hand (which only this script sees). Reports:
- how often the estimate is exactly right
- how often the tracker says it's certain, and how often it's right then (must be 100%)
- the average number of cards wrong when it isn't certain
"""

import argparse
import os
from multiprocessing import Pool

from catan.board.generate import generate_board
from catan.sim.runner import ensure_hash_seed, run_game
from catan.sim.tracker import CT_RESOURCES
from catan.sim.trader import Trader

GAME_SEED_OFFSET = 1_000_000


class CheckedTrader(Trader):
    """A Trader that grades its own tracker after every move."""

    def __init__(self, color):
        super().__init__(color)
        self.stats = {"checks": 0, "right": 0, "certain": 0, "certain_right": 0, "unsure": 0, "unsure_wrong_cards": 0}

    def after_move(self, game, setup):
        super().after_move(game, setup)
        state = game.state
        for color in state.colors:
            if color == self.color:
                continue
            i = state.color_to_index[color]
            truth = {r: state.player_state[f"P{i}_{r}_IN_HAND"] for r in CT_RESOURCES}
            guess = self.tracker.estimate(color)
            right = guess == truth
            self.stats["checks"] += 1
            self.stats["right"] += right
            if self.tracker.is_exact(color):
                self.stats["certain"] += 1
                self.stats["certain_right"] += right
            else:
                self.stats["unsure"] += 1
                self.stats["unsure_wrong_cards"] += sum(abs(guess[r] - truth[r]) for r in CT_RESOURCES) // 2


def one_game(n):
    game = run_game(generate_board(n), [CheckedTrader] * 4, GAME_SEED_OFFSET + n)
    total = {}
    for player in game.state.players:
        for key, value in player.stats.items():
            total[key] = total.get(key, 0) + value
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=int)
    parser.add_argument("count", type=int)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    args = parser.parse_args()
    total = {}
    with Pool(args.workers) as pool:
        for stats in pool.imap_unordered(one_game, range(args.first, args.first + args.count)):
            for key, value in stats.items():
                total[key] = total.get(key, 0) + value
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "n/a"  # noqa: E731
    print(f"{args.count} games of 4 Traders, {total['checks']:,} checks (move x Trader x opponent)")
    print(f"   estimate exactly right: {pct(total['right'], total['checks'])}")
    print(f"   tracker certain: {pct(total['certain'], total['checks'])} of checks, "
          f"right when certain: {pct(total['certain_right'], total['certain'])}")
    if total["unsure"]:
        print(f"   when unsure: {total['unsure_wrong_cards'] / total['unsure']:.2f} cards misplaced on average")


if __name__ == "__main__":
    ensure_hash_seed()
    main()
