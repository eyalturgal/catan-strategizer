"""Where the 9 harbors sit. These spots are the same on every classic board.

Only the harbor *types* get shuffled from game to game (verified on Colonist,
see docs/BOARD_SETUP.md). Each harbor sits on one coastal edge, and a
settlement on either corner of that edge can use it.

Spots are listed clockwise around the coast from the top left. In code they
are numbered 0 to 8 (spot 1 in the docs is index 0 here).
"""

from catan.board.grid import EDGES, HEX_EDGES

# A hex's 6 sides, numbered as in grid.HEX_EDGES (clockwise from the upper right).
UPPER_RIGHT, RIGHT, LOWER_RIGHT, LOWER_LEFT, LEFT, UPPER_LEFT = range(6)

# (hex, side) of each harbor, clockwise from the top left.
HARBOR_SPOTS = (
    (0, UPPER_LEFT),
    (1, UPPER_RIGHT),
    (6, UPPER_RIGHT),
    (11, RIGHT),
    (15, LOWER_RIGHT),
    (17, LOWER_RIGHT),
    (16, LOWER_LEFT),
    (12, LEFT),
    (3, LEFT),
)

HARBOR_EDGES = tuple(HEX_EDGES[h][side] for h, side in HARBOR_SPOTS)  # spot -> edge
HARBOR_CORNERS = tuple(EDGES[e] for e in HARBOR_EDGES)  # spot -> the 2 corners it serves
CORNER_HARBOR_SPOT = {c: spot for spot, corners in enumerate(HARBOR_CORNERS) for c in corners}

# Harbor types: "3:1" trades any 3 identical cards for 1; a resource name means
# a 2:1 harbor for that resource. A classic board has 4 generic and one of each 2:1.
GENERIC = "3:1"
HARBOR_COUNTS = {GENERIC: 4, "wood": 1, "brick": 1, "sheep": 1, "wheat": 1, "ore": 1}
