"""Robber deals (Phase 4, part 2): valuing robber moves, and the table chat.

Design: docs/superpowers/specs/2026-12-12-robber-deals-design.md (approved by Eyal).
Plan: docs/superpowers/plans/2026-12-12-robber-deals.md.

One currency for every deal judgment: F's hand units, the units the Trader
already judges trades in (`gain()` in trader.py; a useful card is worth about
10 to 12.5). F's raw score counts production at 100,000,000 per unit, so in raw
F units any block would outweigh any card about a million to one, and every
player would agree to every deal. A block is therefore counted as the cards it
costs: BLOCK_ROLLS rolls of the blocked hex's production (the average wait for
the next 7 is 6 rolls, 1 roll in 6; knights are ignored), each card valued by
F's hand scoring, plus the stolen card. Where the robber actually goes stays
F's own choice among the moves the promises allow (`best_robber`).

Thinking about a move that isn't being made (what another player would do,
what sparing someone costs) runs on a `sandbox`: a copy of the game with its
own random stream, so it never shifts the real game's steals or card draws.
"""

import random

from catanatron import Action, Color, Game
from catanatron.models.actions import robber_possibilities
from catanatron.models.enums import CITY
from catanatron.models.map import number_probability
from catanatron.players.value import DEFAULT_WEIGHTS
from catanatron.state_functions import get_visible_victory_points

from catan.sim.trader import Dials, _set_hand, gain, hand_of, leader_of, position_score, weight

BLOCK_ROLLS = 6  # average rolls until the next 7 moves the robber again
GRUDGE_WEIGHT = DEFAULT_WEIGHTS["production"]  # a cheater counts like F's main enemy

Hand = dict[str, int]


def sandbox(game: Game) -> Game:
    """A copy of the game with its own random stream, for thinking without touching the real one."""
    copy = game.copy()
    rng = random.Random()
    rng.setstate(game.state.random.getstate())
    copy.random = copy.state.random = rng
    return copy


def _hex(action: Action):
    return action.value[0]


def _victim(action: Action) -> Color | None:
    return action.value[1]


def _owners(game: Game, coordinate) -> dict[Color, int]:
    """Who has buildings on a hex: color -> 1 per settlement, 2 per city."""
    tile = game.state.board.map.land_tiles[coordinate]
    owners: dict[Color, int] = {}
    for node in set(tile.nodes.values()):
        building = game.state.board.buildings.get(node)
        if building is not None:
            color, kind = building
            owners[color] = owners.get(color, 0) + (2 if kind == CITY else 1)
    return owners


def touches(game: Game, color: Color, action: Action) -> bool:
    """Does this robber move block `color` (a building on the hex) or rob them?"""
    return color in _owners(game, _hex(action)) or _victim(action) == color


def hex_production(game: Game, color: Color, coordinate) -> dict[str, float]:
    """Cards per roll `color` gets from this hex (1 per settlement, 2 per city), ignoring the robber."""
    tile = game.state.board.map.land_tiles[coordinate]
    weight_ = _owners(game, coordinate).get(color, 0)
    if tile.resource is None or weight_ == 0:
        return {}
    return {tile.resource: weight_ * number_probability(tile.number)}


def card_value(game: Game, color: Color, card: str, hand: Hand | None = None) -> float:
    """What one more `card` is worth to `color` (F hand units)."""
    return gain(game, color, {}, {card: 1}, hand)


def _cards(hand: Hand) -> list[str]:
    return [card for card, n in hand.items() for _ in range(n)]


def steal_cost(game: Game, color: Color, hand: Hand | None = None) -> float:
    """What losing one random card costs `color`, averaged over the cards held."""
    held = _cards(hand if hand is not None else hand_of(game, color))
    if not held:
        return 0.0
    return sum(-gain(game, color, {c: 1}, {}, hand) for c in held) / len(held)


def steal_gain(game: Game, thief: Color, victim_hand: Hand) -> float:
    """What a random card from `victim_hand` is worth to the thief, on average."""
    held = _cards(victim_hand)
    if not held:
        return 0.0
    return sum(card_value(game, thief, c) for c in held) / len(held)


def robber_cost(game: Game, color: Color, action: Action, hand: Hand | None = None) -> float:
    """What this robber move costs `color`: BLOCK_ROLLS rolls of the hex's production, plus the steal."""
    blocked = sum(rate * card_value(game, color, r, hand)
                  for r, rate in hex_production(game, color, _hex(action)).items())
    cost = BLOCK_ROLLS * blocked
    if _victim(action) == color:
        cost += steal_cost(game, color, hand)
    return cost


def robber_value(game: Game, mover: Color, action: Action, hands: dict[Color, Hand], dials: Dials) -> float:
    """How good this robber move is for the mover, in cards: the card it steals, plus the damage to each
    opponent weighted the way the Trader weighs their gains (a leader's loss counts more), minus its own loss.

    `hands`: every player's hand as the mover believes it (its own real, the others estimated)."""
    vp = lambda c: get_visible_victory_points(game.state, c)  # noqa: E731
    victim = _victim(action)
    value = steal_gain(game, mover, hands[victim]) if victim is not None else 0.0
    for other in game.state.colors:
        if other == mover:
            continue
        w = weight(vp(mover), vp(other), vp(leader_of(game, mover, other)), dials)
        value += w * robber_cost(game, other, action, hands[other])
    return value - robber_cost(game, mover, action, hands[mover])


def grudge_bonus(game: Game, cheater: Color, action: Action) -> float:
    """F units added to a robber move for hurting a cheater: their lost production at F's production weight."""
    return GRUDGE_WEIGHT * sum(hex_production(game, cheater, _hex(action)).values())


def best_robber(game: Game, color: Color, actions, bonus=None) -> Action:
    """F's own choice among `actions` (each tried on a copy and scored with F's formula), plus an optional
    bonus. The first strict maximum wins, as in F. On the real game this uses its random stream exactly
    as F's own choice would; pass a sandbox to think without touching it."""
    best, best_value = None, float("-inf")
    for action in actions:
        copy = game.copy()
        copy.execute(action, validate_action=False)
        value = position_score(copy, color) + (bonus(action) if bonus is not None else 0.0)
        if value > best_value:
            best, best_value = action, value
    return best


def predict_robber(game: Game, robber: Color, viewer: Color, estimates: dict[Color, Hand]) -> Action:
    """The robber move `viewer` expects from `robber`: F's choice on a sandbox where every hand but the
    viewer's is the viewer's estimate. The game must be at the robber's MOVE_ROBBER prompt."""
    copy = sandbox(game)
    for color, hand in estimates.items():
        if color != viewer:
            _set_hand(copy, color, hand)
    return best_robber(copy, robber, robber_possibilities(copy.state, robber))
