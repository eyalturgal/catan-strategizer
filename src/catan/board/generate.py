"""Random boards, built the way Colonist builds them (see docs/BOARD_SETUP.md).

- Terrain: the 19 hexes shuffled at random (so the desert can be anywhere).
- Harbors: the 9 harbor types shuffled across the 9 fixed spots.
- Numbers: the official spiral. Tokens A to R go down in a fixed order, starting
  at a random corner of the island, in a random direction, skipping the desert.
  Verified exactly on 4 real Colonist boards.

Option: number_placement="random" deals the numbers at random instead, redealing
until no red numbers touch. That's the rulebook's alternative, and what
Colonist's paid "Base Random" map does.

Same seed, same board: generate_board(seed=42) always gives the same board.
"""

import random

from catan.board.board import DESERT, TILE_COUNTS, Board
from catan.board.grid import HEX_COORDS, HEX_NEIGHBORS
from catan.board.harbors import HARBOR_COUNTS

# Number tokens in spiral order, letters A to R.
SPIRAL_TOKENS = (5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11)
RED_NUMBERS = (6, 8)

# The 6 corners of the island where a spiral can start, by direction from the center.
CORNER_NAMES = ("right", "upper right", "upper left", "left", "lower left", "lower right")

# One step to a neighboring hex in each of those directions (counterclockwise order on screen).
_STEPS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))
_HEX_AT = {coord: h for h, coord in enumerate(HEX_COORDS)}


def _ring_counterclockwise(radius):
    """Addresses of the hexes `radius` steps from the center, going counterclockwise."""
    q, r = _STEPS[4][0] * radius, _STEPS[4][1] * radius
    ring = []
    for step in _STEPS:
        for _ in range(radius):
            ring.append((q, r))
            q, r = q + step[0], r + step[1]
    return ring


def _starting_at(ring, first):
    i = ring.index(first)
    return ring[i:] + ring[:i]


def spiral_path(corner: int, clockwise: bool) -> list[int]:
    """All 19 hexes in spiral order: the coast from a corner, the inner ring, then the center.

    corner: 0 to 5, see CORNER_NAMES. The inner ring starts at the hex next to
    the starting corner and turns the same way.
    """
    dq, dr = _STEPS[corner]
    outer = _starting_at(_ring_counterclockwise(2), (2 * dq, 2 * dr))
    inner = _starting_at(_ring_counterclockwise(1), (dq, dr))
    if clockwise:
        outer = [outer[0]] + outer[1:][::-1]
        inner = [inner[0]] + inner[1:][::-1]
    return [_HEX_AT[c] for c in outer + inner + [(0, 0)]]


def spiral_numbers(desert: int, corner: int, clockwise: bool) -> tuple[int | None, ...]:
    """Numbers on each hex when the tokens go down the spiral, skipping the desert."""
    numbers: list[int | None] = [None] * 19
    tokens = iter(SPIRAL_TOKENS)
    for h in spiral_path(corner, clockwise):
        if h != desert:
            numbers[h] = next(tokens)
    return tuple(numbers)


def reds_touch(numbers) -> bool:
    """Do any two red numbers (6 or 8) sit on touching hexes?"""
    reds = [h for h, n in enumerate(numbers) if n in RED_NUMBERS]
    return any(b in HEX_NEIGHBORS[a] for a in reds for b in reds if a < b)


def random_numbers(desert: int, rng: random.Random) -> tuple[int | None, ...]:
    """Tokens dealt at random, redealt until no red numbers touch (generate, check, retry)."""
    others = [h for h in range(19) if h != desert]
    while True:
        tokens = list(SPIRAL_TOKENS)
        rng.shuffle(tokens)
        numbers: list[int | None] = [None] * 19
        for h, t in zip(others, tokens):
            numbers[h] = t
        if not reds_touch(numbers):
            return tuple(numbers)


def find_spiral(board: Board) -> tuple[int, bool] | None:
    """If the board's numbers follow the official spiral, return (corner, clockwise).

    Useful to check a board someone typed in: a Colonist board always matches one
    of the 12 setups, so None usually means a typo.
    """
    for corner in range(6):
        for clockwise in (False, True):
            if spiral_numbers(board.desert, corner, clockwise) == board.numbers:
                return corner, clockwise
    return None


def generate_board(seed: int | None = None, number_placement: str = "spiral") -> Board:
    """A random classic board, built the Colonist way.

    number_placement: "spiral" (Colonist's normal base map) or "random"
    (redealt until red numbers don't touch).
    """
    if number_placement not in ("spiral", "random"):
        raise ValueError('number_placement must be "spiral" or "random"')
    rng = random.Random(seed)

    terrains = [t for t, count in TILE_COUNTS.items() for _ in range(count)]
    rng.shuffle(terrains)
    harbors = [h for h, count in HARBOR_COUNTS.items() for _ in range(count)]
    rng.shuffle(harbors)
    desert = terrains.index(DESERT)

    if number_placement == "spiral":
        numbers = spiral_numbers(desert, corner=rng.randrange(6), clockwise=rng.random() < 0.5)
    else:
        numbers = random_numbers(desert, rng)

    return Board(terrains=tuple(terrains), numbers=numbers, harbors=tuple(harbors))
