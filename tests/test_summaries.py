"""Summary tables built from the move records: players, boards, games."""

import pandas as pd

from catan.board.board import DESERT, RESOURCES
from catan.board.examples import EXAMPLE_BOARD
from catan.board.production import resource_pips, spot
from catan.data.summaries import OLD_PLAYER_COLUMNS, build_summaries
from catan.sim.runner import player_rows

BOTS = ["F", "F", "F", "F"]


def player(s, seed, seat):
    return s["players"].query("game_seed == @seed and seat == @seat").iloc[0]


def seat_moves(raw, seed, seat, kind):
    m = raw["moves"]
    return m[(m["game_seed"] == seed) & (m["seat"] == seat) & (m["type"] == kind)]


def test_old_columns_match_the_phase_2_player_rows(records, s):
    for rec, board, seed, board_id in records:
        old = pd.DataFrame(player_rows(rec.game, board, BOTS, seed, board_id)).sort_values("seat")
        new = s["players"].query("game_seed == @seed").sort_values("seat")[OLD_PLAYER_COLUMNS]
        assert list(old.columns) == OLD_PLAYER_COLUMNS
        pd.testing.assert_frame_equal(old.reset_index(drop=True), new.reset_index(drop=True), check_dtype=False)


def test_one_row_per_player_per_game(s):
    assert s["players"].groupby("game_seed")["seat"].apply(sorted).tolist() == [[1, 2, 3, 4]] * 3
    assert (s["players"]["batch"] == "test").all() and (s["players"]["source"] == "sim").all()


def test_end_of_game_columns_match_the_game_state(records, s):
    for rec, _, seed, _ in records:
        ps = rec.game.state.player_state
        for seat in range(1, 5):
            row, p = player(s, seed, seat), (lambda k: ps[f"P{seat - 1}_{k}"])
            assert row["settlements"] == 5 - p("SETTLEMENTS_AVAILABLE")
            assert row["cities"] == 4 - p("CITIES_AVAILABLE")
            assert row["roads"] == 15 - p("ROADS_AVAILABLE")
            assert row["knights_played"] == p("PLAYED_KNIGHT")
            assert row["longest_road"] == p("HAS_ROAD") and row["largest_army"] == p("HAS_ARMY")
            assert row["vp_cards"] == p("VICTORY_POINT_IN_HAND")


def test_start_hand_is_one_card_per_hex_around_the_second_settlement(records, s):
    for _, board, seed, _ in records:
        for seat in range(1, 5):
            row = player(s, seed, seat)
            expected = sorted(t for t, _ in spot(board, row["start_corner_2"]).tiles if t != DESERT)
            assert sorted(row["start_hand"].split(",")) == expected


def test_start_numbers_and_resources(records, s):
    for _, board, seed, _ in records:
        for seat in range(1, 5):
            row = player(s, seed, seat)
            spots = [spot(board, row[f"start_corner_{i}"]) for i in (1, 2)]
            numbers = {n for sp in spots for _, n in sp.tiles if n is not None}
            resources = {r for sp in spots for r in sp.pips_by_resource}
            assert (row["start_numbers"], row["start_resources"]) == (len(numbers), len(resources))


def test_timing_columns(records, raw, s):
    for rec, _, seed, _ in records:
        final_turn = raw["games"].query("game_seed == @seed").iloc[0]["turns"]
        winner = raw["games"].query("game_seed == @seed").iloc[0]["winner_seat"]
        for seat in range(1, 5):
            row = player(s, seed, seat)
            cities = seat_moves(raw, seed, seat, "build_city")
            if len(cities):
                assert row["turn_first_city"] == cities["turn"].min()
            else:
                assert pd.isna(row["turn_first_city"])
            third = seat_moves(raw, seed, seat, "build_settlement")["turn"].tolist()[2:3]
            assert (row["turn_third_settlement"] == third[0]) if third else pd.isna(row["turn_third_settlement"])
            if seat == winner:
                assert row["turn_10_points"] == final_turn
            else:  # only on the last turn, through Longest Road switching (game 1001220 ends 10 to 10)
                assert pd.isna(row["turn_10_points"]) or row["turn_10_points"] == final_turn
            times = [row[f"turn_{n}_points"] for n in (5, 7, 10) if not pd.isna(row[f"turn_{n}_points"])]
            assert times == sorted(times)


def test_never_happened_is_empty_not_zero(raw):
    # Make sure one player never builds a city (the fixture games may not have one):
    # remove seat 1's city moves, and their cards, from the first game
    raw2 = {k: v.copy() for k, v in raw.items()}
    seed = raw2["games"]["game_seed"].iloc[0]
    m = raw2["moves"]
    cities = m[(m["game_seed"] == seed) & (m["seat"] == 1) & (m["type"] == "build_city")]
    raw2["moves"] = m.drop(index=cities.index)
    c = raw2["cards"]
    raw2["cards"] = c[~((c["game_seed"] == seed) & c["move"].isin(cities["move"]))]
    row = player(build_summaries(raw2), seed, 1)
    assert pd.isna(row["turn_first_city"])
    assert row["turn_first_city"] is pd.NA  # empty, not 0 and not a float NaN


def test_bank_trade_columns_add_up(raw, s):
    trades = raw["moves"][raw["moves"]["type"] == "maritime_trade"]
    assert len(trades) > 0
    for (seed, seat), row in s["players"].set_index(["game_seed", "seat"]).iterrows():
        mine = trades[(trades["game_seed"] == seed) & (trades["seat"] == seat)]
        for r in RESOURCES:
            assert row[f"bank_gave_{r}"] == mine.loc[mine["give"] == r, "give_count"].sum()
            assert row[f"bank_got_{r}"] == (mine["get"] == r).sum()
        assert row["trades_4to1"] + row["trades_3to1"] + row["trades_2to1"] == len(mine)
        assert row["trades_2to1"] == (mine["give_count"] == 2).sum()


def test_dice_columns_are_the_cards_gained_on_rolls(raw, s):
    rolls = raw["moves"].loc[raw["moves"]["type"] == "roll", ["game_seed", "move"]]
    gained = raw["cards"].merge(rolls, on=["game_seed", "move"])
    for (seed, seat), row in s["players"].set_index(["game_seed", "seat"]).iterrows():
        mine = gained[(gained["game_seed"] == seed) & (gained["seat"] == seat)]
        for r in RESOURCES:
            assert row[f"dice_{r}"] == mine.loc[mine["card"] == r, "change"].sum()


def test_robber_and_card_counts(raw, s):
    p = s["players"]
    # every stolen card was robbed from someone in the same game
    assert (p.groupby("game_seed")["stolen"].sum() == p.groupby("game_seed")["robbed"].sum()).all()
    for (seed, seat), row in p.set_index(["game_seed", "seat"]).iterrows():
        assert row["discarded"] == len(seat_moves(raw, seed, seat, "discard_resource"))
        assert row["dev_bought"] == len(seat_moves(raw, seed, seat, "buy_development_card"))


def test_boards(s):
    b = s["boards"]
    assert len(b) == 3
    assert (b[[f"pips_{r}" for r in RESOURCES]].sum(axis=1) == 58).all()
    row = b.query("board_id == 'example'").iloc[0]
    pips = resource_pips(EXAMPLE_BOARD)
    assert row["scarcest"].split(",") == [r for r in RESOURCES if pips[r] == min(pips.values())]
    assert row["desert"] == EXAMPLE_BOARD.desert


def test_games_summary(raw, s):
    g = s["games"]
    assert len(g) == 3 and (g["winner_bot"] == "F").all()
    rolls = raw["moves"][raw["moves"]["type"] == "roll"]
    sevens = rolls[rolls["die_1"] + rolls["die_2"] == 7].groupby("game_seed").size()
    assert g.set_index("game_seed")["sevens"].to_dict() == sevens.reindex(g["game_seed"], fill_value=0).to_dict()


def test_an_unfinished_game_has_no_winner(raw):
    raw2 = {k: v.copy() for k, v in raw.items()}
    raw2["games"]["finished"] = False
    raw2["games"]["winner_seat"] = pd.NA
    s2 = build_summaries(raw2)
    assert not s2["players"]["won"].any()
    assert s2["games"]["winner_bot"].isna().all()
