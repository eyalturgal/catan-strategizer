"""The translator between our board and Catanatron's, checked corner by corner.

Every simulated result depends on this: if a corner pointed at the wrong
hexes, every opening the simulator reports would be on the wrong spot.
Checked on the example board, the 5 real Colonist boards and 1,000 random
boards from our generator.
"""

import pytest
from catanatron.models.board import Board as CatanatronBoard
from catanatron.models.tiles import LandTile

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import generate_board
from catan.board.grid import EDGES, HEX_COORDS
from catan.board.production import spot
from catan.sim.translate import (
    CORNER_TO_NODE,
    EDGE_TO_ROAD,
    NODE_TO_CORNER,
    ROAD_TO_EDGE,
    to_catanatron_map,
)

BOARDS = {"example": EXAMPLE_BOARD, **COLONIST_BOARDS}
RANDOM_BOARDS = [generate_board(seed) for seed in range(1000)]


def catanatron_tiles_at(catan_map, node):
    """(resource, number) of each hex a Catanatron corner touches, in our names."""
    return sorted(
        ("desert" if t.resource is None else t.resource.lower(), t.number)
        for t in catan_map.adjacent_tiles[node]
    )


def catanatron_harbor_at(catan_map, node):
    """The harbor a Catanatron corner can use, in our names, or None."""
    for resource, nodes in catan_map.port_nodes.items():
        if node in nodes:
            return "3:1" if resource is None else resource.lower()
    return None


def pips(number):
    return 0 if number is None else 6 - abs(7 - number)


# --- The fixed maps (same for every board) -----------------------------------

def test_corner_map_is_one_to_one():
    assert sorted(CORNER_TO_NODE) == list(range(54))
    assert len(set(CORNER_TO_NODE.values())) == 54
    assert all(NODE_TO_CORNER[CORNER_TO_NODE[c]] == c for c in range(54))


def test_road_map_is_one_to_one():
    assert sorted(ROAD_TO_EDGE) == list(range(72))
    assert len(set(ROAD_TO_EDGE.values())) == 72
    assert all(EDGE_TO_ROAD[ROAD_TO_EDGE[e]] == e for e in range(72))


def test_roads_join_the_same_corners():
    for e, (a, b) in enumerate(EDGES):
        node_a, node_b = ROAD_TO_EDGE[e]
        assert {NODE_TO_CORNER[node_a], NODE_TO_CORNER[node_b]} == {a, b}


# --- One board at a time ------------------------------------------------------

def check_board(board):
    catan_map = to_catanatron_map(board)

    # Each of our hexes sits at the same place with the same terrain and number
    land = {(x, z): t for (x, y, z), t in catan_map.tiles.items() if isinstance(t, LandTile)}
    for h, coord in enumerate(HEX_COORDS):
        tile = land[coord]
        terrain = "desert" if tile.resource is None else tile.resource.lower()
        assert (terrain, tile.number) == (board.terrains[h], board.numbers[h]), f"hex {h}"

    # Every corner touches the same hexes, has the same pips and the same harbor
    for corner in range(54):
        node = CORNER_TO_NODE[corner]
        ours = spot(board, corner)
        assert catanatron_tiles_at(catan_map, node) == sorted(ours.tiles), f"corner {corner}"
        theirs_pips = sum(pips(t.number) for t in catan_map.adjacent_tiles[node])
        assert theirs_pips == ours.pips, f"corner {corner}"
        assert catanatron_harbor_at(catan_map, node) == ours.harbor, f"corner {corner}"

    # The robber starts on our desert
    robber = CatanatronBoard(catan_map).robber_coordinate
    assert (robber[0], robber[2]) == HEX_COORDS[board.desert]


@pytest.mark.parametrize("name", sorted(BOARDS))
def test_fixed_boards_translate_exactly(name):
    check_board(BOARDS[name])


def test_1000_random_boards_translate_exactly():
    for board in RANDOM_BOARDS:
        check_board(board)


def test_node_numbers_are_the_same_on_every_board():
    """Catanatron numbers corners by the board's shape, not its contents."""
    a = to_catanatron_map(RANDOM_BOARDS[0])
    b = to_catanatron_map(RANDOM_BOARDS[1])
    assert a.land_nodes == b.land_nodes
    for coord, tile in a.land_tiles.items():
        assert tile.nodes == b.land_tiles[coord].nodes
