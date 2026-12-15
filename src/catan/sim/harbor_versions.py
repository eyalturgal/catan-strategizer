"""S9: the harbor versions of a board, and how much each player used harbors.

Design: docs/superpowers/specs/2026-12-15-s9-harbors-design.md (Eyal, 2026-12-15).
Red's second settlement sits on a harbor spot; the board is replayed with that
spot holding one of three types, everything else equal:
- "match": the 2:1 for the resource red produces most
- "3:1":   a generic harbor
- "off":   the 2:1 for the resource red produces least (close to no harbor)
Red's resources are counted over both settlements; ties follow the usual order
(wood, brick, sheep, wheat, ore). Each version is a legal board (swap_harbor).
"""

from dataclasses import dataclass

from catanatron import ActionType, Color
from catanatron.game import Game

from catan.board.board import RESOURCES, Board, swap_harbor
from catan.board.harbors import CORNER_HARBOR_SPOT, GENERIC
from catan.board.production import spot

KINDS = ("match", GENERIC, "off")


@dataclass(frozen=True)
class HarborVersions:
    spot: int  # the harbor spot red's second settlement uses
    match: str  # red's most-produced resource
    off: str  # red's least-produced resource
    pips_match: int  # red's pips of the match resource
    boards: dict[str, Board]  # "match", "3:1", "off" -> the board with that type on red's spot
    already: dict[str, bool]  # same keys: the spot already held that type on the board as dealt


def match_and_off(pips: dict[str, int]) -> tuple[str, str]:
    """The most and the least produced resource, ties by the usual order."""
    most = max(RESOURCES, key=lambda r: (pips[r], -RESOURCES.index(r)))
    least = min(RESOURCES, key=lambda r: (pips[r], RESOURCES.index(r)))
    return most, least


def harbor_versions(board: Board, first: int, second: int) -> HarborVersions | str:
    """The three versions for red's corners, or the reason the board is skipped."""
    if first in CORNER_HARBOR_SPOT:
        return "first on a harbor"
    if second not in CORNER_HARBOR_SPOT:
        return "no harbor open"
    pips = {r: sum(spot(board, c).pips_by_resource.get(r, 0) for c in (first, second)) for r in RESOURCES}
    match, off = match_and_off(pips)
    if match == off:
        return "match equals off"
    s = CORNER_HARBOR_SPOT[second]
    kinds = {"match": match, GENERIC: GENERIC, "off": off}
    return HarborVersions(
        spot=s, match=match, off=off, pips_match=pips[match],
        boards={k: swap_harbor(board, s, kind) for k, kind in kinds.items()},
        already={k: board.harbors[s] == kind for k, kind in kinds.items()},
    )


def harbor_use(game: Game, color: Color) -> dict[str, int]:
    """Cards this player discarded on 7s, and their bank trades by rate (4:1, 3:1, 2:1)."""
    out = {"discarded": 0, "bank_4to1": 0, "bank_3to1": 0, "bank_2to1": 0}
    for record in game.state.action_records:
        a = record.action
        if a.color != color:
            continue
        if a.action_type == ActionType.DISCARD_RESOURCE:
            out["discarded"] += 1
        elif a.action_type == ActionType.MARITIME_TRADE:
            out[f"bank_{sum(x is not None for x in a.value[:4])}to1"] += 1
    return out
