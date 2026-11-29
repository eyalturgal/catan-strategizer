"""Do Eyal's Colonist boards follow the official spiral? (docs/FINDINGS.md, 2026-11-29)

For each board transcribed from a screenshot, try every official-spiral setup
(6 starting corners x 2 directions, with the board's own desert) and report the
one that reproduces all 18 numbers exactly, if any. Also checks the simpler
predictions from docs/BOARD_SETUP.md.

    .venv\\Scripts\\python scripts/check_colonist_screenshots.py
"""

from spiral_vs_random import HEX_COORDS, SPIRAL_TOKENS, describe, spiral_path

from catan.board.examples import COLONIST_BOARDS

CORNER_NAMES = ["right", "upper right", "upper left", "left", "lower left", "lower right"]


def spiral_numbers(path, desert):
    numbers = [None] * 19
    tokens = iter(SPIRAL_TOKENS)
    for h in path:
        if h != desert:
            numbers[h] = next(tokens)
    return numbers


for name, board in COLONIST_BOARDS.items():
    numbers = list(board.numbers)
    red_pattern, reds_touch, coast_2_12, center = describe(numbers)
    matches = []
    for corner in range(6):
        for clockwise in (False, True):
            path = spiral_path(corner, clockwise)
            if spiral_numbers(path, board.desert) == numbers:
                start = path[0]
                matches.append(
                    f"starts at hex {start} ({CORNER_NAMES[corner]} corner"
                    f"{', the desert' if start == board.desert else ''}), "
                    f"{'clockwise' if clockwise else 'counterclockwise'} on screen"
                )
    print(f"{name}: desert on hex {board.desert}")
    print(f"  reds (coast, inner, center) = {red_pattern}, reds touch: {reds_touch}")
    print(f"  2 and 12 on the coast: {coast_2_12}; center hex: {center}")
    print(f"  exact spiral match: {matches if matches else 'NONE'}")
