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
from dataclasses import dataclass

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


def steal_gain(game: Game, thief: Color, victim_hand: Hand, thief_hand: Hand | None = None) -> float:
    """What a random card from `victim_hand` is worth to the thief, on average. `thief_hand`: the thief's
    hand as the judge sees it (pass it whenever the thief isn't the judge, or the thief's real hand leaks)."""
    held = _cards(victim_hand)
    if not held:
        return 0.0
    return sum(card_value(game, thief, c, thief_hand) for c in held) / len(held)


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
    value = steal_gain(game, mover, hands[victim], hands[mover]) if victim is not None else 0.0
    for other in game.state.colors:
        if other == mover:
            continue
        w = weight(vp(mover), vp(other), vp(leader_of(game, mover, other)), dials)
        value += w * robber_cost(game, other, action, hands[other])
    return value - robber_cost(game, mover, action, hands[mover])


class Valuer:
    """The same numbers as robber_cost and robber_value, remembered for one decision (one position, one
    view of the hands), so trying many robber moves stays fast."""

    def __init__(self, game: Game, hands: dict[Color, Hand], dials: Dials):
        self.game, self.hands, self.dials = game, hands, dials
        self._memo: dict[tuple, float] = {}

    def _remember(self, key: tuple, work) -> float:
        if key not in self._memo:
            self._memo[key] = work()
        return self._memo[key]

    def card_value(self, color: Color, card: str) -> float:
        return self._remember(("card", color, card), lambda: card_value(self.game, color, card, self.hands[color]))

    def steal_cost(self, color: Color) -> float:
        return self._remember(("lose", color), lambda: steal_cost(self.game, color, self.hands[color]))

    def steal_gain(self, thief: Color, victim: Color) -> float:
        return self._remember(("steal", thief, victim),
                              lambda: steal_gain(self.game, thief, self.hands[victim], self.hands[thief]))

    def block_cost(self, color: Color, coordinate) -> float:
        return self._remember(("block", color, coordinate), lambda: BLOCK_ROLLS * sum(
            rate * self.card_value(color, r) for r, rate in hex_production(self.game, color, coordinate).items()))

    def robber_cost(self, color: Color, action: Action) -> float:
        cost = self.block_cost(color, _hex(action))
        return cost + (self.steal_cost(color) if _victim(action) == color else 0.0)

    def _weight(self, mover: Color, other: Color) -> float:
        def work():
            vp = lambda c: get_visible_victory_points(self.game.state, c)  # noqa: E731
            return weight(vp(mover), vp(other), vp(leader_of(self.game, mover, other)), self.dials)
        return self._remember(("weight", mover, other), work)

    def robber_value(self, mover: Color, action: Action) -> float:
        victim = _victim(action)
        value = self.steal_gain(mover, victim) if victim is not None else 0.0
        for other in self.game.state.colors:
            if other != mover:
                value += self._weight(mover, other) * self.robber_cost(other, action)
        return value - self.robber_cost(mover, action)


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


# --- The table chat -------------------------------------------------------------------

DEALS = ("no_block_card", "no_steal_card", "no_block_favor", "no_steal_favor")
SIDES = ("spare", "pay", "favor")  # the robber player's promise; a card owed; a favor owed
RESULTS = ("kept", "broken", "could_not_pay", "lapsed")
EVENT_KEYS = ("event", "deal", "color", "partner", "card", "card_given", "coordinate", "result")


@dataclass
class Promise:
    """One agreed deal. The creditor (who posted) promises to spare the debtor; the debtor owes a card
    (card deals, side "pay") or the same favor on its next robber move (favor deals, kept in `pay`)."""

    deal: str
    creditor: Color
    debtor: Color
    card: str | None
    coordinate: object = None  # the hex, for no steal
    card_given: str | None = None
    spare: str = "open"
    pay: str = "open"

    @property
    def is_card(self) -> bool:
        return self.deal.endswith("_card")


class TableChat:
    """One game's chat, read by every player. Deals are posted and answered here, every promise and how it
    ended is kept here, and every event is handed to the recorder (`drain`)."""

    def __init__(self):
        self.dealers: dict[Color, object] = {}
        self.promises: list[Promise] = []
        self.pending_payment: Promise | None = None
        self._events: list[dict] = []

    def join(self, player) -> None:
        if player.dials.deals == 1:
            self.dealers[player.color] = player

    def note(self, event: dict) -> None:
        self._events.append({key: event.get(key) for key in EVENT_KEYS})

    def drain(self) -> list[dict]:
        events, self._events = self._events, []
        return events

    def post(self, game, robber: Color, deal: str, card: str | None, coordinate, open_to) -> list[Color]:
        """Post a deal and ask the dealers it's open to, in seating order. Returns who agreed."""
        self.note({"event": "post", "deal": deal, "color": robber, "card": card, "coordinate": coordinate})
        agreers = []
        for color in game.state.colors:
            if color == robber or color not in open_to or color not in self.dealers:
                continue
            agreed = bool(self.dealers[color].answer_post(game, robber, deal, card, coordinate))
            self.note({"event": "answer", "deal": deal, "color": color, "partner": robber, "card": card,
                       "coordinate": coordinate, "result": "agreed" if agreed else "declined"})
            if agreed:
                agreers.append(color)
                self.promises.append(Promise(deal, robber, color, card, coordinate))
        return agreers

    def settle(self, game, promise: Promise, side: str, result: str, coordinate=None) -> None:
        """How one side of a promise ended. A broken promise starts a grudge in the wronged player."""
        if side not in SIDES or result not in RESULTS:
            raise ValueError(f"unknown side {side!r} or result {result!r}")
        if side == "spare":
            promise.spare = result
            promiser, other = promise.creditor, promise.debtor
        else:
            promise.pay = result
            promiser, other = promise.debtor, promise.creditor
        self.note({"event": side, "deal": promise.deal, "color": promiser, "partner": other, "card": promise.card,
                   "card_given": promise.card_given, "coordinate": coordinate or promise.coordinate,
                   "result": result})
        if result == "broken" and other in self.dealers:
            self.dealers[other].start_grudge(game, promiser)

    def payments_due(self, creditor: Color) -> list[Promise]:
        return [p for p in self.promises
                if p.is_card and p.creditor == creditor and p.spare == "kept" and p.pay == "open"]

    def favors_owed(self, debtor: Color) -> list[Promise]:
        return [p for p in self.promises
                if not p.is_card and p.debtor == debtor and p.spare == "kept" and p.pay == "open"]

    def end_game(self, game) -> None:
        """Promises still open when the game ends lapse. A debt exists only once the spare was kept."""
        for p in self.promises:
            if p.spare == "open":
                self.settle(game, p, "spare", "lapsed")
            elif p.spare == "kept" and p.pay == "open":
                self.settle(game, p, "pay" if p.is_card else "favor", "lapsed")
