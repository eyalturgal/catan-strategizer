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

import random
import re
from collections.abc import Callable
from dataclasses import dataclass, fields

from catanatron import Action, ActionType, Color
from catanatron.models.enums import ActionPrompt
from catanatron.players.value import DEFAULT_WEIGHTS, ValueFunctionPlayer, base_fn
from catanatron.state_functions import get_visible_victory_points, player_has_rolled

from catan.sim.tracker import CT_RESOURCES, CardTracker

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
DEAL_FIELDS = ("deals", "honesty", "grudge", "long_grudge", "post_min", "agree_min")


@dataclass(frozen=True)
class Dials:
    """How a Trader trades. Six dials are tuned from game outcomes; `table` is a setting.

    Robber deals (part 2, docs/superpowers/specs/2026-12-12-robber-deals-design.md):
    off unless `deals` is 1. `honesty`, `grudge` and `long_grudge` describe the
    table and are never tuned; `post_min` and `agree_min` are tuned. post_min=-inf
    posts on every robber move where a post is possible; agree_min=inf never agrees.
    """

    caution: float = 1.0       # how much a leader's gain counts against mine
    push: float = 0.5          # how readily I ask 2-for-1 when I hold what others lack
    desperation: float = 0.5   # how readily I give 2-for-1 to complete a build now
    min_value: float = 2.0     # how good a trade must be (F-score units) to offer or accept it
    max_offers: int = 2        # offers per turn
    team_up: float = 0.5       # how much I value helping a trailing player against a clear leader
    table: str = "open"        # "open": accept whatever my judgment approves; "human": lab-study rates
    deals: int = 0             # 1: make and answer robber deals
    honesty: float = 0.9       # chance of keeping a promise when breaking it would gain something
    grudge: int = 1            # 1: a cheated player aims the robber at the cheater and stops dealing with them
    long_grudge: float = 0.1   # chance a grudge lasts all game (robber every time, no trades)
    post_min: float = 2.0      # how much a deal must gain (F hand units) to be worth posting
    agree_min: float = 2.0     # how much a deal must save me (F hand units) to agree

    def __post_init__(self):
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name == "table":
                if value not in TABLES:
                    raise ValueError(f"table must be one of {TABLES}")
            elif f.name == "max_offers":
                object.__setattr__(self, f.name, int(value))
            elif f.name in ("deals", "grudge"):
                if value not in (0, 1):
                    raise ValueError(f"{f.name} must be 0 or 1")
                object.__setattr__(self, f.name, int(value))
            elif f.name in ("honesty", "long_grudge"):
                if not 0 <= float(value) <= 1:
                    raise ValueError(f"{f.name} must be between 0 and 1")
                object.__setattr__(self, f.name, float(value))
            else:
                object.__setattr__(self, f.name, float(value))

    def name(self) -> str:
        """The bot's name in the game tables, e.g. T(caution=1.0,...,table=open).

        The deal settings appear only when deals are on, so a Trader without
        deals keeps the name it had before deals existed."""
        shown = [f for f in fields(self) if self.deals or f.name not in DEAL_FIELDS]
        return "T(" + ",".join(f"{f.name}={getattr(self, f.name)}" for f in shown) + ")"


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
                partner_hand: dict[str, int], dials: Dials, my_hand: dict[str, int] | None = None) -> float:
    """How good a trade is for me: my gain, minus the weighted partner's gain, plus any swing bonus.

    `my_hand` is for judging from someone else's side: their hand as I estimate it.
    """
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
    return gain(game, me, my_gives, my_gets, hand=my_hand) - w * theirs + bonus


def closeness(hand: dict[str, int]) -> float:
    """How close a hand is to a settlement and a city, the way F measures it (its "hand synergy",
    in catanatron/players/value.py): 1 means both are complete, 0 means none of their cards held.
    A city's distance is the missing wheat (of 2) and ore (of 3) over 5; a settlement's, the
    missing wood, brick, sheep and wheat (1 each) over 4."""
    city = (max(2 - hand.get("WHEAT", 0), 0) + max(3 - hand.get("ORE", 0), 0)) / 5
    settlement = sum(max(1 - hand.get(r, 0), 0) for r in ("WOOD", "BRICK", "SHEEP", "WHEAT")) / 4
    return (2 - city - settlement) / 2


def acceptance_chance(dials: Dials, hand_before: dict[str, int], hand_after: dict[str, int]) -> float:
    """The chance of accepting an offer my judgment approves: always on an open table; on a
    human-like table, 72% if it brings me closer to a settlement or city (F's measure), else 22%."""
    if dials.table == "open":
        return 1.0
    return HUMAN_PLAN_FITTING if closeness(hand_after) > closeness(hand_before) else HUMAN_PLAN_BREAKING


# --- The bot -------------------------------------------------------------------------

def _counts(gives: dict[str, int], gets: dict[str, int]) -> tuple[int, ...]:
    """An offer as Catanatron's 10 counts: 5 given, then 5 asked."""
    return tuple(gives.get(r, 0) for r in CT_RESOURCES) + tuple(gets.get(r, 0) for r in CT_RESOURCES)


def _split(counts) -> tuple[dict[str, int], dict[str, int]]:
    """Catanatron's 10 counts back into (given, asked) by the offerer."""
    gives = {r: n for r, n in zip(CT_RESOURCES, counts[:5]) if n}
    gets = {r: n for r, n in zip(CT_RESOURCES, counts[5:10]) if n}
    return gives, gets


class Trader(ValueFunctionPlayer):
    """F, plus trading with judgment. Every non-trade move is F's own choice."""

    def __init__(self, color: Color, dials: Dials = Dials()):
        super().__init__(color)
        self.dials = dials
        self.tracker = CardTracker(color)
        self._rng: random.Random | None = None
        self._turn = None
        self._offers_made = 0
        self._tried: set[tuple[int, ...]] = set()
        self._nothing_at = None  # (turn, my hand) when no good offer was found
        self.chat = None  # the game's TableChat (robber deals); the runner hands it over

    def after_move(self, game, setup) -> None:
        self.tracker.update(game)

    def join_chat(self, chat) -> None:
        self.chat = chat
        chat.join(self)

    def _random(self, game) -> random.Random:
        if self._rng is None:
            self._rng = random.Random(f"trader:{game.seed}:{self.color.value}")
        return self._rng

    def _chance(self, game, p: float) -> bool:
        """True with chance p, from the Trader's own stream (no draw when p is 0 or 1)."""
        return p >= 1 or (p > 0 and self._random(game).random() < p)

    def decide(self, game, playable_actions):
        state = game.state
        if state.current_prompt == ActionPrompt.DECIDE_TRADE:
            return self._answer(game, playable_actions)
        if state.current_prompt == ActionPrompt.DECIDE_ACCEPTEES:
            return self._choose(game, playable_actions)
        if (state.current_prompt == ActionPrompt.PLAY_TURN and state.current_color() == self.color
                and player_has_rolled(state, self.color)):
            offer = self._offer(game)
            if offer is not None:
                return offer
        return super().decide(game, playable_actions)

    # Answering an offer
    def _answer(self, game, playable_actions):
        state = game.state
        reject = next(a for a in playable_actions if a.action_type == ActionType.REJECT_TRADE)
        accept = next((a for a in playable_actions if a.action_type == ActionType.ACCEPT_TRADE), None)
        offerer = state.colors[state.current_trade[10]]
        if offerer == self.color or accept is None:
            return reject  # my own offer (engine bug, TRADING.md 7a), or I can't pay
        their_gives, their_gets = _split(state.current_trade)
        mine = hand_of(game, self.color)
        value = trade_value(game, self.color, offerer, their_gets, their_gives, self.tracker.estimate(offerer),
                            self.dials)
        chance = acceptance_chance(self.dials, mine, after_trade(mine, their_gets, their_gives))
        if value > self.dials.min_value and self._chance(game, chance):
            return accept
        return reject

    # Choosing among those who accepted my offer
    def _choose(self, game, playable_actions):
        confirms = [a for a in playable_actions if a.action_type == ActionType.CONFIRM_TRADE]
        cancel = next(a for a in playable_actions if a.action_type == ActionType.CANCEL_TRADE)
        best, best_key = None, None
        for action in confirms:
            partner = action.value[10]
            gives, gets = _split(action.value)
            value = trade_value(game, self.color, partner, gives, gets, self.tracker.estimate(partner), self.dials)
            key = (value, -get_visible_victory_points(game.state, partner))
            if best_key is None or key > best_key:
                best, best_key = action, key
        if best is not None and best_key[0] > self.dials.min_value:
            return best
        return cancel

    # Making an offer
    def _acceptors(self, game, gives: dict[str, int], gets: dict[str, int]) -> list:
        """Opponents who, by my estimate, hold what I ask and would judge the trade worth taking."""
        mine = hand_of(game, self.color)
        found = []
        for other in game.state.colors:
            if other == self.color:
                continue
            theirs = self.tracker.estimate(other)
            if any(theirs.get(r, 0) < n for r, n in gets.items()):
                continue
            if trade_value(game, other, self.color, gets, gives, mine, self.dials, my_hand=theirs) > self.dials.min_value:
                found.append(other)
        return found

    def _best_value(self, game, gives, gets, acceptors) -> float:
        return max(trade_value(game, self.color, o, gives, gets, self.tracker.estimate(o), self.dials)
                   for o in acceptors)

    def _offer(self, game):
        state, d = game.state, self.dials
        if state.num_turns != self._turn:
            self._turn, self._offers_made, self._tried = state.num_turns, 0, set()
        if self._offers_made >= d.max_offers:
            return None
        mine = hand_of(game, self.color)
        look = (state.num_turns, tuple(mine.values()))
        if look == self._nothing_at:
            return None

        options = []  # (value, gives, gets)
        unmet = []    # 1-for-1 swaps worth making that nobody would take
        others = [c for c in state.colors if c != self.color]
        for give in CT_RESOURCES:
            if mine[give] < 1:
                continue
            for get in CT_RESOURCES:
                if get == give or _counts({give: 1}, {get: 1}) in self._tried:
                    continue
                gives, gets = {give: 1}, {get: 1}
                if gain(game, self.color, gives, gets) <= d.min_value:
                    continue
                acceptors = self._acceptors(game, gives, gets)
                if not acceptors:
                    unmet.append((give, get))
                    continue
                # Push: what I give is scarce at the table, so ask 2
                lacking = sum(self.tracker.estimate(o).get(give, 0) == 0 for o in others)
                if lacking >= 2 and self._chance(game, d.push):
                    two = {get: 2}
                    if _counts(gives, two) not in self._tried:
                        pushed = self._acceptors(game, gives, two)
                        if pushed:
                            gets, acceptors = two, pushed
                options.append((self._best_value(game, gives, gets, acceptors), gives, gets))

        if not options:
            # Desperation: give 2 for 1 when that completes a build right now
            for give, get in unmet:
                after = after_trade(mine, {give: 2}, {get: 1})
                if mine[give] < 2 or not (cards_short(after) == 0 < cards_short(mine)):
                    continue
                gives, gets = {give: 2}, {get: 1}
                if _counts(gives, gets) in self._tried or not self._chance(game, d.desperation):
                    continue
                acceptors = self._acceptors(game, gives, gets)
                if acceptors:
                    options.append((self._best_value(game, gives, gets, acceptors), gives, gets))

        options = [o for o in options if o[0] > d.min_value]
        if not options:
            self._nothing_at = look
            return None
        _, gives, gets = max(options, key=lambda o: o[0])
        counts = _counts(gives, gets)
        self._tried.add(counts)
        self._offers_made += 1
        return Action(self.color, ActionType.OFFER_TRADE, counts)


def trader_bot(dials: Dials) -> Callable[[Color], Trader]:
    """A bot factory for the runner: a Trader with these dials, named after them."""

    def make(color: Color) -> Trader:
        return Trader(color, dials)

    make.name = dials.name()
    return make


_SPEC = re.compile(r"T\((.*)\)")


def parse_bot(spec: str):
    """A bot from its spec: "T" or "T(caution=0.5,...)" make a Trader; anything else ("F", "AB") is a Catanatron code."""
    if spec == "T":
        return trader_bot(Dials())
    match = _SPEC.fullmatch(spec)
    if not match:
        return spec
    names = {f.name for f in fields(Dials)}
    settings = {}
    for part in filter(None, match.group(1).split(",")):
        key, _, value = part.partition("=")
        if key not in names:
            raise ValueError(f"unknown trading dial {key!r}; dials: {sorted(names)}")
        settings[key] = value if key == "table" else float(value)
    return trader_bot(Dials(**settings))
