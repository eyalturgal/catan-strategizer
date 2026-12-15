"""Forced openings: a bot that plays normally, except its two setup picks.

Used for Gate 1 (do the bots react to board quality?). A fixed rule like this
is only for a Lab test of one question, never for judging a board
(docs/DECISIONS.md, 2026-11-30).

At each of its two setup picks, the forced player takes, from the corners
still open at that moment:
- "strong": the corner with the most pips (ties: more different resources,
  then the lower corner number)
- "weak": a below-average but realistic corner: among the open inland corners
  (touching 3 hexes), the one at the one-third point by pips, so two thirds of
  them are better. About 16 to 17 pips for the pair, like a poor real opening.
  (A first version picked from all corners and landed on near-empty coastal
  spots, about 5 pips for the pair: no real player opens like that.)
Its roads, and everything after setup, are the base bot's own choices. The
other players draft normally, so the picks respond to what's really left.
The base bot can be a Catanatron code ("F") or a Trader ("T", "T(table=human)").

T2 (does trading change which opening is best? design:
docs/superpowers/specs/2026-12-13-t2-narrow-openings-design.md) uses a second
kind of forced player, `plan_bot`: its first settlement is the bot's own
choice, and only its second follows a plan:
- "fill": the corner adding the most resource types the first lacks
  (ties: more pips, then the lower corner number)
- "focused": a strategy the first settlement fits, "roads" (wood, brick,
  wheat, sheep) or "cities" (ore, wheat, sheep), whichever the first
  settlement has more pips of (tie: roads); the second corner has the most
  pips in that strategy's resources (ties: more pips in all, then the lower
  corner number). The skipped resources must come from trades or the bank.
Harbors are ignored by both.

S9 (what is a harbor worth? design:
docs/superpowers/specs/2026-12-15-s9-harbors-design.md) uses `harbor_bot`: its
first settlement is the bot's own choice; its second goes on the open harbor
corner with the most pips (ties: more resource types, then the lower corner
number), or the bot's own choice if no harbor corner is open.
"""

from catanatron import ActionType, Color
from catanatron.models.player import Player
from catanatron.players import register_builtins
from catanatron.state_functions import get_player_buildings

from catan.board.board import Board
from catan.board.harbors import CORNER_HARBOR_SPOT
from catan.board.production import spot
from catan.sim.runner import _make, bot_name
from catan.sim.trader import parse_bot
from catan.sim.translate import CORNER_TO_NODE, NODE_TO_CORNER

register_builtins()
MODES = ("strong", "weak")
PLANS = ("fill", "focused")
FOCUS_PLANS = {"roads": ("wood", "brick", "wheat", "sheep"), "cities": ("ore", "wheat", "sheep")}


def pick_corner(board: Board, open_corners, mode: str) -> int:
    """The corner a forced player takes from these open corners."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    spots = [spot(board, c) for c in open_corners]
    if mode == "strong":
        return max(spots, key=lambda s: (s.pips, len(s.pips_by_resource), -s.corner)).corner
    inland = [s for s in spots if len(s.hexes) == 3] or spots
    ranked = sorted(inland, key=lambda s: (s.pips, s.corner))
    return ranked[len(ranked) // 3].corner


def forced_bot(base: str, mode: str, board: Board):
    """A bot factory for the runner: bot `base` (Catanatron code or Trader spec), with forced setup picks."""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    bot = parse_bot(base)

    def make(color: Color) -> Player:
        player = _make(bot, color)
        own_decide = player.decide

        def decide(game, playable_actions):
            if game.state.is_initial_build_phase and all(
                a.action_type == ActionType.BUILD_SETTLEMENT for a in playable_actions
            ):
                open_corners = [NODE_TO_CORNER[a.value] for a in playable_actions]
                node = CORNER_TO_NODE[pick_corner(board, open_corners, mode)]
                return next(a for a in playable_actions if a.value == node)
            return own_decide(game, playable_actions)

        player.decide = decide
        return player

    make.name = f"{bot_name(bot)} forced {mode}"
    return make


def _plan_pips(s, plan: str) -> int:
    return sum(s.pips_by_resource.get(r, 0) for r in FOCUS_PLANS[plan])


def focus_plan(board: Board, first: int) -> str:
    """The strategy ("roads" or "cities") the first settlement fits better; ties: roads."""
    s = spot(board, first)
    return "cities" if _plan_pips(s, "cities") > _plan_pips(s, "roads") else "roads"


def pick_second(board: Board, first: int, open_corners, plan: str) -> int:
    """The second settlement a T2 forced player takes from these open corners."""
    if plan not in PLANS:
        raise ValueError(f"plan must be one of {PLANS}")
    spots = [spot(board, c) for c in open_corners]
    if plan == "fill":
        have = set(spot(board, first).pips_by_resource)
        return max(spots, key=lambda s: (len(set(s.pips_by_resource) - have), s.pips, -s.corner)).corner
    strategy = focus_plan(board, first)
    return max(spots, key=lambda s: (_plan_pips(s, strategy), s.pips, -s.corner)).corner


def plan_bot(base: str, plan: str, board: Board):
    """A bot factory for the runner (T2): the bot picks its first settlement, the plan its second."""
    if plan not in PLANS:
        raise ValueError(f"plan must be one of {PLANS}")
    bot = parse_bot(base)

    def make(color: Color) -> Player:
        player = _make(bot, color)
        own_decide = player.decide

        def decide(game, playable_actions):
            if game.state.is_initial_build_phase and all(
                a.action_type == ActionType.BUILD_SETTLEMENT for a in playable_actions
            ):
                mine = get_player_buildings(game.state, color, "SETTLEMENT")
                if len(mine) == 1:
                    open_corners = [NODE_TO_CORNER[a.value] for a in playable_actions]
                    node = CORNER_TO_NODE[pick_second(board, NODE_TO_CORNER[mine[0]], open_corners, plan)]
                    return next(a for a in playable_actions if a.value == node)
            return own_decide(game, playable_actions)

        player.decide = decide
        return player

    make.name = f"{bot_name(bot)} plan {plan}"
    return make


def pick_harbor(board: Board, open_corners) -> int | None:
    """The open harbor corner with the most pips (ties: more types, then the lower corner), or None."""
    spots = [spot(board, c) for c in open_corners if c in CORNER_HARBOR_SPOT]
    if not spots:
        return None
    return max(spots, key=lambda s: (s.pips, len(s.pips_by_resource), -s.corner)).corner


def harbor_bot(base: str, board: Board):
    """A bot factory for the runner (S9): the bot picks its first settlement, a harbor corner its second."""
    bot = parse_bot(base)

    def make(color: Color) -> Player:
        player = _make(bot, color)
        own_decide = player.decide

        def decide(game, playable_actions):
            if game.state.is_initial_build_phase and all(
                a.action_type == ActionType.BUILD_SETTLEMENT for a in playable_actions
            ):
                if len(get_player_buildings(game.state, color, "SETTLEMENT")) == 1:
                    corner = pick_harbor(board, [NODE_TO_CORNER[a.value] for a in playable_actions])
                    if corner is not None:
                        return next(a for a in playable_actions if a.value == CORNER_TO_NODE[corner])
            return own_decide(game, playable_actions)

        player.decide = decide
        return player

    make.name = f"{bot_name(bot)} harbor"
    return make
