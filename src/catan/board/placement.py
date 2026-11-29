"""The distance rule: where a new settlement may go.

A settlement needs an empty corner, and the corners one road away from it
(its 2 or 3 neighbors) must be empty too, whoever owns the buildings. In graph
terms: no two settlements on connected corners.

During the opening draft, this is the only rule for where settlements can go
(no road connection needed). Later in the game a settlement must also connect
to its owner's road; that comes with the simulation.
"""

from collections.abc import Iterable

from catan.board.grid import CORNER_NEIGHBORS

ALL_CORNERS = range(len(CORNER_NEIGHBORS))


def blocked_by(corner: int) -> set[int]:
    """Corners a settlement here takes out of play: itself and its 2 or 3 neighbors."""
    return {corner, *CORNER_NEIGHBORS[corner]}


def open_spots(taken: Iterable[int]) -> list[int]:
    """Corners where a new settlement is allowed, given the settlements already placed."""
    blocked: set[int] = set()
    for c in taken:
        blocked |= blocked_by(c)
    return [c for c in ALL_CORNERS if c not in blocked]


def is_legal(corner: int, taken: Iterable[int]) -> bool:
    """Can a new settlement go on this corner?"""
    return corner in open_spots(taken)
