"""The setup draft for the Strategizer (v1, design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md).

Picks are numbered 1 to 8 in draft order 1-2-3-4-4-3-2-1, so seat s places
picks s and 9 - s. Picks Eyal hasn't marked are predicted with the bots' own
placement: a setup-only Catanatron game where every player is F, except that a
pick given in `fixed` is played as given. Same board, same marks, same seed:
same prediction.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from catanatron import ActionType, Color
from catanatron.models.player import Player

from catan.board.board import Board
from catan.board.grid import CORNER_NEIGHBORS
from catan.board.harbors import CORNER_HARBOR_SPOT
from catan.board.placement import is_legal, open_spots
from catan.board.production import Spot, spot
from catan.sim.runner import _make, bot_name, run_game
from catan.sim.trader import parse_bot
from catan.sim.translate import CORNER_TO_NODE, NODE_TO_CORNER

DRAFT_SEATS = (1, 2, 3, 4, 4, 3, 2, 1)
OPPONENT = "F"
SEED = 0


def pick_numbers(seat: int) -> tuple[int, int]:
    """The draft picks (1 to 8) a seat places: its first and its second settlement."""
    if seat not in (1, 2, 3, 4):
        raise ValueError("seat must be 1 to 4")
    return seat, 9 - seat


def _settlements_placed(game) -> int:
    return sum(r.action.action_type == ActionType.BUILD_SETTLEMENT for r in game.state.action_records)


def draft_bot(base: str, fixed: dict[int, int]):
    """A runner bot factory: plays fixed[k] at setup pick k (when given), else the base bot's own choice."""
    bot = parse_bot(base)

    def make(color: Color) -> Player:
        player = _make(bot, color)
        own_decide = player.decide

        def decide(game, playable_actions):
            if game.state.is_initial_build_phase and all(
                a.action_type == ActionType.BUILD_SETTLEMENT for a in playable_actions
            ):
                k = _settlements_placed(game) + 1
                if k in fixed:
                    node = CORNER_TO_NODE[fixed[k]]
                    for a in playable_actions:
                        if a.value == node:
                            return a
                    raise ValueError(f"pick {k}: spot {fixed[k]} is not open")
            return own_decide(game, playable_actions)

        player.decide = decide
        return player

    make.name = f"{bot_name(bot)} draft"
    return make


def predict_draft(board: Board, fixed: dict[int, int], seed: int = SEED) -> list[int]:
    """The 8 setup settlements in pick order: fixed picks as given, the rest the bots' own."""
    game = run_game(board, [draft_bot(OPPONENT, fixed)] * 4, seed, setup_only=True)
    return [NODE_TO_CORNER[r.action.value] for r in game.state.action_records
            if r.action.action_type == ActionType.BUILD_SETTLEMENT][:8]


def check_placed(placed: Sequence[int]) -> list[str]:
    """What's wrong with the draft so far, in plain words (empty if nothing)."""
    problems = []
    if len(placed) > 8:
        problems.append(f"{len(placed)} spots marked, but the draft has only 8 settlements")
    for i, c in enumerate(placed):
        if c in placed[:i]:
            problems.append(f"spot {c} is marked twice")
        elif not is_legal(c, placed[:i]):
            problems.append(f"spot {c} is next to a settlement placed before it (distance rule)")
    return problems


def _ranked(board: Board, corners) -> list[int]:
    return sorted(corners, key=lambda c: (-spot(board, c).pips, c))


def first_candidates(board: Board, taken: Sequence[int], n_top: int = 15, n_harbor: int = 3) -> list[int]:
    """The n_top open spots by pips, then the best open harbor corners (the bots never take them on their own)."""
    ranked = _ranked(board, open_spots(taken))
    out = ranked[:n_top]
    harbors = [c for c in ranked if c in CORNER_HARBOR_SPOT and c not in out]
    return out + harbors[:n_harbor]


@dataclass(frozen=True)
class Options:
    """The openings open to a seat.

    before: picks ahead of Eyal's first settlement (marked or predicted).
    pairs: every (first, second) settlement pair he could take.
    between: for each first settlement, the picks between his two (marked or predicted).
    marked: how many picks came from Eyal's marks; the others are predictions.
    """

    before: tuple[int, ...]
    pairs: tuple[tuple[int, int], ...]
    between: dict[int, tuple[int, ...]] = field(default_factory=dict)
    marked: int = 0


def draft_options(board: Board, seat: int, placed: Sequence[int]) -> Options:
    """The openings for this seat, given the spots placed so far (in draft order, Eyal's own included)."""
    s1, s2 = pick_numbers(seat)
    placed = list(placed)
    fixed = {i + 1: c for i, c in enumerate(placed)}
    if len(placed) >= s2:
        first, second = placed[s1 - 1], placed[s2 - 1]
        return Options(tuple(placed[:s1 - 1]), ((first, second),), {first: tuple(placed[s1:s2 - 1])}, len(placed))
    base = predict_draft(board, fixed)
    before = tuple(base[:s1 - 1])
    firsts = [placed[s1 - 1]] if len(placed) >= s1 else first_candidates(board, before)
    pairs, between = [], {}
    for first in firsts:
        picks = predict_draft(board, {**{i + 1: base[i] for i in range(s1 - 1)}, **fixed, s1: first})
        between[first] = tuple(picks[s1:s2 - 1])
        pairs += [(first, s) for s in open_spots(picks[:s2 - 1])]
    return Options(before, tuple(pairs), between, len(placed))


def spots_to_head_for(board: Board, own: Sequence[int], taken: Sequence[int], n: int = 3) -> dict[int, list[Spot]]:
    """For each own settlement: the best open spots exactly 2 roads away (by pips)."""
    out = {}
    for o in own:
        near = set(CORNER_NEIGHBORS[o])
        two = {m2 for m1 in near for m2 in CORNER_NEIGHBORS[m1]} - near - {o}
        ok = [c for c in two if is_legal(c, taken)]
        out[o] = [spot(board, c) for c in _ranked(board, ok)[:n]]
    return out
