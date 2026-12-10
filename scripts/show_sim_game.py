"""Play one simulated game and list where everyone started: a hand check.

For Eyal's check of the translator (Phase 2), like Phase 1's hand check. Run
from the project folder, for example:

    .venv\\Scripts\\python scripts/show_sim_game.py board1 7

Arguments: the board ("example", "board1" to "board5" for the Colonist
screenshot boards, or a number for the app's random board with that seed,
spiral numbers) and a game seed. Bots: four F bots.

For each of the 8 starting settlements it prints our spot number (as in the
app with "Show spot numbers" ticked) and the hexes that Catanatron itself says
the settlement touches. Open the same board in the app: each spot should
touch exactly those hexes. If they differ, the translator is wrong.
"""

import sys

from catanatron import ActionType

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import generate_board
from catan.sim.runner import ensure_hash_seed, run_game
from catan.sim.translate import NODE_TO_CORNER


def pips(number):
    return 0 if number is None else 6 - abs(7 - number)


def main(board_name, seed):
    if board_name == "example":
        board = EXAMPLE_BOARD
    elif board_name in COLONIST_BOARDS:
        board = COLONIST_BOARDS[board_name]
    else:
        board = generate_board(int(board_name))
    game = run_game(board, ["F", "F", "F", "F"], seed=seed)
    catan_map = game.state.board.map
    seat_of = {c: i + 1 for i, c in enumerate(game.state.colors)}

    print(f"Board {board_name}, game seed {seed}. Winner: {game.winning_color().value}")
    print("pick  seat  color   spot  Catanatron says it touches                 pips")
    picks = [r.action for r in game.state.action_records if r.action.action_type == ActionType.BUILD_SETTLEMENT][:8]
    for i, action in enumerate(picks, 1):
        tiles = sorted(
            ("desert" if t.resource is None else t.resource.lower(), t.number)
            for t in catan_map.adjacent_tiles[action.value]
        )
        touches = ", ".join(f"{terrain} {number or ''}".strip() for terrain, number in tiles)
        total = sum(pips(n) for _, n in tiles)
        print(f"{i:4d}  {seat_of[action.color]:4d}  {action.color.value:7s} {NODE_TO_CORNER[action.value]:4d}  {touches:42s} {total:4d}")


if __name__ == "__main__":
    ensure_hash_seed()
    main(sys.argv[1], int(sys.argv[2]))
