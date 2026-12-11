"""The Trader: Catanatron's F bot, plus trading with judgment (Phase 4).

Design: docs/superpowers/specs/2026-12-11-phase4-trading-design.md (approved by Eyal).

A trade is judged on the current position, without looking ahead:
- my gain: F's own score of my position after the trade, minus before
- their gain: the same for the partner, on MY ESTIMATE of their hand (the
  card tracker), never their real hand
- the weight on their gain rises with how far ahead of me they are
  ("caution") and drops when a third player is clearly leading ("team up":
  helping a trailing player against a runaway leader can be a plus)
- a swing bonus when the trade newly lets a trailing partner take Longest
  Road or Largest Army from the leader

Hands here use Catanatron's resource names ("WOOD" ...).
"""

from dataclasses import dataclass, fields

from catanatron.players.value import DEFAULT_WEIGHTS, base_fn
from catanatron.state_functions import get_visible_victory_points

from catan.sim.tracker import CT_RESOURCES

SWING_UNITS = 25.0  # F-score units; a good 1-for-1 trade scores about 10 to 12.5

# Build costs (official rules, docs/RULES.md)
COSTS: dict[str, dict[str, int]] = {
    "road": {"WOOD": 1, "BRICK": 1},
    "settlement": {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "WHEAT": 1},
    "city": {"ORE": 3, "WHEAT": 2},
    "dev": {"ORE": 1, "WHEAT": 1, "SHEEP": 1},
}

# Acceptance on a human-like table (the 49-player lab study, docs/TRADING.md section 3)
HUMAN_PLAN_FITTING, HUMAN_PLAN_BREAKING = 0.72, 0.22
TABLES = ("open", "human")


@dataclass(frozen=True)
class Dials:
    """How a Trader trades. Five dials are tuned from game outcomes; `table` is a setting."""

    caution: float = 1.0       # how much a leader's gain counts against mine
    push: float = 0.5          # how readily I ask 2-for-1 when I hold what others lack
    desperation: float = 0.5   # how readily I give 2-for-1 to complete a build now
    min_value: float = 2.0     # how good a trade must be (F-score units) to offer or accept it
    max_offers: int = 2        # offers per turn
    team_up: float = 0.5       # how much I value helping a trailing player against a clear leader
    table: str = "open"        # "open": accept whatever my judgment approves; "human": lab-study rates

    def __post_init__(self):
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name == "table":
                if value not in TABLES:
                    raise ValueError(f"table must be one of {TABLES}")
            elif f.name == "max_offers":
                object.__setattr__(self, f.name, int(value))
            else:
                object.__setattr__(self, f.name, float(value))

    def name(self) -> str:
        """The bot's name in the game tables, e.g. T(caution=1.0,...,table=open)."""
        return "T(" + ",".join(f"{f.name}={getattr(self, f.name)}" for f in fields(self)) + ")"


def cards_short(hand: dict[str, int]) -> int:
    """How many cards I'm missing for the nearest build (road, settlement, city or development card)."""
    return min(sum(max(n - hand.get(r, 0), 0) for r, n in cost.items()) for cost in COSTS.values())


_SCORE = base_fn(DEFAULT_WEIGHTS)


def position_score(game, color) -> float:
    """F's own score of a player's position."""
    return _SCORE(game, color)


def _index(game, color) -> int:
    return game.state.color_to_index[color]


def hand_of(game, color) -> dict[str, int]:
    i = _index(game, color)
    return {r: game.state.player_state[f"P{i}_{r}_IN_HAND"] for r in CT_RESOURCES}


def _set_hand(game, color, hand: dict[str, int]) -> None:
    i = _index(game, color)
    for r in CT_RESOURCES:
        game.state.player_state[f"P{i}_{r}_IN_HAND"] = hand.get(r, 0)


def after_trade(hand: dict[str, int], gives: dict[str, int], gets: dict[str, int]) -> dict[str, int]:
    return {r: hand.get(r, 0) - gives.get(r, 0) + gets.get(r, 0) for r in CT_RESOURCES}


def gain(game, color, gives: dict[str, int], gets: dict[str, int], hand: dict[str, int] | None = None) -> float:
    """F's score after giving `gives` and getting `gets`, minus before, on a copy of the game.

    With `hand`, the player is judged as if holding that hand (my estimate of
    someone else's). Returns -inf if the hand can't pay `gives`. Never changes `game`.
    """
    copy = game.copy()
    if hand is not None:
        _set_hand(copy, color, hand)
    start = hand_of(copy, color)
    end = after_trade(start, gives, gets)
    if min(end.values()) < 0:
        return float("-inf")
    before = position_score(copy, color)
    _set_hand(copy, color, end)
    return position_score(copy, color) - before


def weight(my_vp: int, partner_vp: int, leader_vp: int | None, dials: Dials) -> float:
    """How much the partner's gain counts against mine (below 0: it counts for me)."""
    w = dials.caution * max(0, partner_vp - my_vp + 3) / 5
    if leader_vp is not None:
        w -= dials.team_up * max(0, leader_vp - partner_vp - 1) / 5
    return w


def _could_take(game, partner, leader, hand: dict[str, int]) -> tuple[bool, bool]:
    """Could the partner, holding `hand`, take Longest Road / Largest Army from the leader?"""
    ps, p, lead = game.state.player_state, _index(game, partner), _index(game, leader)
    road = bool(ps[f"P{lead}_HAS_ROAD"]) and (
        ps[f"P{p}_LONGEST_ROAD_LENGTH"] + min(hand.get("WOOD", 0), hand.get("BRICK", 0))
        > ps[f"P{lead}_LONGEST_ROAD_LENGTH"]
    )
    army = bool(ps[f"P{lead}_HAS_ARMY"]) and (
        ps[f"P{p}_PLAYED_KNIGHT"] + 1 > ps[f"P{lead}_PLAYED_KNIGHT"]
        and all(hand.get(r, 0) >= n for r, n in COSTS["dev"].items())
    )
    return road, army


def swing(game, partner, leader, hand_before: dict[str, int], hand_after: dict[str, int]) -> bool:
    """Does the trade NEWLY let the partner take Longest Road or Largest Army from the leader?

    A reading of the board ("this gets them Longest Road"), not a search.
    """
    road_before, army_before = _could_take(game, partner, leader, hand_before)
    road_after, army_after = _could_take(game, partner, leader, hand_after)
    return (road_after and not road_before) or (army_after and not army_before)


def leader_of(game, me, partner):
    """The other player (not me, not the partner) with the most visible points."""
    others = [c for c in game.state.colors if c not in (me, partner)]
    return max(others, key=lambda c: get_visible_victory_points(game.state, c))


def trade_value(game, me, partner, my_gives: dict[str, int], my_gets: dict[str, int],
                partner_hand: dict[str, int], dials: Dials) -> float:
    """How good a trade is for me: my gain, minus the weighted partner's gain, plus any swing bonus."""
    vp = lambda c: get_visible_victory_points(game.state, c)  # noqa: E731
    leader = leader_of(game, me, partner)
    w = weight(vp(me), vp(partner), vp(leader), dials)
    theirs = gain(game, partner, my_gets, my_gives, hand=partner_hand)
    if theirs == float("-inf"):
        theirs = 0.0  # by my estimate they can't pay; whether they can is checked separately
    bonus = 0.0
    if vp(leader) - vp(partner) >= 2:
        after = after_trade(partner_hand, my_gets, my_gives)
        if swing(game, partner, leader, partner_hand, after):
            bonus = dials.team_up * SWING_UNITS
    return gain(game, me, my_gives, my_gets) - w * theirs + bonus


def acceptance_chance(dials: Dials, hand_before: dict[str, int], hand_after: dict[str, int]) -> float:
    """The chance of accepting an offer my judgment approves: always on an open table;
    on a human-like table, 72% if it moves me toward a build, else 22%."""
    if dials.table == "open":
        return 1.0
    return HUMAN_PLAN_FITTING if cards_short(hand_after) < cards_short(hand_before) else HUMAN_PLAN_BREAKING
