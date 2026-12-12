"""Robber deals (Phase 4 part 2): settings, valuing robber moves, the table chat.

Design: docs/superpowers/specs/2026-12-12-robber-deals-design.md.
"""

import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
from catanatron import Action, ActionType
from catanatron.models.enums import CITY
from catanatron.models.map import number_probability
from catanatron.players.value import ValueFunctionPlayer

from catan.sim.deals import (Promise, TableChat, Valuer, best_robber, card_value, grudge_bonus, hex_production,
                             predict_robber, robber_cost, robber_value, sandbox, steal_cost, steal_gain, touches)
from catan.sim.runner import COLORS
from catan.sim.trader import Dials, _set_hand, hand_of, parse_bot

# Two games played before deals existed (2026-12-12). With deals off they must
# replay move for move. The hash needs PYTHONHASHSEED=0, so it runs apart.
FINGERPRINT = """
import hashlib, json
from catan.board.examples import EXAMPLE_BOARD
from catan.sim.recorder import record_game
from catan.sim.trader import parse_bot
def fp(bots, seed):
    rec = record_game(EXAMPLE_BOARD, [parse_bot(b) for b in bots], seed, "example", "t")
    moves = rec.tables["moves"]
    h = hashlib.sha256(json.dumps(moves, sort_keys=True, default=str).encode()).hexdigest()[:16]
    g = rec.tables["games"][0]
    print((len(moves), g["winner_seat"], g["rolls"], sum(m["type"] == "confirm_trade" for m in moves), h))
fp(["T"] * 4, 7)
fp(["F", "T", "T", "T"], 3)
"""


def test_games_with_deals_off_replay_exactly():
    out = subprocess.run([sys.executable, "-c", FINGERPRINT], capture_output=True, text=True,
                         env={**os.environ, "PYTHONHASHSEED": "0"}, check=True).stdout.split("\n")
    assert out[0] == "(355, 1, 57, 21, '2b83af716b4a2016')"
    assert out[1] == "(365, 4, 76, 9, 'b31d6ddd71fcaef5')"


OLD = "T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)"


def test_default_name_unchanged():
    assert Dials().name() == OLD and parse_bot("T").name == OLD
    assert parse_bot("T(deals=0,honesty=0.5)").name == OLD  # deal settings hidden while deals are off


def test_deal_settings_parse_and_name():
    bot = parse_bot("T(deals=1,honesty=0.7,post_min=-inf,agree_min=inf)")
    assert bot.name == OLD[:-1] + ",deals=1,honesty=0.7,grudge=1,long_grudge=0.1,post_min=-inf,agree_min=inf)"
    assert parse_bot(bot.name).name == bot.name


def test_bad_deal_settings():
    for spec in ("T(deals=2)", "T(grudge=0.5)"):
        with pytest.raises(ValueError, match="must be 0 or 1"):
            parse_bot(spec)
    for spec in ("T(honesty=1.5)", "T(long_grudge=-0.1)"):
        with pytest.raises(ValueError, match="must be between 0 and 1"):
            parse_bot(spec)


# --- Valuing robber moves (task 2) ----------------------------------------------------

def test_hex_production_counts_cities_twice(city_moment):
    g = city_moment
    c = next(c for c in g.state.colors if c != g.state.current_color() and g.state.buildings_by_color[c][CITY])
    node = g.state.buildings_by_color[c][CITY][0]
    coord, tile = next((xy, t) for xy, t in g.state.board.map.land_tiles.items()
                       if node in t.nodes.values() and t.resource is not None)
    weight = 0
    for n in set(tile.nodes.values()):
        building = g.state.board.buildings.get(n)
        if building and building[0] == c:
            weight += 2 if building[1] == CITY else 1
    assert weight >= 2
    assert hex_production(g, c, coord) == {tile.resource: pytest.approx(weight * number_probability(tile.number))}


def test_robber_cost_is_zero_for_a_player_it_misses(robber_moment):
    g = robber_moment
    missed = [(c, a) for a in g.playable_actions for c in g.state.colors if not touches(g, c, a)]
    assert missed
    assert all(robber_cost(g, c, a) == 0.0 for c, a in missed)


def test_robber_cost_adds_the_steal_for_the_victim(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    v = next(c for c in g.state.colors if c != robber and sum(hand_of(g, c).values()) > 0)
    coord = next(iter(g.state.board.map.land_tiles))
    robbed = Action(robber, ActionType.MOVE_ROBBER, (coord, v))
    spared = Action(robber, ActionType.MOVE_ROBBER, (coord, None))
    assert steal_cost(g, v) > 0
    assert robber_cost(g, v, robbed) - robber_cost(g, v, spared) == pytest.approx(steal_cost(g, v))


def test_best_robber_matches_f(robber_moment):
    g = robber_moment
    c = g.state.current_color()
    start = g.state.random.getstate()
    ours = best_robber(g, c, g.playable_actions)
    g.state.random.setstate(start)
    f = ValueFunctionPlayer(c).decide(g, g.playable_actions)
    g.state.random.setstate(start)
    assert ours == f


def test_grudge_bonus_steers_the_robber(robber_moment):
    g = robber_moment
    c = g.state.current_color()
    start = g.state.random.getstate()
    plain = best_robber(g, c, g.playable_actions)
    cheater = next(o for o in g.state.colors if o != c and not touches(g, o, plain)
                   and any(sum(hex_production(g, o, a.value[0]).values()) > 0 for a in g.playable_actions))
    g.state.random.setstate(start)
    aimed = best_robber(g, c, g.playable_actions, bonus=lambda a: grudge_bonus(g, cheater, a))
    g.state.random.setstate(start)
    assert sum(hex_production(g, cheater, aimed.value[0]).values()) > 0


def test_predict_robber_uses_estimates_not_real_hands(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    viewer = next(o for o in g.state.colors if o != robber)
    real = {o: hand_of(g, o) for o in g.state.colors}
    targets = {a.value[1] for a in g.playable_actions if a.value[1] is not None} - {viewer}
    assert targets
    for target in targets:
        estimates = {o: dict.fromkeys(real[o], 0) if o == target else real[o] for o in g.state.colors if o != viewer}
        assert predict_robber(g, robber, viewer, estimates).value[1] != target


def test_valuations_never_change_the_game(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    o = next(c for c in g.state.colors if c != robber)
    a = g.playable_actions[0]
    hands = {c: hand_of(g, c) for c in g.state.colors}

    def snapshot():
        return dict(g.state.player_state), g.state.board.robber_coordinate, g.state.random.getstate()

    before = snapshot()
    hex_production(g, o, a.value[0])
    card_value(g, o, "WOOD")
    steal_cost(g, o)
    steal_gain(g, robber, hands[o])
    robber_cost(g, o, a)
    robber_value(g, robber, a, hands, Dials())
    grudge_bonus(g, o, a)
    touches(g, o, a)
    predict_robber(g, robber, o, {c: hands[c] for c in g.state.colors if c != o})
    assert snapshot() == before


# --- The table chat (task 3) ---------------------------------------------------------

RED, BLUE, ORANGE, WHITE = COLORS
TABLE = SimpleNamespace(state=SimpleNamespace(colors=[RED, BLUE, ORANGE, WHITE]))  # seating order


class FakeDealer:
    def __init__(self, color, agree=False, deals=1):
        self.color, self.dials, self.agree = color, Dials(deals=deals), agree
        self.asked, self.grudges = [], []

    def answer_post(self, game, robber, deal, card, coordinate):
        self.asked.append((robber, deal, card))
        return self.agree

    def start_grudge(self, game, cheater):
        self.grudges.append(cheater)


def chat_with(*dealers) -> TableChat:
    chat = TableChat()
    for d in dealers:
        chat.join(d)
    return chat


def test_only_dealers_join():
    chat = chat_with(FakeDealer(RED), FakeDealer(BLUE, deals=0))
    assert set(chat.dealers) == {RED}


def test_post_asks_only_open_dealers_in_seat_order_and_records_answers():
    red, blue, orange, white = FakeDealer(RED), FakeDealer(BLUE, True), FakeDealer(ORANGE), FakeDealer(WHITE, True)
    chat = chat_with(red, blue, orange, white)
    agreers = chat.post(TABLE, RED, "no_block_card", "BRICK", None, [ORANGE, BLUE])
    assert agreers == [BLUE]
    assert blue.asked == orange.asked == [(RED, "no_block_card", "BRICK")] and white.asked == []
    events = chat.drain()
    assert [(e["event"], e["color"], e["result"]) for e in events] == [
        ("post", RED, None), ("answer", BLUE, "agreed"), ("answer", ORANGE, "declined")]
    assert [(p.creditor, p.debtor, p.card) for p in chat.promises] == [(RED, BLUE, "BRICK")]


def test_a_broken_promise_starts_a_grudge_for_the_wronged_player_only():
    red, blue = FakeDealer(RED), FakeDealer(BLUE, True)
    chat = chat_with(red, blue)
    first = chat.post(TABLE, RED, "no_block_card", "BRICK", None, [BLUE]) and chat.promises[0]
    chat.settle(TABLE, first, "spare", "broken")
    assert blue.grudges == [RED] and red.grudges == []
    second = chat.post(TABLE, RED, "no_block_card", "WOOD", None, [BLUE]) and chat.promises[1]
    chat.settle(TABLE, second, "spare", "kept")
    chat.settle(TABLE, second, "pay", "broken")
    assert red.grudges == [BLUE] and blue.grudges == [RED]


def test_payments_due_and_favors_owed_follow_the_promise():
    chat = chat_with(FakeDealer(RED), FakeDealer(BLUE, True))
    chat.post(TABLE, RED, "no_block_card", "BRICK", None, [BLUE])
    chat.post(TABLE, RED, "no_block_favor", None, None, [BLUE])
    card, favor = chat.promises
    assert chat.payments_due(RED) == [] and chat.favors_owed(BLUE) == []
    chat.settle(TABLE, card, "spare", "kept")
    chat.settle(TABLE, favor, "spare", "kept")
    assert chat.payments_due(RED) == [card] and chat.favors_owed(BLUE) == [favor]
    chat.settle(TABLE, card, "pay", "kept")
    chat.settle(TABLE, favor, "favor", "kept")
    assert chat.payments_due(RED) == [] and chat.favors_owed(BLUE) == []


def test_end_game_lapses_every_open_side():
    chat = chat_with(FakeDealer(RED), FakeDealer(BLUE, True), FakeDealer(ORANGE, True))
    chat.post(TABLE, RED, "no_block_card", "BRICK", None, [BLUE, ORANGE])
    unpaid, unspared = chat.promises
    chat.settle(TABLE, unpaid, "spare", "kept")
    chat.drain()
    chat.end_game(TABLE)
    assert (unpaid.spare, unpaid.pay) == ("kept", "lapsed")
    assert unspared.spare == "lapsed"
    assert sorted((e["event"], e["result"]) for e in chat.drain()) == [("pay", "lapsed"), ("spare", "lapsed")]


def test_drain_returns_each_event_once():
    chat = chat_with(FakeDealer(RED), FakeDealer(BLUE))
    chat.post(TABLE, RED, "no_block_favor", None, None, [BLUE])
    assert len(chat.drain()) == 2
    assert chat.drain() == []
    chat.note({"event": "grudge", "color": BLUE, "partner": RED, "result": "short"})
    (grudge,) = chat.drain()
    assert grudge["card"] is None and grudge["result"] == "short"


def test_the_valuer_gives_the_same_numbers(robber_moment):
    g = robber_moment
    hands = {c: hand_of(g, c) for c in g.state.colors}
    valuer = Valuer(g, hands, Dials())
    for a in g.playable_actions:
        for c in g.state.colors:
            assert valuer.robber_cost(c, a) == pytest.approx(robber_cost(g, c, a, hands[c]))
            assert valuer.robber_value(c, a) == pytest.approx(robber_value(g, c, a, hands, Dials()))


def test_judging_another_player_never_uses_their_real_hand(robber_moment):
    """Review fix: valuing a robber move for another player must use only the judge's view of the hands."""
    g = robber_moment
    robber = g.state.current_color()
    other = next(c for c in g.state.colors if c != robber)
    view = {c: hand_of(g, c) for c in g.state.colors}
    changed = sandbox(g)
    _set_hand(changed, other, {"WOOD": 0, "BRICK": 0, "SHEEP": 0, "WHEAT": 0, "ORE": 7})
    for a in g.playable_actions:
        assert Valuer(changed, view, Dials()).robber_value(other, a) == pytest.approx(
            Valuer(g, view, Dials()).robber_value(other, a))
        assert robber_value(changed, other, a, view, Dials()) == pytest.approx(robber_value(g, other, a, view, Dials()))
