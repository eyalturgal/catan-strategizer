"""Do Eyal's Colonist boards follow the official spiral? (docs/FINDINGS.md, 2026-11-29)

For each board transcribed from a screenshot, try every official-spiral setup
(6 starting corners x 2 directions, with the board's own desert) and report the
one that reproduces all 18 numbers exactly, if any. Also checks the simpler
predictions from docs/BOARD_SETUP.md. The same check runs as a test
(tests/test_generate.py).

    .venv\\Scripts\\python scripts/check_colonist_screenshots.py
"""

from spiral_vs_random import describe

from catan.board.examples import COLONIST_BOARDS
from catan.board.generate import CORNER_NAMES, find_spiral, spiral_path

for name, board in COLONIST_BOARDS.items():
    red_pattern, reds_touch, coast_2_12, center = describe(list(board.numbers))
    match = find_spiral(board)
    if match:
        corner, clockwise = match
        start = spiral_path(corner, clockwise)[0]
        found = (
            f"starts at hex {start} ({CORNER_NAMES[corner]} corner"
            f"{', the desert' if start == board.desert else ''}), "
            f"{'clockwise' if clockwise else 'counterclockwise'} on screen"
        )
    else:
        found = "NONE"
    print(f"{name}: desert on hex {board.desert}")
    print(f"  reds (coast, inner, center) = {red_pattern}, reds touch: {reds_touch}")
    print(f"  2 and 12 on the coast: {coast_2_12}; center hex: {center}")
    print(f"  exact spiral match: {found}")
