"""What's on the board: a terrain and a number token on each of the 19 hexes.

Hexes are numbered 0 to 18, row by row from the top (see grid.py):

        0   1   2
      3   4   5   6
    7   8   9  10  11
     12  13  14  15
       16  17  18

Harbors come in the next step.
"""

from collections import Counter
from dataclasses import dataclass

from catan.board.dice import NUMBER_TOKENS

RESOURCES = ("wood", "brick", "sheep", "wheat", "ore")
DESERT = "desert"

# A classic board has exactly these hexes.
TILE_COUNTS = {"wood": 4, "brick": 3, "sheep": 4, "wheat": 4, "ore": 3, DESERT: 1}


@dataclass(frozen=True)
class Board:
    """A classic Catan board.

    terrains[h]: what hex h is: "wood", "brick", "sheep", "wheat", "ore" or "desert".
    numbers[h]:  the number token on hex h, or None on the desert.

    Creating a Board checks that it's a real classic board (right tiles, right
    tokens, no token on the desert), so a typo can't quietly skew the math.
    """

    terrains: tuple[str, ...]
    numbers: tuple[int | None, ...]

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

    @property
    def desert(self) -> int:
        """The desert's hex number (the robber starts here)."""
        return self.terrains.index(DESERT)
