"""Robber deals in the game tables: the deals table, its checks and its summaries (Phase 4 part 2)."""

from catanatron import Game
from catanatron.players.value import ValueFunctionPlayer

from catan.board.examples import EXAMPLE_BOARD
from catan.data import load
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
