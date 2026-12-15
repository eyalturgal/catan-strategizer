"""A Board refuses anything that isn't a real classic board."""

from dataclasses import replace

import pytest

from catan.board.examples import COLONIST_BOARDS
from catan.board.examples import EXAMPLE_BOARD as EXAMPLE


def test_example_board_is_valid():
    assert EXAMPLE.desert == 9


def test_colonist_screenshot_boards_are_valid():
    # Building each Board already checks tiles, tokens and harbors; check the deserts too.
    deserts = {name: board.desert for name, board in COLONIST_BOARDS.items()}
    assert deserts == {"board1": 7, "board2": 12, "board3": 17, "board4": 8, "board5": 12}


def test_wrong_tile_counts_are_refused():
    terrains = list(EXAMPLE.terrains)
    terrains[0] = "wood"  # now 5 wood and 2 ore
    with pytest.raises(ValueError, match="Wrong tiles"):
        replace(EXAMPLE, terrains=tuple(terrains))


def test_desert_with_a_number_is_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[9] = 10  # put a token on the desert (hex 9)
    with pytest.raises(ValueError, match="desert"):
        replace(EXAMPLE, numbers=tuple(numbers))


def test_hex_without_a_number_is_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[0] = None  # hex 0 (ore) loses its token
    with pytest.raises(ValueError, match="missing its number"):
        replace(EXAMPLE, numbers=tuple(numbers))


def test_wrong_tokens_are_refused():
    numbers = list(EXAMPLE.numbers)
    numbers[0] = 7  # there is no 7 token
    with pytest.raises(ValueError, match="Wrong number tokens"):
        replace(EXAMPLE, numbers=tuple(numbers))


def test_wrong_length_is_refused():
    with pytest.raises(ValueError, match="19"):
        replace(EXAMPLE, terrains=EXAMPLE.terrains[:18], numbers=EXAMPLE.numbers[:18])


def test_wrong_harbors_are_refused():
    two_wood = ("3:1", "wood", "3:1", "ore", "wheat", "3:1", "brick", "wood", "3:1")  # no sheep
    with pytest.raises(ValueError, match="Wrong harbors"):
        replace(EXAMPLE, harbors=two_wood)
    with pytest.raises(ValueError, match="Wrong harbors"):
        replace(EXAMPLE, harbors=EXAMPLE.harbors[:8])


def test_board_text_round_trip():
    # A board saved as text (in the game tables) comes back exactly the same.
    from catan.board.board import board_from_text, board_to_text

    for board in [EXAMPLE, *COLONIST_BOARDS.values()]:
        assert board_from_text(**board_to_text(board)) == board


# --- S9: swapping harbor types between spots ------------------------------------------

def test_swap_harbor_trades_types_between_two_spots():
    from catan.board.board import swap_harbor

    b = swap_harbor(EXAMPLE, 7, "ore")
    assert b.harbors == ("3:1", "sheep", "3:1", "wood", "wheat", "3:1", "brick", "ore", "3:1")
    assert (b.terrains, b.numbers) == (EXAMPLE.terrains, EXAMPLE.numbers)


def test_swap_harbor_to_generic_uses_the_lowest_generic_spot():
    from catan.board.board import swap_harbor

    b = swap_harbor(EXAMPLE, 7, "3:1")
    assert (b.harbors[0], b.harbors[7]) == ("wood", "3:1")
    assert b.harbors[1:7] == EXAMPLE.harbors[1:7]


def test_swap_harbor_keeps_a_board_that_already_has_it():
    from catan.board.board import swap_harbor

    assert swap_harbor(EXAMPLE, 7, "wood") == EXAMPLE
    assert swap_harbor(EXAMPLE, 0, "3:1") == EXAMPLE
