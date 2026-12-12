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
        self.grudges: dict[Color, str] = {}  # cheater -> "short" or "long" (robber deals)
        self.cheaters: set[Color] = set()  # players I make no more deals with this game (robber deals)
        self._paying = None  # the deal payment I have on offer (robber deals)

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
        if state.current_prompt == ActionPrompt.MOVE_ROBBER and self.dials.deals and self.chat is not None:
            return self._robber(game, playable_actions)
        if state.current_prompt == ActionPrompt.DECIDE_TRADE:
            return self._answer(game, playable_actions)
        if state.current_prompt == ActionPrompt.DECIDE_ACCEPTEES:
            return self._choose(game, playable_actions)
        if (state.current_prompt == ActionPrompt.PLAY_TURN and state.current_color() == self.color
                and player_has_rolled(state, self.color)):
            if self.chat is not None and self.dials.deals:
                payment = self._payment(game)
                if payment is not None:
                    return payment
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
        if self.chat is not None and self.chat.pending_payment is not None:
            return self._answer_payment(game, self.chat.pending_payment, accept, reject)
        if offerer == self.color or accept is None or self.grudges.get(offerer) == "long":
            return reject  # my own offer (engine bug, TRADING.md 7a), I can't pay, or I won't deal with them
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
        if self._paying is not None:  # a deal payment: only the one who owes it
            promise, self._paying = self._paying, None
            self.chat.pending_payment = None
            return next((a for a in confirms if a.value[10] == promise.debtor), cancel)
        confirms = [a for a in confirms if self.grudges.get(a.value[10]) != "long"]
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
            if other == self.color or self.grudges.get(other) == "long":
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


    # --- Robber deals (part 2: docs/superpowers/specs/2026-12-12-robber-deals-design.md) -----
    # deals.py builds on this module, so it is imported where it's used.

    def _hands(self, game) -> dict:
        """Every hand as I see it: mine for real, the others from my card tracker."""
        return {c: hand_of(game, c) if c == self.color else self.tracker.estimate(c) for c in game.state.colors}

    @staticmethod
    def _breaks(game, deal: str, protected, action) -> bool:
        """Would this robber move break a promise (of this kind of deal) to spare `protected`?"""
        from catan.sim.deals import touches

        if deal.startswith("no_block"):
            return touches(game, protected, action)
        return action.value[1] == protected

    def _grudge_bonus(self, game):
        if not self.grudges:
            return None
        from catan.sim.deals import grudge_bonus

        cheaters = list(self.grudges)
        return lambda action: sum(grudge_bonus(game, c, action) for c in cheaters)

    def _robber(self, game, actions):
        """My robber move with deals on: the favors I owe, a deal to post, then keep or break my word."""
        from catan.sim.deals import best_robber

        bonus = self._grudge_bonus(game)
        allowed, owed, unkeepable = self._favors(game, list(actions), bonus)
        choice = None
        others = self._deal_partners()
        post = self._choose_post(game, allowed, bonus, others) if others else None
        if post is not None:
            start = len(self.chat.promises)
            self.chat.post(game, self.color, *post)
            promises = self.chat.promises[start:]
            if promises:
                choice = self._keep_word(game, allowed, promises, bonus)
        if choice is None:
            choice = best_robber(game, self.color, allowed, bonus)
        for p in owed:
            broken = self._breaks(game, p.deal, p.creditor, choice)
            result = "lapsed" if p in unkeepable else "broken" if broken else "kept"
            self.chat.settle(game, p, "favor", result, coordinate=choice.value[0])
        self.grudges = {c: kind for c, kind in self.grudges.items() if kind == "long"}
        return choice

    def _deal_partners(self) -> list:
        """The other dealers I still make deals with (never one who broke a promise to me, while grudges are on)."""
        return [c for c in self.chat.dealers if c != self.color and c not in self.cheaters]

    def _favors(self, game, actions, bonus):
        """The robber moves my owed favors allow: (allowed, owed, the favors no move can keep)."""
        from catan.sim.deals import best_robber, sandbox

        owed = self.chat.favors_owed(self.color)
        if not owed:
            return actions, [], []
        keeping = [a for a in actions if not any(self._breaks(game, p.deal, p.creditor, a) for p in owed)]
        if not keeping:
            return actions, owed, owed
        tempting = best_robber(sandbox(game), self.color, actions, bonus)
        if any(self._breaks(game, p.deal, p.creditor, tempting) for p in owed) and \
                not self._chance(game, self.dials.honesty):
            return actions, owed, []
        return keeping, owed, []

    def _keep_word(self, game, allowed, promises, bonus):
        """The robber move after others agreed: keep every promise, or (when breaking is tempting and my
        honesty fails) take the best move anyway. A promise no move can keep lapses."""
        from catan.sim.deals import best_robber, sandbox

        on_hex = [p.coordinate for p in promises if p.deal.startswith("no_steal")]  # no steal: that hex, another victim
        keeping = [a for a in allowed if not any(self._breaks(game, p.deal, p.debtor, a) for p in promises)
                   and all(a.value[0] == coordinate for coordinate in on_hex)]
        if not keeping:
            choice = best_robber(game, self.color, allowed, bonus)
            for p in promises:
                self.chat.settle(game, p, "spare", "lapsed", coordinate=choice.value[0])
            return choice
        tempting = best_robber(sandbox(game), self.color, allowed, bonus)
        tempted = any(self._breaks(game, p.deal, p.debtor, tempting) for p in promises)
        keep = not tempted or self._chance(game, self.dials.honesty)
        choice = best_robber(game, self.color, keeping if keep else allowed, bonus)
        for p in promises:
            result = "broken" if self._breaks(game, p.deal, p.debtor, choice) else "kept"
            self.chat.settle(game, p, "spare", result, coordinate=choice.value[0])
        return choice

    def _cheapest(self, game, mine: dict[str, int], asked: str) -> str | None:
        """The card I'd give for `asked`: the one whose loss costs me least (None if I hold no other card)."""
        held = [r for r in CT_RESOURCES if r != asked and mine.get(r, 0) > 0]
        if not held:
            return None
        return max(held, key=lambda r: gain(game, self.color, {r: 1}, {}))

    def _choose_post(self, game, allowed, bonus, others):
        """The deal to post (deal, card, hex, open to), or None. Judged in cards (deals.py)."""
        from catan.sim.deals import Valuer, best_robber, sandbox, touches

        state, d = game.state, self.dials
        hands = self._hands(game)
        valuer = Valuer(game, hands, d)
        box = sandbox(game)
        base = best_robber(box, self.color, allowed, bonus)
        vp = lambda c: get_visible_victory_points(state, c)  # noqa: E731
        open_block = [c for c in others if not all(vp(c) >= vp(x) + 2 for x in state.colors if x != c)]
        mine = hands[self.color]
        candidates = []  # (deal, card, hex, open to, card I'd give)
        for card in CT_RESOURCES:
            give = self._cheapest(game, mine, card)
            if give is not None:
                candidates.append(("no_block_card", card, None, open_block, give))
        candidates.append(("no_block_favor", None, None, open_block, None))
        coordinate, victim = base.value
        if victim in others and any(o not in (victim, self.color) and touches(game, o, base)
                                    and sum(hands[o].values()) > 0 for o in state.colors):
            for card in CT_RESOURCES:
                give = self._cheapest(game, mine, card)
                if give is not None:
                    candidates.append(("no_steal_card", card, coordinate, [victim], give))
            candidates.append(("no_steal_favor", None, coordinate, [victim], None))

        kept_moves: dict[tuple, object] = {}
        best, best_value = None, float("-inf")
        for deal, card, hex_, open_to, give in candidates:
            could = [c for c in open_to if card is None or hands[c].get(card, 0) > 0]
            if not could:
                continue
            expected = [c for c in could if self._would_agree(game, valuer, c, deal, card, base)]
            value = self._post_value(game, valuer, box, deal, card, give, expected, allowed, base, bonus,
                                     kept_moves)
            if value is None:
                continue
            worth_it = d.post_min == float("-inf") or (expected and value > d.post_min)
            if worth_it and value > best_value:
                best, best_value = (deal, card, hex_, open_to), value
        return best

    def _would_agree(self, game, valuer, other, deal, card, base) -> bool:
        """Would `other` agree, judged from my side (my estimate of their hand; my move as their guess)?"""
        from catan.sim.deals import touches

        if deal.startswith("no_block"):
            saved = valuer.robber_cost(other, base) if touches(game, other, base) else 0.0
        else:
            saved = valuer.steal_cost(other) if base.value[1] == other else 0.0
        if card is not None:
            cost = -gain(game, other, {card: 1}, {}, hand=valuer.hands[other])
        else:
            cost = self._favor_cost(game, valuer, other, self.color, deal)
        return saved - cost > self.dials.agree_min

    def _post_value(self, game, valuer, box, deal, card, give, expected, allowed, base, bonus, kept_moves):
        """What a post gains me if `expected` agree: their cards or favors, minus what sparing them costs.
        None if no robber move could keep the promise."""
        from catan.sim.deals import best_robber

        if not expected:
            return 0.0
        key = (deal.startswith("no_block"), frozenset(expected))
        if key not in kept_moves:
            keeping = [a for a in allowed if not any(self._breaks(game, deal, c, a) for c in expected)
                       and (deal.startswith("no_block") or a.value[0] == base.value[0])]
            kept_moves[key] = best_robber(box, self.color, keeping, bonus) if keeping else None
        kept = kept_moves[key]
        if kept is None:
            return None
        sparing = max(0.0, valuer.robber_value(self.color, base) - valuer.robber_value(self.color, kept))
        if card is not None:
            return len(expected) * gain(game, self.color, {give: 1}, {card: 1}) - sparing
        return sum(self._favor_value(game, valuer, c) for c in expected) - sparing

    def _favor_value(self, game, valuer, agreer) -> float:
        """A favor from `agreer`: what its worst robber move would cost me, times 1 in 3 (it has 3 targets)."""
        from catanatron.models.actions import robber_possibilities

        options = robber_possibilities(game.state, agreer)
        return max((valuer.robber_cost(self.color, a) for a in options), default=0.0) / 3

    def _favor_cost(self, game, valuer, agreer, poster, deal) -> float:
        """What owing `poster` a favor costs `agreer`: how much worse its best robber move gets right now
        if the poster is off limits (a stand-in for its next robber move)."""
        from catanatron.models.actions import robber_possibilities

        values = [(valuer.robber_value(agreer, a), a) for a in robber_possibilities(game.state, agreer)]
        if not values:
            return 0.0
        spared = [v for v, a in values if not self._breaks(game, deal, poster, a)]
        if not spared:
            return float("inf")
        return max(v for v, _ in values) - max(spared)

    def answer_post(self, game, robber, deal, card, coordinate) -> bool:
        """Agree to a posted deal? Only with the card in my real hand, and only if what it saves me beats
        what it costs by more than agree_min."""
        from catan.sim.deals import Valuer, predict_robber, touches

        if robber in self.cheaters:
            return False
        if card is not None and hand_of(game, self.color).get(card, 0) < 1:
            return False
        hands = self._hands(game)
        valuer = Valuer(game, hands, self.dials)
        if deal.startswith("no_block"):
            estimates = {c: h for c, h in hands.items() if c != self.color}
            predicted = predict_robber(game, robber, self.color, estimates)
            saved = valuer.robber_cost(self.color, predicted) if touches(game, self.color, predicted) else 0.0
        else:
            saved = valuer.steal_cost(self.color)  # a no steal post names the player about to be robbed
        if card is not None:
            cost = -gain(game, self.color, {card: 1}, {})
        else:
            cost = self._favor_cost(game, valuer, self.color, robber, deal)
        return saved - cost > self.dials.agree_min

    def _payment(self, game):
        """Collect a deal payment: offer my cheapest other card for the card I was promised. Only after the
        roll (decide calls this then), and apart from my ordinary offers."""
        if self._paying is not None:  # back at my turn: nobody accepted the last one
            self._paying = self.chat.pending_payment = None
        for promise in self.chat.payments_due(self.color):
            if self.grudges.get(promise.debtor) == "long":
                self.chat.settle(game, promise, "pay", "lapsed")  # I don't trade with them any more
                continue
            give = self._cheapest(game, hand_of(game, self.color), promise.card)
            if give is None:
                self.chat.settle(game, promise, "pay", "lapsed")  # nothing left to give: no gifts
                continue
            promise.card_given = give
            self._paying = self.chat.pending_payment = promise
            return Action(self.color, ActionType.OFFER_TRADE, _counts({give: 1}, {promise.card: 1}))
        return None

    def _answer_payment(self, game, promise, accept, reject):
        """A deal payment is on offer: only the one who owes it answers yes, if they keep their word."""
        if promise.debtor != self.color:
            return reject
        if self.grudges.get(promise.creditor) == "long":
            self.chat.settle(game, promise, "pay", "lapsed")  # I don't trade with them any more
            return reject
        if accept is None:
            self.chat.settle(game, promise, "pay", "could_not_pay")
            return reject
        tempted = gain(game, self.color, {promise.card: 1}, {promise.card_given: 1}) < 0
        if tempted and not self._chance(game, self.dials.honesty):
            self.chat.settle(game, promise, "pay", "broken")
            return reject
        self.chat.settle(game, promise, "pay", "kept")
        return accept

    def start_grudge(self, game, cheater) -> None:
        """Someone broke a promise to me: a grudge, long with chance long_grudge (a long one stays long)."""
        if not self.dials.grudge:
            return
        self.cheaters.add(cheater)
        long_ = self.grudges.get(cheater) == "long" or self._chance(game, self.dials.long_grudge)
        self.grudges[cheater] = "long" if long_ else "short"
        self.chat.note({"event": "grudge", "color": self.color, "partner": cheater, "result": self.grudges[cheater]})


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
