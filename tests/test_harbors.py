"""Harbor spots: fixed positions on the coast, and which corners can use them."""

import math

from catan.board.examples import EXAMPLE_BOARD as EXAMPLE
from catan.board.grid import COASTAL_CORNERS, COASTAL_EDGES, CORNER_POINTS, EDGES
from catan.board.harbors import CORNER_HARBOR_SPOT, HARBOR_CORNERS, HARBOR_EDGES
from catan.board.production import all_spots


def coast_in_order():
    """The 30 coastal corners in order around the island (by angle from the center)."""
    def angle(c):
        x, y = CORNER_POINTS[c]
        return math.atan2(y / 2, x * math.sqrt(3) / 2)  # back to real proportions

    return sorted(COASTAL_CORNERS, key=angle)


def test_9_harbors_on_9_different_coastal_edges():
    assert len(HARBOR_EDGES) == 9
    assert len(set(HARBOR_EDGES)) == 9
    assert set(HARBOR_EDGES) <= set(COASTAL_EDGES)


def test_18_harbor_corners_all_different_and_on_the_coast():
    corners = [c for pair in HARBOR_CORNERS for c in pair]
    assert len(set(corners)) == 18
    assert set(corners) <= set(COASTAL_CORNERS)
    assert len(CORNER_HARBOR_SPOT) == 18


def test_harbors_are_spaced_3_3_4_around_the_coast():
    ring = coast_in_order()
    # Walking around the coast, each step is a coastal edge.
    steps = [tuple(sorted((ring[i], ring[(i + 1) % 30]))) for i in range(30)]
    assert {EDGES.index(s) for s in steps} == set(COASTAL_EDGES)
    positions = sorted(steps.index(EDGES[e]) for e in HARBOR_EDGES)
    gaps = [(positions[(i + 1) % 9] - positions[i]) % 30 for i in range(9)]
    assert sorted(gaps) == [3] * 6 + [4] * 3
    # The pattern repeats: two gaps of 3, then a 4.
    start = gaps.index(4) + 1
    assert (gaps[start:] + gaps[:start]) == [3, 3, 4] * 3


def test_harbor_lookup_on_the_example_board():
    # Spot 0 (upper left of hex 0) is a 3:1 on the example board; spot 1 is sheep 2:1.
    for c in HARBOR_CORNERS[0]:
        assert EXAMPLE.harbor_at(c) == "3:1"
    for c in HARBOR_CORNERS[1]:
        assert EXAMPLE.harbor_at(c) == "sheep"
    inland = next(c for c in range(54) if c not in COASTAL_CORNERS)
    assert EXAMPLE.harbor_at(inland) is None


def test_spots_report_their_harbor():
    with_harbor = [s for s in all_spots(EXAMPLE) if s.harbor is not None]
    assert len(with_harbor) == 18
    assert sorted(s.harbor for s in with_harbor).count("3:1") == 8  # 4 generic harbors x 2 corners
