"""Robber deals in the game tables: the deals table, its checks and its summaries (Phase 4 part 2)."""

import pandas as pd
import pytest
from catanatron import Game
from catanatron.players.value import ValueFunctionPlayer

from catan.board.examples import EXAMPLE_BOARD
from catan.board.grid import CORNER_HEXES
from catan.data import load
from catan.data.checks import find_problems
from catan.data.store import DTYPES, load_raw, raw_dir, save_part, start_batch, to_frames
from catan.sim.recorder import Recorder, record_game
from catan.sim.runner import COLORS
from catan.sim.trader import parse_bot
from catan.sim.translate import hex_of, to_catanatron_map


def test_a_game_without_deals_has_an_empty_deals_table():
    rec = record_game(EXAMPLE_BOARD, [parse_bot("T")] * 4, 7, "example", "t")
    assert rec.tables["deals"] == []


def test_old_batches_load_with_an_empty_deals_table(tmp_path):
    rec = record_game(EXAMPLE_BOARD, ["F"] * 4, 1, "example", "old")
    frames = to_frames([rec.tables])
    start_batch("old", root=tmp_path)
    save_part("old", 0, {table: df for table, df in frames.items() if table != "deals"}, root=tmp_path)
    assert not (raw_dir("old", tmp_path) / "deals").exists()
    for deals in (load_raw("old", root=tmp_path)["deals"], load("old", "deals", root=tmp_path)):
        assert len(deals) == 0
        assert list(deals.columns) == list(DTYPES["deals"])


class OneEventChat:
    def __init__(self, event):
        self.events = [event]

    def drain(self):
        events, self.events = self.events, []
        return events


def test_chat_events_are_stamped_with_move_turn_and_seats():
    game = Game([ValueFunctionPlayer(c) for c in COLORS], seed=1, catan_map=to_catanatron_map(EXAMPLE_BOARD))
    first, second = game.state.colors[0], game.state.colors[1]
    coordinate = next(iter(game.state.board.map.land_tiles))
    rec = Recorder("t", 1)
    rec.chat = OneEventChat({"event": "answer", "deal": "no_steal_card", "color": second, "partner": first,
                             "card": "BRICK", "card_given": None, "coordinate": coordinate, "result": "agreed"})
    game.play_tick()
    rec.after_move(game, True)
    (row,) = rec.deals
    assert (row["batch"], row["game_seed"], row["move"], row["turn"]) == ("t", 1, 0, 0)
    assert (row["seat"], row["partner_seat"]) == (2, 1)
    assert (row["card"], row["hex"], row["result"]) == ("brick", hex_of(coordinate), "agreed")


# --- Checks and summaries (task 7) ------------------------------------------------------

@pytest.fixture(scope="module")
def deal_raw():
    return to_frames([record_game(EXAMPLE_BOARD, [parse_bot("T(deals=1)")] * 4, seed, "example", "t").tables
                      for seed in (1, 2, 3)])


@pytest.fixture(scope="module")
def deal_s(deal_raw):
    from catan.data.summaries import build_summaries

    return build_summaries(deal_raw)


def corrupted(raw, change):
    raw = {k: v.copy() for k, v in raw.items()}
    change(raw)
    return raw


def deal_problems(raw, s):
    return [p for p in find_problems(raw, s) if "deals:" in p]


def first(deals, **match):
    mask = pd.Series(True, index=deals.index)
    for column, value in match.items():
        mask &= deals[column] == value
    return deals[mask].index[0]


def test_deal_games_pass_every_check(deal_raw, deal_s):
    assert find_problems(deal_raw, deal_s) == []


def test_a_kept_spare_on_the_agreers_hex_is_caught(deal_raw, deal_s):
    def change(raw):
        d, m = raw["deals"], raw["moves"]
        i = first(d, event="spare", result="kept", deal="no_block_favor")
        row = d.loc[i]
        home = m[(m["game_seed"] == row["game_seed"]) & (m["seat"] == row["partner_seat"])
                 & (m["type"] == "build_settlement")].iloc[0]
        d.loc[i, "hex"] = CORNER_HEXES[int(home["corner"])][0]
    assert any("agreer's hex" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_a_payment_without_a_trade_is_caught(deal_raw, deal_s):
    def change(raw):
        d = raw["deals"]
        i = first(d, event="pay", result="kept")
        d.loc[i, "card_given"] = "ore" if d.loc[i, "card_given"] != "ore" else "wood"
    assert any("payment" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_a_broken_promise_at_full_honesty_is_caught(deal_raw, deal_s):
    def change(raw):
        d, g = raw["deals"], raw["games"]
        i = first(d, event="spare", result="kept")
        d.loc[i, "result"] = "broken"
        j = g.index[g["game_seed"] == d.loc[i, "game_seed"]][0]
        g.loc[j, f"bot_{d.loc[i, 'seat']}"] = g.loc[j, f"bot_{d.loc[i, 'seat']}"].replace("honesty=0.9", "honesty=1.0")
    assert any("honesty 1.0" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_a_grudge_without_a_broken_promise_is_caught(deal_raw, deal_s):
    def change(raw):
        d = raw["deals"]
        extra = d.iloc[[0]].copy()
        extra[["move", "event", "deal", "seat", "partner_seat", "result"]] = [0, "grudge", None, 1, 2, "short"]
        raw["deals"] = pd.concat([d, extra.astype(d.dtypes.to_dict())], ignore_index=True)
    assert any("grudge" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_a_long_grudge_with_a_later_trade_is_caught(deal_raw, deal_s):
    def change(raw):
        d, m = raw["deals"], raw["moves"]
        trade = m[m["type"] == "confirm_trade"].iloc[0]
        extra = d[d["game_seed"] == trade["game_seed"]].iloc[[0]].copy()
        extra[["move", "event", "deal", "seat", "partner_seat", "result"]] = [
            0, "grudge", None, trade["seat"], trade["partner_seat"], "long"]
        raw["deals"] = pd.concat([d, extra.astype(d.dtypes.to_dict())], ignore_index=True)
    assert any("long grudge" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_a_kept_no_steal_that_robbed_the_agreer_is_caught(deal_raw, deal_s):
    def change(raw):
        d, m = raw["deals"], raw["moves"]
        rob = m[(m["type"] == "move_robber") & m["victim_seat"].notna()].iloc[0]
        extra = d[d["game_seed"] == rob["game_seed"]].iloc[[0]].copy()
        extra[["move", "event", "deal", "seat", "partner_seat", "result"]] = [
            rob["move"], "spare", "no_steal_favor", rob["seat"], rob["victim_seat"], "kept"]
        raw["deals"] = pd.concat([d, extra.astype(d.dtypes.to_dict())], ignore_index=True)
    assert any("robbed the agreer" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_an_unfinished_promise_is_caught(deal_raw, deal_s):
    def change(raw):
        d = raw["deals"]
        raw["deals"] = d.drop(index=first(d, event="spare"))
    assert any("unfinished" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))


def test_deal_summary_columns(deal_raw, deal_s):
    p, d = deal_s["players"], deal_raw["deals"]
    columns = ["deals_posted", "deals_agreed", "promises_kept", "promises_broken", "deal_cards_got",
               "deal_cards_paid", "deal_trades"]
    assert all((p[c] >= 0).all() for c in columns)
    assert (p["deal_trades"] <= p["trades_made"]).all()
    assert p["deals_posted"].sum() == (d["event"] == "post").sum()
    paid = ((d["event"] == "pay") & (d["result"] == "kept")).sum()
    assert p["deal_cards_got"].sum() == p["deal_cards_paid"].sum() == paid
    assert p["deal_trades"].sum() == 2 * paid


def test_a_kept_no_steal_off_the_posted_hex_is_caught(deal_raw, deal_s):
    def change(raw):
        d, m = raw["deals"], raw["moves"]
        rob = m[(m["type"] == "move_robber") & m["victim_seat"].notna()].iloc[0]
        other_hex = (int(rob["hex"]) + 1) % 19
        base = d[d["game_seed"] == rob["game_seed"]].iloc[[0, 0]].copy()
        base[["move", "event", "deal", "seat", "partner_seat", "hex", "result"]] = [
            [rob["move"], "post", "no_steal_favor", rob["seat"], None, other_hex, None],
            [rob["move"], "spare", "no_steal_favor", rob["seat"], 4 if rob["victim_seat"] != 4 else 3, rob["hex"],
             "kept"]]
        raw["deals"] = pd.concat([d, base.astype(d.dtypes.to_dict())], ignore_index=True)
    assert any("posted hex" in p for p in deal_problems(corrupted(deal_raw, change), deal_s))
