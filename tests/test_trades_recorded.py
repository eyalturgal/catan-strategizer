"""Player trades in the game tables: recorded with their cards, summarized, and checked."""

from collections import Counter

import pandas as pd

from catan.board.board import RESOURCES
from catan.data.checks import find_problems


def cards(text):
    return Counter(text.split(",")) if text else Counter()


def changes(rec, move):
    return Counter({(c["seat"], c["card"]): c["change"] for c in rec.tables["cards"] if c["move"] == move})


def test_trade_moves_name_their_cards(trade_records):
    confirmed = 0
    for rec, *_ in trade_records:
        for m in rec.tables["moves"]:
            if m["type"] in ("offer_trade", "accept_trade", "reject_trade", "confirm_trade"):
                assert m["trade_give"] and m["trade_get"]
            if m["type"] != "confirm_trade":
                continue
            confirmed += 1
            give, get, me, partner = cards(m["trade_give"]), cards(m["trade_get"]), m["seat"], m["partner_seat"]
            assert partner not in (None, me)
            expected = Counter()
            for card, n in give.items():
                expected[me, card] -= n
                expected[partner, card] += n
            for card, n in get.items():
                expected[me, card] += n
                expected[partner, card] -= n
            assert changes(rec, m["move"]) == expected
    assert confirmed > 0


def test_offers_and_answers_change_no_cards(trade_records):
    for rec, *_ in trade_records:
        for m in rec.tables["moves"]:
            if m["type"] in ("offer_trade", "accept_trade", "reject_trade", "cancel_trade"):
                assert not changes(rec, m["move"])


def test_trading_games_pass_every_check(trade_raw, trade_s):
    assert find_problems(trade_raw, trade_s) == []


def test_a_trade_that_pays_twice_is_caught(trade_raw, trade_s):
    raw = {k: v.copy() for k, v in trade_raw.items()}
    m = raw["moves"]
    trade = m[m["type"] == "confirm_trade"].iloc[0]
    extra = raw["cards"].iloc[[0]].copy()
    extra[["game_seed", "move", "seat", "card", "change"]] = [
        trade["game_seed"], trade["move"], trade["partner_seat"], trade["trade_get"].split(",")[0], 1]
    raw["cards"] = pd.concat([raw["cards"], extra.astype(raw["cards"].dtypes.to_dict())], ignore_index=True)
    assert any("move:" in p and "confirm_trade" in p for p in find_problems(raw, trade_s))


def test_trade_columns(trade_raw, trade_s):
    m, p = trade_raw["moves"], trade_s["players"].set_index(["game_seed", "seat"])
    for (seed, seat), row in p.iterrows():
        mine = m[m["game_seed"] == seed]
        assert row["trades_offered"] == ((mine["type"] == "offer_trade") & (mine["seat"] == seat)).sum()
        confirms = mine[mine["type"] == "confirm_trade"]
        assert row["trades_made"] == ((confirms["seat"] == seat) | (confirms["partner_seat"] == seat)).sum()
    got = p.groupby("game_seed")[[f"player_got_{r}" for r in RESOURCES]].sum().to_numpy()
    gave = p.groupby("game_seed")[[f"player_gave_{r}" for r in RESOURCES]].sum().to_numpy()
    assert (got == gave).all() and got.sum() > 0
