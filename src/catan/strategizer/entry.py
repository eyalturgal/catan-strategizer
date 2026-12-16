"""Board entry for the Strategizer page (v1): what Eyal clicked, turned into a legal board or a list of problems.

The hexes are laid out in the board's rows (3, 4, 5, 4, 3, hexes in reading
order, src/catan/board/grid.py). Colonist's normal map keeps its 9 harbors on
fixed spots (docs/BOARD_SETUP.md), so only each harbor's type is entered;
HARBOR_PLACES says where each harbor's picker sits around the tiles.
"""

from collections import Counter
from collections.abc import Sequence

from catan.board.board import DESERT, TILE_COUNTS, Board
from catan.board.dice import NUMBER_TOKENS
from catan.board.harbors import HARBOR_COUNTS

TERRAINS = ("wood", "brick", "sheep", "wheat", "ore", DESERT)
NUMBERS = (2, 3, 4, 5, 6, 8, 9, 10, 11, 12)
HARBOR_TYPES = ("3:1", "wood", "brick", "sheep", "wheat", "ore")
HEX_ROWS = ((0, 1, 2), (3, 4, 5, 6), (7, 8, 9, 10, 11), (12, 13, 14, 15), (16, 17, 18))
# harbor spot -> (where its picker goes, the hex it sits against); matches HARBOR_SPOTS in harbors.py
HARBOR_PLACES = {0: ("above", 0), 1: ("above", 1), 2: ("right", 6), 3: ("right", 11), 4: ("right", 15),
                 5: ("below", 17), 6: ("below", 16), 7: ("left", 12), 8: ("left", 3)}


def hex_name(h: int) -> str:
    """A hex as Eyal sees it on the page: "row 3, hex 2"."""
    for r, row in enumerate(HEX_ROWS):
        if h in row:
            return f"row {r + 1}, hex {row.index(h) + 1}"
    raise ValueError(f"no hex {h}")


def _counts(label, values, expected: dict, complete: bool) -> list[str]:
    got = Counter(values)
    return [f"{label(k)}: {got[k]} placed, a board has {n}" for k, n in expected.items()
            if got[k] > n or (complete and got[k] != n)]


def board_from_inputs(terrains: Sequence[str | None], numbers: Sequence[int | None],
                      harbors: Sequence[str | None]) -> tuple[Board | None, list[str]]:
    """The board, or None and what's still wrong, in plain words."""
    problems = []
    empty = sum(t is None for t in terrains)
    if empty:
        problems.append(f"{empty} hex{'es' if empty > 1 else ''} still need{'' if empty > 1 else 's'} a terrain")
    problems += _counts(str, [t for t in terrains if t], TILE_COUNTS, empty == 0)

    no_number = [h for h, (t, n) in enumerate(zip(terrains, numbers)) if t and t != DESERT and n is None]
    if no_number:
        problems.append(f"{len(no_number)} hex{'es' if len(no_number) > 1 else ''} still "
                        f"need{'' if len(no_number) > 1 else 's'} a number")
    problems += [f"{hex_name(h)} is the desert, so it can't have a number"
                 for h, (t, n) in enumerate(zip(terrains, numbers)) if t == DESERT and n is not None]
    problems += _counts(lambda k: f"number {k}", [n for n in numbers if n is not None],
                        dict(sorted(Counter(NUMBER_TOKENS).items())), empty == 0 and not no_number)

    empty_h = sum(h is None for h in harbors)
    if empty_h:
        problems.append(f"{empty_h} harbor{'s' if empty_h > 1 else ''} still need{'' if empty_h > 1 else 's'} a type")
    problems += _counts(lambda k: f"harbor {k}", [h for h in harbors if h], HARBOR_COUNTS, empty_h == 0)

    if problems:
        return None, problems
    try:
        return Board(terrains=tuple(terrains), numbers=tuple(numbers), harbors=tuple(harbors)), []
    except ValueError as e:
        return None, [str(e)]


def inputs_from_board(board: Board) -> tuple[list, list, list]:
    """The page's inputs for a known board (the quick fill)."""
    return list(board.terrains), list(board.numbers), list(board.harbors)


def spiral_fill(desert: int, known: dict[int, int]) -> tuple[int | None, ...] | None:
    """The numbers of every hex, if exactly one of the 12 official spiral layouts fits the numbers entered so far.

    Colonist's normal map lays its numbers by the official spiral (docs/BOARD_SETUP.md), from one of 6 corners,
    clockwise or not. Two or three numbers usually pin down which one.
    """
    from catan.board.generate import spiral_numbers

    fits = {spiral_numbers(desert, corner, clockwise) for corner in range(6) for clockwise in (False, True)}
    fits = [nums for nums in fits if all(nums[h] == n for h, n in known.items())]
    return fits[0] if len(fits) == 1 else None


def spiral_suggestion(terrains: Sequence[str | None], numbers: Sequence[int | None]) -> tuple[int | None, ...] | None:
    """The page's spiral fill: every hex's number, once the desert and at least 2 numbers are in and exactly one
    official layout fits them (a second number cross-checks the first). None if not yet, or nothing left to fill."""
    if list(terrains).count(DESERT) != 1:
        return None
    known = {h: n for h, n in enumerate(numbers) if n is not None}
    if not 2 <= len(known) < 18:
        return None
    return spiral_fill(list(terrains).index(DESERT), known)
