"""Production math, checked against numbers worked out by hand."""

import pytest

from catan.board.examples import EXAMPLE_BOARD as EXAMPLE
from catan.board.grid import CORNER_HEXES
from catan.board.production import all_spots, hex_pips, resource_pips, spot

# The example board, row by row (hex numbers in brackets, see board.py):
#
#   [0] ore 10   [1] sheep 2   [2] wood 9
#   [3] wheat 12  [4] brick 6  [5] sheep 4  [6] brick 10
#   [7] wheat 9  [8] wood 11  [9] desert  [10] wood 3  [11] ore 8
#   [12] wood 8  [13] ore 3  [14] wheat 4  [15] sheep 5
#   [16] brick 5  [17] wheat 6  [18] sheep 11


def corner_touching(*hexes):
    """The corner where exactly these hexes meet."""
    matches = [c for c, hs in enumerate(CORNER_HEXES) if set(hs) == set(hexes)]
    assert len(matches) == 1, f"no single corner touches exactly {hexes}"
    return matches[0]


# --- Whole board ------------------------------------------------------------

def test_board_has_58_pips():
    assert sum(hex_pips(EXAMPLE, h) for h in range(19)) == 58


def test_resource_pips_by_hand():
    # ore: 10 (3) + 8 (5) + 3 (2) = 10;  sheep: 2 (1) + 4 (3) + 5 (4) + 11 (2) = 10
    # wood: 9 (4) + 11 (2) + 3 (2) + 8 (5) = 13;  wheat: 12 (1) + 9 (4) + 4 (3) + 6 (5) = 13
    # brick: 6 (5) + 10 (3) + 5 (4) = 12
    assert resource_pips(EXAMPLE) == {"wood": 13, "brick": 12, "sheep": 10, "wheat": 13, "ore": 10}
    assert sum(resource_pips(EXAMPLE).values()) == 58


# --- Single spots, worked out by hand ------------------------------------------

def test_spot_between_ore_10_sheep_2_brick_6():
    s = spot(EXAMPLE, corner_touching(0, 1, 4))
    assert s.pips == 3 + 1 + 5
    assert s.pips_by_resource == {"ore": 3, "sheep": 1, "brick": 5}
    assert s.cards_per_roll == pytest.approx(9 / 36)  # one card every 4 rolls


def test_desert_adds_nothing():
    s = spot(EXAMPLE, corner_touching(4, 5, 9))  # brick 6, sheep 4, desert
    assert s.pips == 5 + 3 + 0
    assert ("desert", None) in s.tiles
    assert "desert" not in s.pips_by_resource


def test_two_hexes_of_the_same_resource_add_up():
    s = spot(EXAMPLE, corner_touching(13, 16, 17))  # ore 3, brick 5, wheat 6
    assert s.pips_by_resource == {"ore": 2, "brick": 4, "wheat": 5}
    s = spot(EXAMPLE, corner_touching(7, 8, 12))  # wheat 9, wood 11, wood 8
    assert s.pips_by_resource == {"wheat": 4, "wood": 2 + 5}


def test_coastal_spot_on_one_hex():
    s = spot(EXAMPLE, 0)  # the very top corner touches only hex 0 (ore 10)
    assert s.hexes == (0,)
    assert s.pips == 3


# --- All spots ---------------------------------------------------------------------

def test_every_spot_adds_up_its_hexes():
    for s in all_spots(EXAMPLE):
        assert s.pips == sum(hex_pips(EXAMPLE, h) for h in s.hexes)
        assert s.pips == sum(s.pips_by_resource.values())


def test_each_hex_counts_once_at_each_of_its_6_corners():
    assert len(all_spots(EXAMPLE)) == 54
    assert sum(s.pips for s in all_spots(EXAMPLE)) == 6 * 58


def test_best_spots_by_hand():
    # Worked out by hand: no spot beats 11 pips, and four spots tie at 11.
    best = max(s.pips for s in all_spots(EXAMPLE))
    tied = {frozenset(s.hexes) for s in all_spots(EXAMPLE) if s.pips == best}
    assert best == 11
    assert tied == {
        frozenset({12, 13, 16}),  # wood 8, ore 3, brick 5
        frozenset({7, 8, 12}),  # wheat 9, wood 11, wood 8
        frozenset({13, 16, 17}),  # ore 3, brick 5, wheat 6
        frozenset({10, 11, 15}),  # wood 3, ore 8, sheep 5
    }
