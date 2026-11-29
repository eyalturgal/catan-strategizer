"""Fixed boards for tests and the app.

EXAMPLE_BOARD: a made-up board whose production was worked out by hand.
COLONIST_BOARDS: real Colonist.io boards, transcribed from Eyal's screenshots
(data/raw/screenshots/, 2026-11-29). Evidence for how Colonist builds boards.

The example board, row by row (hex numbers in brackets, see board.py):

Row by row (hex numbers in brackets, see board.py):

    [0] ore 10   [1] sheep 2   [2] wood 9
    [3] wheat 12  [4] brick 6  [5] sheep 4  [6] brick 10
    [7] wheat 9  [8] wood 11  [9] desert  [10] wood 3  [11] ore 8
    [12] wood 8  [13] ore 3  [14] wheat 4  [15] sheep 5
    [16] brick 5  [17] wheat 6  [18] sheep 11
"""

from catan.board.board import Board

EXAMPLE_BOARD = Board(
    terrains=(
        "ore", "sheep", "wood",
        "wheat", "brick", "sheep", "brick",
        "wheat", "wood", "desert", "wood", "ore",
        "wood", "ore", "wheat", "sheep",
        "brick", "wheat", "sheep",
    ),
    numbers=(
        10, 2, 9,
        12, 6, 4, 10,
        9, 11, None, 3, 8,
        8, 3, 4, 5,
        5, 6, 11,
    ),
)

# Real Colonist boards, rows of 3, 4, 5, 4, 3 hexes from the top (hexes 0 to 18).
COLONIST_BOARDS = {
    "board1": Board(
        terrains=(
            "wheat", "wood", "brick",
            "wheat", "ore", "wood", "wood",
            "desert", "brick", "sheep", "wheat", "wood",
            "sheep", "ore", "ore", "wheat",
            "sheep", "brick", "sheep",
        ),
        numbers=(
            2, 6, 3,
            5, 9, 4, 8,
            None, 10, 11, 5, 10,
            8, 3, 6, 9,
            4, 11, 12,
        ),
    ),
    "board2": Board(
        terrains=(
            "brick", "wood", "wood",
            "sheep", "wood", "brick", "wheat",
            "brick", "wheat", "wheat", "wood", "ore",
            "desert", "sheep", "ore", "sheep",
            "wheat", "ore", "sheep",
        ),
        numbers=(
            6, 3, 8,
            2, 9, 4, 10,
            5, 10, 11, 5, 9,
            None, 3, 6, 12,
            8, 4, 11,
        ),
    ),
    "board3": Board(
        terrains=(
            "wheat", "ore", "brick",
            "ore", "wheat", "wheat", "brick",
            "wood", "sheep", "sheep", "wood", "sheep",
            "wheat", "wood", "ore", "brick",
            "sheep", "desert", "wood",
        ),
        numbers=(
            4, 8, 5,
            11, 3, 10, 2,
            12, 6, 11, 9, 6,
            9, 5, 4, 3,
            10, None, 8,
        ),
    ),
    "board4": Board(
        terrains=(
            "brick", "brick", "brick",
            "ore", "wheat", "sheep", "wood",
            "ore", "desert", "ore", "sheep", "wood",
            "wheat", "wheat", "sheep", "wheat",
            "wood", "sheep", "wood",
        ),
        numbers=(
            8, 4, 11,
            10, 3, 6, 12,
            5, None, 11, 5, 9,
            2, 9, 4, 10,
            6, 3, 8,
        ),
    ),
}
