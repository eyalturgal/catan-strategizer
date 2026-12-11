"""The checks: clean games pass, and each kind of broken table is caught.

Each test breaks a copy of the three fixture games' tables (tests/conftest.py)
in one way and expects a problem naming that check.
"""

import pandas as pd
import pytest

from catan.data.checks import check_or_raise, find_problems
from catan.data.summaries import build_summaries


def copies(raw, s):
    return {k: v.copy() for k, v in raw.items()}, {k: v.copy() for k, v in s.items()}


def add_row(df, **values):
    """df with one more row: a copy of its first row with these values."""
    row = df.iloc[[0]].copy()
    for column, value in values.items():
        row[column] = value
    return pd.concat([df, row.astype(df.dtypes.to_dict())], ignore_index=True)


def first_game(raw):
    return raw["games"]["game_seed"].iloc[0]


def final_row_index(raw):
    t = raw["turns"]
    return t[t["final"] & (t["game_seed"] == first_game(raw))].index[0]


def drop_a_player(raw, s):
    s["players"] = s["players"].drop(index=s["players"].index[0])


def two_winners(raw, s):
    p = s["players"]
    loser = p[(p["game_seed"] == first_game(raw)) & ~p["won"]].index[0]
    p.loc[loser, "won"] = True


def lose_a_card_record(raw, s):
    raw["cards"] = raw["cards"].iloc[:-1]


def wheat_out_of_nothing(raw, s):
    c = raw["cards"]
    raw["cards"] = add_row(c, game_seed=first_game(raw), move=0, seat=1, card="wheat", change=-1)


def too_much_ore(raw, s):
    m = raw["moves"]
    rolls = m[(m["game_seed"] == first_game(raw)) & (m["type"] == "roll")]
    raw["cards"] = add_row(raw["cards"], game_seed=first_game(raw), move=rolls["move"].iloc[-1], seat=1,
                           card="ore", change=19)


def six_settlements(raw, s):
    raw["turns"].loc[final_row_index(raw), "settlements"] = 6


def a_point_too_many(raw, s):
    raw["turns"].loc[final_row_index(raw), "points"] += 1


def a_free_city(raw, s):
    m = raw["moves"]
    last = m[m["game_seed"] == first_game(raw)]["move"].max()
    raw["moves"] = add_row(m, game_seed=first_game(raw), move=last + 1, seat=1, type="build_city", corner=0)


def a_city_that_pays_ore(raw, s):
    m = raw["moves"]
    city = m[m["type"] == "build_city"].iloc[0]
    raw["cards"] = add_row(raw["cards"], game_seed=city["game_seed"], move=city["move"], seat=city["seat"],
                           card="ore", change=1)


def a_settlement_on_the_wrong_corner(raw, s):
    # As if corners were numbered wrongly: the 2nd setup settlement of seat 1 moves to a
    # corner whose hexes would have given a different starting hand
    from catan.board.board import board_from_text
    from catan.board.production import spot

    m, game = raw["moves"], raw["games"].iloc[0]
    board = board_from_text(game["terrains"], game["numbers"], game["harbors"])
    settle = m[(m["game_seed"] == game["game_seed"]) & (m["type"] == "build_settlement") & (m["seat"] == 1)]
    i = settle.index[1]

    def hand(corner):
        return sorted(t for t, _ in spot(board, corner).tiles if t != "desert")

    m.loc[i, "corner"] = next(c for c in range(54) if hand(c) != hand(int(m.loc[i, "corner"])))


def one_name_two_boards(raw, s):
    g = raw["games"]
    g.loc[g.index[1], "board_id"] = g.loc[g.index[0], "board_id"]


CORRUPTIONS = [
    ("players", drop_a_player),
    ("winner", two_winners),
    ("hand", lose_a_card_record),
    ("negative", wheat_out_of_nothing),
    ("bank", too_much_ore),
    ("pieces", six_settlements),
    ("points", a_point_too_many),
    ("buildings", a_free_city),
    ("move", a_city_that_pays_ore),
    ("board", a_settlement_on_the_wrong_corner),
    ("board", one_name_two_boards),
]


def test_clean_games_have_no_problems(raw, s):
    assert find_problems(raw, s) == []
    check_or_raise(raw, s)  # doesn't raise


@pytest.mark.parametrize("keyword, corrupt", CORRUPTIONS, ids=[k for k, _ in CORRUPTIONS])
def test_each_check_catches_its_problem(raw, s, keyword, corrupt):
    raw2, s2 = copies(raw, s)
    corrupt(raw2, s2)
    problems = find_problems(raw2, s2)
    assert any(f"{keyword}:" in p for p in problems), problems
    assert all(p.startswith("test game ") for p in problems)
    with pytest.raises(ValueError, match=f"{keyword}:"):
        check_or_raise(raw2, s2)


def test_an_unfinished_game_is_not_a_problem(raw):
    raw2 = {k: v.copy() for k, v in raw.items()}
    raw2["games"]["finished"] = False
    raw2["games"]["winner_seat"] = pd.NA
    final = raw2["turns"]["final"]
    raw2["turns"].loc[final, "points"] = raw2["turns"].loc[final, "points"].clip(upper=9)
    s2 = build_summaries(raw2)
    assert not any("winner:" in p for p in find_problems(raw2, s2))


def test_a_loser_with_10_points_is_not_a_problem(raw, s):
    # Longest Road can switch on someone else's turn (a settlement cuts a road), so a
    # player can reach 10 without winning: game 1001220 in batch F_0_4000 ends 10 to 10
    raw2, s2 = copies(raw, s)
    p = s2["players"]
    loser = p[(p["game_seed"] == first_game(raw)) & ~p["won"]].index[0]
    p.loc[loser, "points"] = 10
    assert not any("winner:" in problem for problem in find_problems(raw2, s2))
