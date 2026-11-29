"""What each settlement spot produces on a given board.

Pips (see dice.py) measure how often a number is rolled: a hex with 5 pips pays
out on 5 of every 36 rolls. A spot (corner) touches 1 to 3 hexes, so its
production is the pips of those hexes added up, split by resource.

Pips are averages, not promises: a 12-pip spot pays 12 times per 36 rolls on
average, but any single game can run hot or cold. That's luck, not the spot.
"""

from dataclasses import dataclass

from catan.board.board import DESERT, RESOURCES, Board
from catan.board.dice import pips
from catan.board.grid import CORNER_HEXES


def hex_pips(board: Board, h: int) -> int:
    """Pips on hex h: how many of the 36 dice rolls make it produce (0 for the desert)."""
    number = board.numbers[h]
    return 0 if number is None else pips(number)


@dataclass(frozen=True)
class Spot:
    """What a settlement on one corner would produce."""

    corner: int
    hexes: tuple[int, ...]  # the 1 to 3 hexes this corner touches
    tiles: tuple[tuple[str, int | None], ...]  # (terrain, number) of each of those hexes
    pips: int  # rolls out of 36 that pay this spot
    pips_by_resource: dict[str, int]  # e.g. {"ore": 3, "brick": 5}
    harbor: str | None  # the harbor a settlement here can use ("3:1", a resource), or None

    @property
    def cards_per_roll(self) -> float:
        """Average resource cards per dice roll for a settlement here (pips / 36).

        A city doubles it.
        """
        return self.pips / 36


def spot(board: Board, corner: int) -> Spot:
    """Production of a settlement on this corner."""
    hexes = CORNER_HEXES[corner]
    by_resource: dict[str, int] = {}
    for h in hexes:
        terrain = board.terrains[h]
        if terrain != DESERT:
            by_resource[terrain] = by_resource.get(terrain, 0) + hex_pips(board, h)
    return Spot(
        corner=corner,
        hexes=hexes,
        tiles=tuple((board.terrains[h], board.numbers[h]) for h in hexes),
        pips=sum(hex_pips(board, h) for h in hexes),
        pips_by_resource=by_resource,
        harbor=board.harbor_at(corner),
    )


def all_spots(board: Board) -> list[Spot]:
    """Production of all 54 spots, in corner order (0 to 53)."""
    return [spot(board, c) for c in range(len(CORNER_HEXES))]


def resource_pips(board: Board) -> dict[str, int]:
    """How much of each resource the whole board produces, in pips.

    This is scarcity: a resource with few pips is rarely rolled on this board,
    so it's harder to get and worth more in trades. The five always add up to 58.
    """
    totals = {r: 0 for r in RESOURCES}
    for h, terrain in enumerate(board.terrains):
        if terrain != DESERT:
            totals[terrain] += hex_pips(board, h)
    return totals
