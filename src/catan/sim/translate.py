"""Translate our board into Catanatron's, and corner and road numbers both ways.

Catanatron is the game engine we simulate with. It has its own way of
numbering the board: hexes by a 3-number address, corners ("nodes") and
roads ("edges") by its own ids. This file lines the two up, so we can hand
Catanatron any of our boards and read every result back in our numbering,
the same numbering the app shows.

How they line up (checked in tests/test_translate.py, 2026-12-08):
- Hexes: our address (q, r) is Catanatron's (x, z); its third number, y, is
  just -x - z.
- Corners: Catanatron lists each hex's corners from the top, clockwise
  (north, northeast, southeast, south, southwest, northwest), the same order
  as our HEX_CORNERS. Matching them hex by hex gives one Catanatron node for
  each of our 54 corners.
- Roads: each road joins two corners, so it maps through its corners.
- Harbors: Catanatron's 9 harbors sit on exactly our 9 harbor spots.

Catanatron numbers corners and roads by the board's shape alone, so these maps
are the same for every board.
"""

import random

from catanatron.models.enums import BRICK, ORE, SHEEP, WHEAT, WOOD
from catanatron.models.map import (
    BASE_MAP_TEMPLATE,
    PORT_DIRECTION_TO_NODEREFS,
    CatanMap,
    initialize_tiles,
)
from catanatron.models.enums import NodeRef
from catanatron.models.tiles import LandTile

from catan.board.board import DESERT, Board
from catan.board.grid import EDGES, HEX_COORDS, HEX_CORNERS
from catan.board.harbors import CORNER_HARBOR_SPOT, GENERIC

# Our names <-> Catanatron's
TO_CATANATRON = {"wood": WOOD, "brick": BRICK, "sheep": SHEEP, "wheat": WHEAT, "ore": ORE}
FROM_CATANATRON = {v: k for k, v in TO_CATANATRON.items()}

_HEX_AT = {coord: h for h, coord in enumerate(HEX_COORDS)}
_CORNER_ORDER = (
    NodeRef.NORTH,
    NodeRef.NORTHEAST,
    NodeRef.SOUTHEAST,
    NodeRef.SOUTH,
    NodeRef.SOUTHWEST,
    NodeRef.NORTHWEST,
)


def _hex_of(coordinate) -> int:
    """Our hex number for a Catanatron address (x, y, z)."""
    x, _, z = coordinate
    return _HEX_AT[(x, z)]


def _build_maps():
    # Any base map will do: only its shape is used. A private random stream,
    # so building it doesn't disturb anyone else's randomness.
    shape = CatanMap.from_template(BASE_MAP_TEMPLATE, rng=random.Random(0))

    node_to_corner = {}
    for coordinate, tile in shape.land_tiles.items():
        for ref, corner in zip(_CORNER_ORDER, HEX_CORNERS[_hex_of(coordinate)]):
            node_to_corner[tile.nodes[ref]] = corner

    edge_to_road = {}
    corner_pair_to_road = {frozenset(pair): e for e, pair in enumerate(EDGES)}
    road_to_edge = {}
    for tile in shape.land_tiles.values():
        for a, b in tile.edges.values():
            e = corner_pair_to_road[frozenset((node_to_corner[a], node_to_corner[b]))]
            road_to_edge.setdefault(e, (a, b))
            edge_to_road[(a, b)] = e
            edge_to_road[(b, a)] = e

    # Catanatron's ports in the order it fills them, and our spot for each
    port_spots = []
    for port_id in sorted(shape.ports_by_id):
        port = shape.ports_by_id[port_id]
        a, b = PORT_DIRECTION_TO_NODEREFS[port.direction]
        corners = {node_to_corner[port.nodes[a]], node_to_corner[port.nodes[b]]}
        (spot,) = {CORNER_HARBOR_SPOT[c] for c in corners}
        port_spots.append(spot)

    land_hexes = [_hex_of(c) for c, kind in BASE_MAP_TEMPLATE.topology.items() if kind is LandTile]
    return node_to_corner, edge_to_road, road_to_edge, port_spots, land_hexes


_NODE_TO_CORNER, _EDGE_TO_ROAD, _ROAD_TO_EDGE, _PORT_SPOTS, _LAND_HEXES = _build_maps()

NODE_TO_CORNER: dict[int, int] = _NODE_TO_CORNER  # Catanatron node -> our corner
CORNER_TO_NODE: dict[int, int] = {c: n for n, c in _NODE_TO_CORNER.items()}  # our corner -> node
EDGE_TO_ROAD: dict[tuple[int, int], int] = _EDGE_TO_ROAD  # Catanatron edge (either way round) -> our road
ROAD_TO_EDGE: dict[int, tuple[int, int]] = _ROAD_TO_EDGE  # our road -> Catanatron edge


def to_catanatron_map(board: Board) -> CatanMap:
    """Catanatron's map for one of our boards: same terrain, numbers and harbors."""
    # Catanatron walks its hexes and ports in a fixed order and takes the next
    # item from the END of each list, so the lists are given in reverse.
    terrains = [None if board.terrains[h] == DESERT else TO_CATANATRON[board.terrains[h]] for h in _LAND_HEXES]
    numbers = [board.numbers[h] for h in _LAND_HEXES if board.terrains[h] != DESERT]
    harbors = [
        None if board.harbors[spot] == GENERIC else TO_CATANATRON[board.harbors[spot]]
        for spot in _PORT_SPOTS
    ]
    tiles = initialize_tiles(
        BASE_MAP_TEMPLATE,
        shuffled_numbers_param=numbers[::-1],
        shuffled_port_resources_param=harbors[::-1],
        shuffled_tile_resources_param=terrains[::-1],
        number_placement="random",  # "use these numbers as given"
    )
    return CatanMap.from_tiles(tiles)
