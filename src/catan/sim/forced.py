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
"""

from catanatron import ActionType, Color
from catanatron.models.player import Player
from catanatron.players import register_builtins

from catan.board.board import Board
from catan.board.production import spot
from catan.sim.runner import _make, bot_name
from catan.sim.trader import parse_bot
from catan.sim.translate import CORNER_TO_NODE, NODE_TO_CORNER

register_builtins()
MODES = ("strong", "weak")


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
