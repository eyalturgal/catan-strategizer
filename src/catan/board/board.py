"""What's on the board: a terrain and a number token on each of the 19 hexes,
and a harbor type on each of the 9 harbor spots.

Hexes are numbered 0 to 18, row by row from the top (see grid.py):

        0   1   2
      3   4   5   6
    7   8   9  10  11
     12  13  14  15
       16  17  18

Harbor spots are numbered 0 to 8, clockwise around the coast from the top
left (see harbors.py).
"""

from collections import Counter
from dataclasses import dataclass, replace

from catan.board.dice import NUMBER_TOKENS
from catan.board.harbors import CORNER_HARBOR_SPOT, GENERIC, HARBOR_COUNTS

RESOURCES = ("wood", "brick", "sheep", "wheat", "ore")
DESERT = "desert"

# A classic board has exactly these hexes.
TILE_COUNTS = {"wood": 4, "brick": 3, "sheep": 4, "wheat": 4, "ore": 3, DESERT: 1}


@dataclass(frozen=True)
class Board:
    """A classic Catan board.

    terrains[h]: what hex h is: "wood", "brick", "sheep", "wheat", "ore" or "desert".
    numbers[h]:  the number token on hex h, or None on the desert.
    harbors[s]:  the harbor on spot s: "3:1", or a resource name for a 2:1 harbor.

    Creating a Board checks that it's a real classic board (right tiles, right
    tokens, no token on the desert, right harbors), so a typo can't quietly
    skew the math.
    """

    terrains: tuple[str, ...]
    numbers: tuple[int | None, ...]
    harbors: tuple[str, ...]

    def __post_init__(self):
        if len(self.terrains) != 19 or len(self.numbers) != 19:
            raise ValueError("A board needs exactly 19 terrains and 19 numbers")

        counts = Counter(self.terrains)
        if counts != Counter(TILE_COUNTS):
            raise ValueError(f"Wrong tiles: expected {TILE_COUNTS}, got {dict(counts)}")

        for h, (terrain, number) in enumerate(zip(self.terrains, self.numbers)):
            if terrain == DESERT and number is not None:
                raise ValueError(f"Hex {h} is the desert, so it can't have a number")
            if terrain != DESERT and number is None:
                raise ValueError(f"Hex {h} ({terrain}) is missing its number")

        tokens = sorted(n for n in self.numbers if n is not None)
        if tokens != sorted(NUMBER_TOKENS):
            raise ValueError(f"Wrong number tokens: {tokens}")

        if len(self.harbors) != 9 or Counter(self.harbors) != Counter(HARBOR_COUNTS):
            raise ValueError(f"Wrong harbors: expected 9 with {HARBOR_COUNTS}, got {self.harbors}")

    @property
    def desert(self) -> int:
        """The desert's hex number (the robber starts here)."""
        return self.terrains.index(DESERT)

    def harbor_at(self, corner: int) -> str | None:
        """The harbor a settlement on this corner can use, or None."""
        spot = CORNER_HARBOR_SPOT.get(corner)
        return None if spot is None else self.harbors[spot]


def board_to_text(board: Board) -> dict[str, str]:
    """The board as three comma-separated texts, for saving in a table.

    terrains and numbers are in hex order (an empty number on the desert),
    harbors in spot order. board_from_text turns them back into the board.
    """
    return {
        "terrains": ",".join(board.terrains),
        "numbers": ",".join("" if n is None else str(n) for n in board.numbers),
        "harbors": ",".join(board.harbors),
    }


def board_from_text(terrains: str, numbers: str, harbors: str) -> Board:
    """The board saved by board_to_text (checked like any new Board)."""
    return Board(
        terrains=tuple(terrains.split(",")),
        numbers=tuple(int(n) if n else None for n in numbers.split(",")),
        harbors=tuple(harbors.split(",")),
    )


def swap_harbor(board: Board, spot: int, kind: str) -> Board:
    """The same board with harbor `kind` on `spot`: it trades types with the spot that had `kind`.

    For a 3:1, the partner is the lowest-numbered generic spot. The board keeps its
    4 generic harbors and one 2:1 of each resource, so it stays a legal board (S9,
    docs/superpowers/specs/2026-12-15-s9-harbors-design.md). Unchanged if `spot`
    already has `kind`.
    """
    harbors = list(board.harbors)
    if harbors[spot] == kind:
        return board
    partner = harbors.index(kind) if kind != GENERIC else min(s for s, h in enumerate(harbors) if h == GENERIC)
    harbors[spot], harbors[partner] = harbors[partner], harbors[spot]
    return replace(board, harbors=tuple(harbors))
