"""Routes and plans for the Strategizer (v1)."""

import math

import numpy as np
import pandas as pd

from catan.board.generate import generate_board
from catan.board.placement import is_legal
from catan.strategizer.draft import predict_draft
from catan.strategizer.reference import GROUPS
from catan.strategizer.routes import pick_routes, plan_for, round_of, routes_for


def test_round_of():
    assert round_of(1) == 1 and round_of(4) == 1 and round_of(5) == 2
    assert round_of(None) is None and round_of(float("nan")) is None


def test_three_routes_one_per_group_with_legal_openings(synthetic_ref):
    opts, routes = routes_for(generate_board(5), 2, [], synthetic_ref, cutoff=1e9)
    assert len(routes) == 3 and {r.group for r in routes} == set(GROUPS)
    assert [r.label for r in routes].count("best") == 1
    assert [r.rate for r in routes] == sorted((r.rate for r in routes), reverse=True)
    for r in routes:
        assert is_legal(r.first, opts.before) and is_legal(r.second, [*opts.before, r.first, *r.between])
        assert r.plan["winners"] == r.group_wins and "head_for" in r.plan


def test_labels_tied_and_behind():
    ref = pd.DataFrame({"won": [True] * 6, "group": ["cities first"] * 2 + ["roads and settlements"] * 2
                        + ["development cards"] * 2})
    stats = pd.DataFrame({"n": [2] * 3, "wins": [2] * 3, "rate": [0.30, 0.29, 0.20], "lo": [0.27, 0.26, 0.17],
                          "hi": [0.33, 0.32, 0.23], "mean_dist": [0.0] * 3})
    routes = pick_routes([(1, 2), (3, 4), (5, 6)], stats, np.array([[0, 1], [2, 3], [4, 5]]), ref, cutoff=1e9)
    labels = {r.group: (r.label, (r.first, r.second)) for r in routes}
    assert labels["cities first"] == ("best", (1, 2))
    assert labels["roads and settlements"] == ("tied with the best", (3, 4))
    assert labels["development cards"] == ("clearly behind", (5, 6))
    assert all(r.thin for r in routes)  # 2 winners each, under 50


def test_route_with_no_group_winners_has_empty_plan(synthetic_ref):
    ref = synthetic_ref.copy()
    ref.loc[ref["group"] == "development cards", "won"] = False
    _, routes = routes_for(generate_board(5), 3, [], ref, cutoff=1e9)
    dev = next(r for r in routes if r.group == "development cards")
    assert dev.group_wins == 0 and dev.plan["winners"] == 0 and dev.thin


def test_both_picks_marked_still_gives_three_routes(synthetic_ref):
    b = generate_board(5)
    placed = predict_draft(b, {})[:7]
    _, routes = routes_for(b, 2, placed, synthetic_ref, cutoff=1e9)
    assert len(routes) == 3 and all((r.first, r.second) == (placed[1], placed[6]) for r in routes)


def test_plan_for_medians_and_trade_for():
    w = pd.DataFrame({"turn_third_settlement": [8, 12, np.nan], "turn_first_city": [20, 8, 30],
                      "turn_first_dev": [np.nan] * 3, "turn_7_points": [40, 44, 48], "turn_10_points": [60, 64, 68],
                      "settlements": [3, 4, 5], "cities": [2, 2, 3], "dev_bought": [0, 1, 2],
                      "longest_road": [True, False, False], "largest_army": [False] * 3, "vp_cards": [0, 1, 0],
                      "net_wood": [-1] * 3, "net_brick": [3] * 3, "net_sheep": [-2] * 3, "net_wheat": [0] * 3,
                      "net_ore": [1] * 3})
    p = plan_for(w, generate_board(5))
    assert p["winners"] == 3 and p["third_settlement_round"] == 3 and p["first_city_round"] == 5
    assert p["first_dev_round"] is None and p["dev_card_share"] == 0 and p["seven_points_round"] == 11
    assert math.isclose(p["settlement_first_share"], 1 / 3) and math.isclose(p["longest_road_share"], 1 / 3)
    assert [t["resource"] for t in p["trade_for"]] == ["brick", "ore"]
    assert len(p["trade_for"][0]["harbor_corners"]) == 2
    assert plan_for(w.iloc[:0], generate_board(5)) == {"winners": 0}


def test_plan_for_reads_the_real_column_types_with_missing_values():
    w = pd.DataFrame({"turn_third_settlement": pd.array([8, 12, pd.NA], dtype="Int64"),
                      "turn_first_city": pd.array([pd.NA, 8, 30], dtype="Int64"),
                      "turn_first_dev": pd.array([pd.NA, pd.NA, 40], dtype="Int64"),
                      "turn_7_points": pd.array([40, 44, 48], dtype="Int64"),
                      "turn_10_points": pd.array([60, 64, 68], dtype="Int64"),
                      "settlements": pd.array([3, 4, 5], dtype="Int64"), "cities": pd.array([0, 2, 3], dtype="Int64"),
                      "dev_bought": pd.array([0, 0, 2], dtype="Int64"),
                      "longest_road": pd.array([True, False, pd.NA], dtype="boolean"),
                      "largest_army": pd.array([False, False, False], dtype="boolean"),
                      "vp_cards": pd.array([0, pd.NA, 1], dtype="Int64"),
                      **{f"net_{r}": pd.array([1, 1, 1], dtype="Int64") for r in ("wood", "brick", "sheep", "wheat", "ore")}})
    p = plan_for(w, generate_board(5))
    assert p["first_city_round"] == 5 and math.isclose(p["settlement_first_share"], 1 / 3)  # 8<never, 12>8, never>30
    assert math.isclose(p["dev_card_share"], 1 / 3) and p["first_dev_round"] == 10


def test_thin_routes_say_why():
    ref = pd.DataFrame({"won": [True] * 2, "group": ["cities first", "roads and settlements"]})
    stats = pd.DataFrame({"n": [2], "wins": [2], "rate": [0.5], "lo": [0.1], "hi": [0.9], "mean_dist": [40.0]})
    routes = pick_routes([(1, 2)], stats, np.array([[0, 1]]), ref, cutoff=26.4)
    r = routes[0]
    assert r.thin and any("26.4" in why for why in r.thin_reasons) and any("under 50" in why for why in r.thin_reasons)
