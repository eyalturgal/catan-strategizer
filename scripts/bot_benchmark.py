"""Play 4-player Catanatron games and record each bot's speed and results.

Backs the 2026-12-07 bot measurements in docs/FINDINGS.md. Run from the
project folder, for example:

    .venv\\Scripts\\python scripts/bot_benchmark.py data/sim/benchmarks/ffff.jsonl 50000 1000 F F F F

Arguments: output file, first seed, number of games, then 4 bot codes
(Catanatron's codes: R random, W weighted random, VP victory point,
F value function, AB AlphaBeta (AB:1 = depth 1), SAB same-turn AlphaBeta,
M MCTS, G greedy playouts). Game i uses seed first_seed + i, so a run can be
repeated exactly (see PYTHONHASHSEED below; AlphaBeta only if no decision
hits its 20-second limit). Catanatron shuffles the seating order every game; the real order
is saved.

One line per game in the output (JSON): bots by color, seating order,
winner, turns, wall time, thinking time and decisions per color, each
player's two starting settlements (Catanatron's corner numbers) and their
pips, and final points.

Settings are Catanatron's defaults, which match Colonist's 4-player ranked
game (docs/RULES.md): 10 points, discard above 7 cards, no friendly robber,
numbers by the official spiral (always from the same corner in Catanatron).
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path


# Catanatron's bots break ties by the order of some internal sets, and Python
# shuffles that order between runs unless PYTHONHASHSEED is fixed. With it fixed,
# the same seed replays exactly the same game (checked 2026-12-07). So the
# script restarts itself once with PYTHONHASHSEED=0 if it isn't set.
if os.environ.get("PYTHONHASHSEED") != "0":
    sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))

from catanatron import ActionType, Color, Game
from catanatron.players import register_builtins
from catanatron.registry import REGISTRY
from catanatron.state_functions import player_key

register_builtins()
COLORS = [Color.RED, Color.BLUE, Color.ORANGE, Color.WHITE]


def timed(player, bucket):
    """Wrap a player's decide() to add up its thinking time and decisions."""
    original = player.decide

    def decide(game, playable_actions):
        start = time.perf_counter()
        try:
            return original(game, playable_actions)
        finally:
            elapsed = time.perf_counter() - start
            bucket[player.color.value] += elapsed
            bucket["n_" + player.color.value] += 1
            key = "max_" + player.color.value
            bucket[key] = max(bucket[key], elapsed)

    player.decide = decide
    return player


def play_one(specs, seed):
    bucket = {}
    for c in COLORS:
        bucket[c.value] = 0.0
        bucket["n_" + c.value] = 0
        bucket["max_" + c.value] = 0.0
    players = [timed(REGISTRY.build(spec, color), bucket) for spec, color in zip(specs, COLORS)]
    game = Game(players, seed=seed)
    start = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):  # some bots print every move
        winner = game.play()
    wall = time.perf_counter() - start

    # Each player's first two settlements are the starting ones
    starts = {c.value: [] for c in COLORS}
    for record in game.state.action_records:
        action = record.action
        if action.action_type == ActionType.BUILD_SETTLEMENT and len(starts[action.color.value]) < 2:
            starts[action.color.value].append(action.value)
    catan_map = game.state.board.map

    def pips(node):
        return sum(
            6 - abs(7 - tile.number)
            for tile in catan_map.adjacent_tiles[node]
            if tile.number is not None
        )

    return {
        "seed": seed,
        "specs": {c.value: s for c, s in zip(COLORS, specs)},
        "seats": [c.value for c in game.state.colors],
        "winner": winner.value if winner else None,
        "turns": game.state.num_turns,
        "wall": wall,
        "decide_time": {c.value: bucket[c.value] for c in COLORS},
        "decisions": {c.value: bucket["n_" + c.value] for c in COLORS},
        "max_decision": {c.value: bucket["max_" + c.value] for c in COLORS},
        "start_nodes": starts,
        "start_pips": {c: sum(pips(n) for n in nodes) for c, nodes in starts.items()},
        "final_vps": {
            c.value: game.state.player_state[player_key(game.state, c) + "_ACTUAL_VICTORY_POINTS"]
            for c in COLORS
        },
    }


def main():
    out, first_seed, num_games = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    specs = sys.argv[4:8]
    if len(specs) != 4:
        sys.exit("give exactly 4 bot codes")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a") as f:
        for i in range(num_games):
            f.write(json.dumps(play_one(specs, first_seed + i)) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
