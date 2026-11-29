"""A fixed example board, used by the tests (worked out by hand) and the app.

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
