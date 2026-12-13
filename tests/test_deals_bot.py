"""The Trader making robber deals, in single robber moves and in whole games (Phase 4 part 2).

Design: docs/superpowers/specs/2026-12-12-robber-deals-design.md. Games on the example board.
"""

from collections import Counter

import pytest
from catanatron import Action, ActionType, Game
from catanatron.models.enums import ActionPrompt

from catan.board.examples import EXAMPLE_BOARD
from catan.board.grid import HEX_CORNERS
from catan.sim.deals import Promise, TableChat, best_robber, hex_production, sandbox, touches
from catan.sim.recorder import record_game
from catan.sim.runner import COLORS
from catan.sim.trader import Dials, Trader, _set_hand, hand_of, parse_bot
from catan.sim.translate import to_catanatron_map

DEALER = "T(deals=1)"


def play(bots, seed):
    return record_game(EXAMPLE_BOARD, [parse_bot(b) for b in bots], seed, "example", "t")


def rows(rec, **match):
    return [r for r in rec.tables["deals"] if all(r[k] == v for k, v in match.items())]


def trader_at(game, color, dials=Dials(deals=1)) -> Trader:
    """A dealing Trader for one robber moment, counting cards perfectly (a stand-in for its tracker)."""
    trader = Trader(color, dials)
    trader.tracker.estimate = lambda c: hand_of(game, c)
    trader.join_chat(TableChat())
    return trader


class FakeDealer:
    def __init__(self, color, agree=True):
        self.color, self.dials, self.agree, self.grudges = color, Dials(deals=1), agree, []

    def answer_post(self, game, robber, deal, card, coordinate):
        return self.agree

    def start_grudge(self, game, cheater):
        self.grudges.append(cheater)


@pytest.fixture(scope="module")
def dealer_games():
    return [play([DEALER] * 4, seed) for seed in (1, 2, 3)]


def test_dealers_post_and_agree(dealer_games):
    assert any(rows(rec, event="post") for rec in dealer_games)
    assert any(rows(rec, event="answer", result="agreed") for rec in dealer_games)


def test_with_full_honesty_no_promise_is_broken():
    for seed in (1, 2, 3):
        assert not rows(play(["T(deals=1,honesty=1)"] * 4, seed), result="broken")


def test_with_no_honesty_some_promise_breaks():
    assert any(rows(play(["T(deals=1,honesty=0)"] * 4, seed), result="broken") for seed in range(1, 6))


def test_kept_no_block_spares_every_agreer(dealer_games):
    checked = 0
    for rec in dealer_games:
        builds = [m for m in rec.tables["moves"] if m["type"] in ("build_settlement", "build_city")]
        for r in rows(rec, event="spare", result="kept"):
            if not r["deal"].startswith("no_block"):
                continue
            corners = {m["corner"] for m in builds if m["seat"] == r["partner_seat"] and m["move"] < r["move"]}
            assert not corners & set(HEX_CORNERS[r["hex"]])
            checked += 1
    assert checked


def test_only_dealers_answer():
    for seed in (1, 2):
        rec = play(["F", "T", DEALER, DEALER], seed)
        game = rec.tables["games"][0]
        dealers = {s for s in range(1, 5) if "deals=1" in game[f"bot_{s}"]}
        assert {r["seat"] for r in rows(rec, event="answer")} <= dealers
        assert {r["seat"] for r in rows(rec, event="post")} <= dealers


def test_never_agree_and_always_post():
    rec = play(["T(deals=1,post_min=-inf,agree_min=inf)"] * 4, 1)
    robber_moves = [m for m in rec.tables["moves"] if m["type"] == "move_robber"]
    assert robber_moves
    assert len(rows(rec, event="post")) == len(robber_moves)
    assert not rows(rec, result="agreed")


def test_answers_use_the_real_hand(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    me = next(c for c in g.state.colors if c != robber)
    missing = next(r for r, n in hand_of(g, me).items() if n == 0)
    trader = trader_at(g, me, Dials(deals=1, agree_min=float("-inf")))
    assert trader.answer_post(g, robber, "no_block_card", missing, None) is False


def test_a_grudge_aims_the_robber_and_is_spent(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    start = g.state.random.getstate()
    plain = best_robber(sandbox(g), robber, g.playable_actions)
    cheater = next(o for o in g.state.colors if o != robber and not touches(g, o, plain)
                   and any(sum(hex_production(g, o, a.value[0]).values()) > 0 for a in g.playable_actions))
    for kind, left in (("short", {}), ("long", {cheater: "long"})):
        trader = trader_at(g, robber)
        trader.grudges[cheater] = kind
        action = trader._robber(g, g.playable_actions)
        g.state.random.setstate(start)
        assert sum(hex_production(g, cheater, action.value[0]).values()) > 0
        assert trader.grudges == left


def test_when_no_move_can_keep_the_promise_it_lapses(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    opponents = [c for c in g.state.colors if c != robber]
    trader = trader_at(g, robber)
    fakes = [FakeDealer(c) for c in opponents]
    for fake in fakes:
        trader.chat.join(fake)
    trader.chat.post(g, robber, "no_block_favor", None, None, opponents)
    touching = [a for a in g.playable_actions if any(touches(g, o, a) for o in opponents)]
    start = g.state.random.getstate()
    action = trader._keep_word(g, touching, trader.chat.promises, None)
    g.state.random.setstate(start)
    assert action in touching
    assert [p.spare for p in trader.chat.promises] == ["lapsed"] * 3
    assert all(f.grudges == [] for f in fakes)


# --- Payments and long grudges (task 6) -------------------------------------------------

def test_kept_payments_match_trades(dealer_games):
    checked = 0
    for rec in dealer_games:
        trades = [m for m in rec.tables["moves"] if m["type"] == "confirm_trade"]
        for r in rows(rec, event="pay", result="kept"):
            assert any(m["seat"] == r["partner_seat"] and m["partner_seat"] == r["seat"] and m["turn"] == r["turn"]
                       and m["move"] > r["move"] and m["trade_give"] == r["card_given"] and m["trade_get"] == r["card"]
                       for m in trades)
            checked += 1
    assert checked


def test_payments_come_after_the_roll(dealer_games):
    checked = 0
    for rec in dealer_games:
        rolls = [m for m in rec.tables["moves"] if m["type"] == "roll"]
        for r in rec.tables["deals"]:
            if r["event"] == "pay" and r["result"] != "lapsed":
                assert any(m["seat"] == r["partner_seat"] and m["turn"] == r["turn"] and m["move"] < r["move"]
                           for m in rolls)
                checked += 1
    assert checked


def trader_table(dials=Dials(deals=1)):
    traders = [Trader(c, dials) for c in COLORS]
    game = Game(traders, seed=1, catan_map=to_catanatron_map(EXAMPLE_BOARD))
    chat = TableChat()
    for trader in traders:
        trader.join_chat(chat)
    return game, chat, {t.color: t for t in traders}


def offer_to(game, offerer, counts):
    trade = (*counts, game.state.color_to_index[offerer])
    game.state.current_trade = trade
    game.state.current_prompt = ActionPrompt.DECIDE_TRADE
    return trade


def test_without_the_card_the_debtor_could_not_pay():
    game, chat, bots = trader_table()
    creditor, debtor = game.state.colors[0], game.state.colors[1]
    promise = Promise("no_block_card", creditor, debtor, "BRICK", card_given="WOOD", spare="kept")
    chat.promises.append(promise)
    chat.pending_payment = promise
    trade = offer_to(game, creditor, (1, 0, 0, 0, 0, 0, 1, 0, 0, 0))  # 1 wood for 1 brick
    reject = Action(debtor, ActionType.REJECT_TRADE, trade)
    assert bots[debtor].decide(game, [reject]) == reject  # no accept on offer: the debtor holds no brick
    assert promise.pay == "could_not_pay"
    assert all(bot.grudges == {} for bot in bots.values())


def test_a_long_grudge_refuses_trades(monkeypatch):
    import catan.sim.trader as trader

    monkeypatch.setattr(trader, "trade_value", lambda *a, **k: 100.0)
    game, chat, bots = trader_table()
    offerer, me = game.state.colors[0], game.state.colors[1]
    trade = offer_to(game, offerer, (0, 0, 0, 0, 1, 1, 0, 0, 0, 0))  # 1 ore for 1 wood
    accept, reject = Action(me, ActionType.ACCEPT_TRADE, trade), Action(me, ActionType.REJECT_TRADE, trade)
    bot = bots[me]
    assert bot.decide(game, [accept, reject]) == accept
    bot.grudges[offerer] = "short"
    assert bot.decide(game, [accept, reject]) == accept  # short grudges don't reach trades
    bot.grudges[offerer] = "long"
    assert bot.decide(game, [accept, reject]) == reject
    bot.tracker.estimate = lambda c: dict.fromkeys(("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE"), 3)
    assert offerer not in bot._acceptors(game, {"ORE": 1}, {"WOOD": 1})


def test_nothing_is_left_open_at_game_end(dealer_games):
    for rec in dealer_games:
        pair = lambda r, flip=False: (r["partner_seat"], r["seat"]) if flip else (r["seat"], r["partner_seat"])  # noqa: E731
        agreed = Counter(pair(r, flip=True) for r in rows(rec, event="answer", result="agreed"))  # (poster, agreer)
        spares = Counter(pair(r) for r in rows(rec, event="spare"))
        kept = Counter(pair(r) for r in rows(rec, event="spare", result="kept"))
        debts = Counter(pair(r, flip=True) for r in rec.tables["deals"] if r["event"] in ("pay", "favor"))
        assert agreed == spares
        assert kept == debts


# --- Review fixes ------------------------------------------------------------------------

def test_no_more_deals_with_a_cheater_after_a_short_grudge(robber_moment):
    g = robber_moment
    robber = g.state.current_color()
    me = next(c for c in g.state.colors if c != robber)
    trader = trader_at(g, me, Dials(deals=1, agree_min=float("-inf"), long_grudge=0))
    trader.chat.join(FakeDealer(robber))
    assert trader.answer_post(g, robber, "no_block_favor", None, None) is True
    assert robber in trader._deal_partners()
    trader.start_grudge(g, robber)
    trader.grudges = {}  # the short grudge was spent on a robber move
    assert trader.answer_post(g, robber, "no_block_favor", None, None) is False
    assert robber not in trader._deal_partners()


def test_no_payment_across_a_long_grudge():
    game, chat, bots = trader_table()
    creditor, debtor = game.state.colors[0], game.state.colors[1]
    _set_hand(game, creditor, {"WOOD": 2})
    _set_hand(game, debtor, {"BRICK": 2})
    owed = Promise("no_block_card", creditor, debtor, "BRICK", spare="kept")  # the creditor holds the grudge
    chat.promises.append(owed)
    bots[creditor].grudges[debtor] = "long"
    assert bots[creditor]._payment(game) is None
    assert owed.pay == "lapsed"
    bots[creditor].grudges = {}
    due = Promise("no_block_card", creditor, debtor, "BRICK", card_given="WOOD", spare="kept")  # the debtor does
    chat.promises.append(due)
    chat.pending_payment = due
    bots[debtor].grudges[creditor] = "long"
    trade = offer_to(game, creditor, (1, 0, 0, 0, 0, 0, 1, 0, 0, 0))
    accept, reject = Action(debtor, ActionType.ACCEPT_TRADE, trade), Action(debtor, ActionType.REJECT_TRADE, trade)
    assert bots[debtor].decide(game, [accept, reject]) == reject
    assert due.pay == "lapsed"
    assert bots[creditor].grudges == {}


def test_a_kept_no_steal_stays_on_the_posted_hex(shared_hex_moment):
    g = shared_hex_moment
    robber = g.state.current_color()
    victims = {}
    for a in g.playable_actions:
        if a.value[1] is not None:
            victims.setdefault(a.value[0], set()).add(a.value[1])
    coordinate, on_hex = next((xy, v) for xy, v in victims.items() if len(v) >= 2)
    debtor = sorted(on_hex, key=lambda c: c.value)[0]
    trader = trader_at(g, robber, Dials(deals=1, honesty=1))
    trader.chat.join(FakeDealer(debtor))
    trader.chat.post(g, robber, "no_steal_favor", None, coordinate, [debtor])
    start = g.state.random.getstate()
    action = trader._keep_word(g, g.playable_actions, trader.chat.promises, None)
    g.state.random.setstate(start)
    assert action.value[0] == coordinate and action.value[1] not in (None, debtor)
    assert trader.chat.promises[0].spare == "kept"
