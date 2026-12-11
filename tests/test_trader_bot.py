"""The Trader bot: offers, answers and partner choice, in real games.

Games with 4 Traders on the example board take a few seconds each.
"""

import pytest
from catanatron import Action, ActionType, Game
from catanatron.models.enums import ActionPrompt

from catan.board.examples import EXAMPLE_BOARD
from catan.sim.recorder import record_game
from catan.sim.runner import COLORS
from catan.sim.trader import Dials, Trader, parse_bot
from catan.sim.translate import to_catanatron_map


def play(bots, seed):
    return record_game(EXAMPLE_BOARD, [parse_bot(b) if isinstance(b, str) else b for b in bots], seed,
                       "example", "t")


def offers(rec):
    """(turn, seat, offer) for every offer: the offer is its 10 counts (5 given, 5 asked)."""
    moves, records = rec.tables["moves"], rec.game.state.action_records
    return [(m["turn"], m["seat"], tuple(r.action.value[:10]))
            for m, r in zip(moves, records) if m["type"] == "offer_trade"]


def seat_of(rec, spec_name):
    g = rec.tables["games"][0]
    return next(s for s in range(1, 5) if g[f"bot_{s}"] == spec_name)


@pytest.fixture(scope="module")
def trading_games():
    return [play(["T"] * 4, seed) for seed in (1, 2, 3)]


def test_specs():
    assert parse_bot("F") == "F"
    assert parse_bot("AB") == "AB"
    assert parse_bot("T").name == Dials().name()
    human = Dials(caution=0.5, table="human")
    assert parse_bot(human.name()).name == human.name()
    with pytest.raises(ValueError):
        parse_bot("T(bogus=1)")


def test_four_traders_trade_and_finish(trading_games):
    assert all(rec.game.winning_color() is not None for rec in trading_games)
    assert sum(m["type"] == "confirm_trade" for rec in trading_games for m in rec.tables["moves"]) > 0


def test_a_trader_never_accepts_its_own_offer(trading_games):
    for rec in trading_games:
        offerer = None
        for m in rec.tables["moves"]:
            if m["type"] == "offer_trade":
                offerer = m["seat"]
            elif m["type"] == "accept_trade":
                assert m["seat"] != offerer


def test_offers_per_turn_stay_within_max_offers(trading_games):
    for rec in trading_games:
        per_turn = {}
        for turn, _, _ in offers(rec):
            per_turn[turn] = per_turn.get(turn, 0) + 1
        assert max(per_turn.values()) <= 2
    one = play([Dials(max_offers=1).name()] * 4, 4)
    per_turn = {}
    for turn, _, _ in offers(one):
        per_turn[turn] = per_turn.get(turn, 0) + 1
    assert per_turn and max(per_turn.values()) <= 1


def test_no_offer_is_repeated_within_a_turn(trading_games):
    for rec in trading_games:
        made = offers(rec)
        assert len(made) == len(set(made))


def test_an_accept_only_trader_never_offers():
    accept_only = Dials(max_offers=0).name()
    games = [play([accept_only, "T", "T", "T"], seed) for seed in (1, 2)]
    accepted = 0
    for rec in games:
        seat = seat_of(rec, accept_only)
        assert all(s != seat for _, s, _ in offers(rec))
        accepted += sum(m["type"] == "accept_trade" and m["seat"] == seat for m in rec.tables["moves"])
    assert accepted > 0


def test_f_never_accepts_among_traders():
    for seed in (1, 2):
        rec = play(["F", "T", "T", "T"], seed)
        seat = seat_of(rec, "F")
        assert not any(m["type"] == "accept_trade" and m["seat"] == seat for m in rec.tables["moves"])


def test_a_trading_game_repeats_exactly():
    a, b = play(["T"] * 4, 7), play(["T"] * 4, 7)
    assert a.tables["moves"] == b.tables["moves"]


def test_without_the_cards_a_trader_rejects():
    traders = [Trader(c) for c in COLORS]
    game = Game(traders, seed=1, catan_map=to_catanatron_map(EXAMPLE_BOARD))
    offerer, me = game.state.colors[0], game.state.colors[1]
    trade = (0, 0, 0, 0, 1, 1, 0, 0, 0, 0, game.state.color_to_index[offerer])  # 1 ore for 1 wood
    game.state.current_trade = trade
    game.state.current_prompt = ActionPrompt.DECIDE_TRADE
    reject = Action(me, ActionType.REJECT_TRADE, trade)
    me_player = next(p for p in traders if p.color == me)
    assert me_player.decide(game, [reject]) == reject


def desperate_offer(monkeypatch, hand):
    """The offer a Trader makes when only a 2-for-1 would be accepted (gains and acceptors stubbed)."""
    import catan.sim.trader as trader
    from catan.sim.runner import _make

    game = Game([_make("F", c) for c in COLORS], seed=1, catan_map=to_catanatron_map(EXAMPLE_BOARD),
                vps_to_win=10, discard_limit=7, friendly_robber=False)
    me = COLORS[0]
    for r in ("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE"):
        game.state.player_state[f"P{game.state.color_to_index[me]}_{r}_IN_HAND"] = hand.get(r, 0)
    bot = Trader(me, Dials(push=0.0, desperation=1.0))
    monkeypatch.setattr(trader, "gain", lambda *a, **k: 10.0)
    bot._acceptors = lambda game, gives, gets: [COLORS[1]] if sum(gives.values()) == 2 else []
    bot._best_value = lambda *a: 10.0
    return bot._offer(game)


def test_a_desperate_2_for_1_must_complete_a_build(monkeypatch):
    # SHEEP 1, ORE 2: 1 ore for a wheat would make a development card, but giving 2 ore leaves none
    assert desperate_offer(monkeypatch, {"SHEEP": 1, "ORE": 2}) is None
    # SHEEP 1, ORE 3: 2 ore for a wheat still leaves sheep, wheat and ore
    offer = desperate_offer(monkeypatch, {"SHEEP": 1, "ORE": 3})
    assert offer.action_type == ActionType.OFFER_TRADE
    assert offer.value == (0, 0, 0, 0, 2, 0, 0, 0, 1, 0)
