"""The Trader making robber deals, in single robber moves and in whole games (Phase 4 part 2).

Design: docs/superpowers/specs/2026-12-12-robber-deals-design.md. Games on the example board.
"""

import pytest

from catan.board.examples import EXAMPLE_BOARD
from catan.board.grid import HEX_CORNERS
from catan.sim.deals import TableChat, best_robber, hex_production, sandbox, touches
from catan.sim.recorder import record_game
from catan.sim.trader import Dials, Trader, hand_of, parse_bot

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
