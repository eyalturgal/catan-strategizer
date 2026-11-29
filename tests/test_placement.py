"""The distance rule: no two settlements on connected corners."""

import random

from catan.board.grid import CORNER_HEXES, CORNER_NEIGHBORS
from catan.board.placement import blocked_by, is_legal, open_spots


def test_empty_board_has_54_open_spots():
    assert len(open_spots([])) == 54


def test_settlement_on_the_coast_blocks_3_corners():
    # Corner 0 (the very top) touches one hex and has 2 neighbors.
    assert len(CORNER_HEXES[0]) == 1
    assert len(blocked_by(0)) == 3
    assert len(open_spots([0])) == 51


def test_settlement_inland_blocks_4_corners():
    inland = next(c for c in range(54) if len(CORNER_HEXES[c]) == 3)
    assert len(blocked_by(inland)) == 4
    assert len(open_spots([inland])) == 50


def test_neighbors_are_blocked_but_two_roads_away_is_fine():
    c = 20
    for n in CORNER_NEIGHBORS[c]:
        assert not is_legal(n, [c])
        two_away = [m for m in CORNER_NEIGHBORS[n] if m != c]
        for m in two_away:
            assert is_legal(m, [c])
    assert not is_legal(c, [c])  # can't build on a taken corner


def test_any_legal_opening_keeps_every_pair_apart():
    # Place 8 settlements (a full opening draft) at random among the open spots, many times.
    rng = random.Random(0)
    for _ in range(500):
        taken = []
        for _ in range(8):
            spots = open_spots(taken)
            assert spots, "the board should never run out of spots during an opening"
            taken.append(rng.choice(spots))
        for a in taken:
            for b in taken:
                assert a == b or b not in CORNER_NEIGHBORS[a]
