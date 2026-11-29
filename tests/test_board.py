"""A Board refuses anything that isn't a real classic board."""

import pytest

from catan.board.board import Board
from catan.board.examples import EXAMPLE_BOARD as EXAMPLE


def test_example_board_is_valid():
    assert EXAMPLE.desert == 9


def test_colonist_screenshot_boards_are_valid():
    # Building each Board already checks tiles and tokens; check the deserts too.
    from catan.board.examples import COLONIST_BOARDS

    deserts = {name: board.desert for name, board in COLONIST_BOARDS.items()}
    assert deserts == {"board1": 7, "board2": 12, "board3": 17, "board4": 8}


def test_wrong_tile_counts_are_refused():
    terrains = list(EXAMPLE.terrains)
    terrains[0] = "wood"  # now 5 wood and 2 ore
    with pytest.raises(ValueError, match="Wrong tiles"):
        Board(tuple(terrains), EXAMPLE.numbers)


def test_desert_with_a_number_is_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[9] = 10  # put a token on the desert (hex 9)
    with pytest.raises(ValueError, match="desert"):
        Board(EXAMPLE.terrains, tuple(numbers))


def test_hex_without_a_number_is_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[0] = None  # hex 0 (ore) loses its token
    with pytest.raises(ValueError, match="missing its number"):
        Board(EXAMPLE.terrains, tuple(numbers))


def test_wrong_tokens_are_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[0] = 7  # there is no 7 token
    with pytest.raises(ValueError, match="Wrong number tokens"):
        Board(EXAMPLE.terrains, tuple(numbers))


def test_wrong_length_is_refused():
    with pytest.raises(ValueError, match="19"):
        Board(EXAMPLE.terrains[:18], EXAMPLE.numbers[:18])
