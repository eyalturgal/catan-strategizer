"""The recorder: every move, card change and turn of one game, as table rows.

One game on the example board with 4 F bots (about 1 second each): the first
seed whose game has a city and a development card purchase, which two tests
need. The seed isn't fixed because tests run without PYTHONHASHSEED=0, so the
bots may break ties differently from one run to the next.
"""

from collections import Counter

import pytest

from catan.board.board import board_from_text
from catan.board.examples import EXAMPLE_BOARD
from catan.board.grid import EDGES
from catan.sim.recorder import CARDS, record_game
from catan.sim.runner import dice_stream, run_game

BOTS = ["F", "F", "F", "F"]


@pytest.fixture(scope="module")
def rec():
    for seed in range(1, 50):
        record = record_game(EXAMPLE_BOARD, BOTS, seed=seed, board_id="example", batch="test")
        if {"build_city", "buy_development_card"} <= {m["type"] for m in record.tables["moves"]}:
            return record
    pytest.fail("no game with a city and a development card in 49 seeds")


def seed_of(rec):
    return rec.tables["games"][0]["game_seed"]


@pytest.fixture(scope="module")
def plain(rec):
    return run_game(EXAMPLE_BOARD, BOTS, seed=seed_of(rec))


def of_type(rec, t):
    return [m for m in rec.tables["moves"] if m["type"] == t]


def test_recording_does_not_change_the_game(rec, plain):
    def key(g):
        return [(r.action.color, r.action.action_type, r.action.value, r.result) for r in g.state.action_records]

    assert key(rec.game) == key(plain)
    assert rec.game.winning_color() == plain.winning_color()


def test_one_move_row_per_action(rec):
    moves = rec.tables["moves"]
    records = rec.game.state.action_records
    assert [m["move"] for m in moves] == list(range(len(records)))
    assert [m["type"] for m in moves] == [r.action.action_type.name.lower() for r in records]


def test_every_row_names_its_batch_game_and_source(rec):
    for table in ("games", "moves", "cards", "turns"):
        rows = rec.tables[table]
        assert rows
        assert all((r["batch"], r["game_seed"], r["source"]) == ("test", seed_of(rec), "sim") for r in rows)


def test_setup_is_the_first_16_moves(rec):
    moves = rec.tables["moves"]
    assert all(m["phase"] == "setup" and m["turn"] == 0 for m in moves[:16])
    assert Counter(m["type"] for m in moves[:16]) == {"build_settlement": 8, "build_road": 8}
    assert [m["seat"] for m in moves[:16] if m["type"] == "build_settlement"] == [1, 2, 3, 4, 4, 3, 2, 1]
    assert (moves[16]["type"], moves[16]["phase"], moves[16]["turn"]) == ("roll", "play", 1)


def test_turn_goes_up_by_one_after_each_end_turn(rec):
    play = [m for m in rec.tables["moves"] if m["phase"] == "play"]
    for a, b in zip(play, play[1:]):
        assert b["turn"] == a["turn"] + (a["type"] == "end_turn")


def test_dice_are_our_dice(rec):
    rolls = [(m["die_1"], m["die_2"]) for m in of_type(rec, "roll")]
    dice = dice_stream(seed_of(rec))
    assert rolls == [next(dice) for _ in rolls]


def test_positions_use_our_numbering(rec):
    moves = rec.tables["moves"]
    assert all(0 <= m["corner"] < 54 for m in moves if m["type"] in ("build_settlement", "build_city"))
    assert all(0 <= m["road"] < 72 for m in moves if m["type"] == "build_road")
    for settle, road in zip(moves[0:16:2], moves[1:16:2]):  # each setup road touches the settlement just placed
        assert settle["corner"] in EDGES[road["road"]]
    robbers = of_type(rec, "move_robber")
    assert robbers
    assert all(0 <= m["hex"] < 19 and m["victim_seat"] in (1, 2, 3, 4, None) for m in robbers)


def test_bank_trades_name_what_was_given_and_got(rec):
    trades = of_type(rec, "maritime_trade")
    assert trades
    for m in trades:
        assert m["give_count"] in (2, 3, 4) and m["give"] != m["get"]
        changes = {(c["card"], c["change"]) for c in rec.tables["cards"] if c["move"] == m["move"]}
        assert changes == {(m["give"], -m["give_count"]), (m["get"], 1)}


def test_cards_add_up_to_the_final_hands(rec):
    totals = Counter()
    for c in rec.tables["cards"]:
        totals[c["seat"], c["card"]] += c["change"]
    ps = rec.game.state.player_state
    for seat in range(1, 5):
        for card in CARDS:
            assert totals[seat, card] == ps[f"P{seat - 1}_{card.upper()}_IN_HAND"]


def test_a_city_costs_3_ore_and_2_wheat(rec):
    cities = of_type(rec, "build_city")
    assert cities
    for m in cities:
        changes = sorted((c["seat"], c["card"], c["change"]) for c in rec.tables["cards"] if c["move"] == m["move"])
        assert changes == [(m["seat"], "ore", -3), (m["seat"], "wheat", -2)]


def test_a_development_card_costs_sheep_wheat_and_ore(rec):
    buys = of_type(rec, "buy_development_card")
    assert buys
    for m in buys:
        changes = {(c["card"], c["change"]) for c in rec.tables["cards"] if c["move"] == m["move"]}
        assert changes == {("sheep", -1), ("wheat", -1), ("ore", -1), (m["card"], 1)}


def test_four_turn_rows_per_turn_and_a_final_four(rec):
    turns = rec.tables["turns"]
    assert set(Counter((t["turn"], t["final"]) for t in turns).values()) == {4}
    final = [t for t in turns if t["final"]]
    ps = rec.game.state.player_state
    assert len(final) == 4
    assert all(t["points"] == ps[f"P{t['seat'] - 1}_ACTUAL_VICTORY_POINTS"] for t in final)
    assert max(t["points"] for t in final) >= 10


def test_games_row(rec):
    (g,) = rec.tables["games"]
    assert g["winner_seat"] == rec.game.state.colors.index(rec.game.winning_color()) + 1
    assert g["finished"] and g["rolls"] == len(of_type(rec, "roll"))
    assert g["turns"] == rec.tables["moves"][-1]["turn"]
    assert board_from_text(g["terrains"], g["numbers"], g["harbors"]) == EXAMPLE_BOARD
    assert [g[f"bot_{s}"] for s in range(1, 5)] == BOTS
    assert [g[f"color_{s}"] for s in range(1, 5)] == [c.value for c in rec.game.state.colors]
    assert (g["vps_to_win"], g["discard_limit"], g["friendly_robber"]) == (10, 7, False)
    assert g["catanatron_version"] and g["code_version"]
