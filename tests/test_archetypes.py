"""Archetypes: the early read, per-player features, grouping (design: docs/superpowers/specs/2026-12-15-archetypes-design.md)."""

import math

import numpy as np
import pandas as pd

from catan.analysis.archetypes import FEATURES, early_read, player_features

KEY = {"batch": "b", "game_seed": 1}


def turn_rows(seat, rows):
    """rows: (turn, visible_points, settlements, cities, roads, knights, final)."""
    return [{**KEY, "seat": seat, "turn": t, "visible_points": vp, "points": vp, "settlements": s, "cities": c,
             "roads": r, "knights_played": k, "longest_road": False, "largest_army": False, "final": f}
            for t, vp, s, c, r, k, f in rows]


TURNS = pd.DataFrame(
    turn_rows(1, [(4, 2, 2, 0, 2, 0, False), (8, 3, 3, 0, 4, 0, False), (12, 4, 2, 1, 5, 0, False),
                  (16, 5, 3, 1, 6, 0, False), (16, 5, 3, 1, 6, 0, True)])
    + turn_rows(2, [(4, 2, 2, 0, 2, 0, False), (8, 3, 3, 0, 3, 0, False), (16, 5, 3, 0, 3, 0, True)])
)


def players():
    rows = []
    for seat, harbors in ((1, "3:1"), (2, "ore")):
        rows.append({**KEY, "seat": seat, "won": seat == 1, "start_pips": 20, "pips_wood": 5, "pips_brick": 4,
                     "pips_sheep": 3, "pips_wheat": 4, "pips_ore": 4, "start_harbors": harbors,
                     "start_resources": 5})
    return pd.DataFrame(rows)


def moves(extra=()):
    rows = [{**KEY, "move": 1, "turn": 12, "seat": 1, "type": "buy_development_card"},
            {**KEY, "move": 2, "turn": 13, "seat": 1, "type": "buy_development_card"},
            *extra]
    return pd.DataFrame(rows)


def cards(rows=()):
    return pd.DataFrame(list(rows), columns=["batch", "game_seed", "move", "seat", "card", "change"])


def test_early_read_first_turn_at_4_visible_points():
    r = early_read(TURNS).set_index("seat")["read_turn"]
    assert r[1] == 12
    assert math.isnan(r[2])  # only the final row reached 5: it doesn't count


def test_early_features_stop_at_the_read():
    full = player_features(players(), TURNS, moves(), cards())
    assert list(full.columns[:3]) == ["batch", "game_seed", "seat"] and set(FEATURES) <= set(full.columns)
    f = full.set_index("seat")
    assert f.loc[1, "dev_bought"] == 1  # turn 12 counts, turn 13 doesn't
    assert f.loc[1, "settlements_built"] == 1  # 2 settlements + 1 city - 2 from setup
    assert f.loc[1, "cities"] == 1
    assert f.loc[1, "roads_built"] == 3
    assert bool(f.loc[1, "reached"]) and not bool(f.loc[2, "reached"])
    assert f.loc[1, "read_turn"] == 12


def test_trade_features_by_source():
    m = moves([{**KEY, "move": 3, "turn": 10, "seat": 1, "type": "confirm_trade"},
               {**KEY, "move": 4, "turn": 11, "seat": 1, "type": "maritime_trade"},
               {**KEY, "move": 5, "turn": 14, "seat": 1, "type": "maritime_trade"}])
    c = cards([("b", 1, 3, 1, "ore", 1), ("b", 1, 3, 1, "brick", -1), ("b", 1, 3, 2, "brick", 1),
               ("b", 1, 4, 1, "wood", -4), ("b", 1, 4, 1, "wheat", 1),
               ("b", 1, 5, 1, "sheep", -4), ("b", 1, 5, 1, "ore", 1)])  # move 5 is after the read
    f = player_features(players(), TURNS, m, c).set_index("seat")
    assert f.loc[1, "player_net_ore"] == 1 and f.loc[1, "player_net_brick"] == -1
    assert f.loc[1, "bank_net_wood"] == -4 and f.loc[1, "bank_net_wheat"] == 1
    assert f.loc[1, "bank_net_sheep"] == 0 and f.loc[1, "bank_net_ore"] == 0


def test_no_trades_in_old_batches():
    f = player_features(players(), TURNS, moves(), cards())
    trade_cols = [c for c in FEATURES if c.startswith(("player_net_", "bank_net_"))]
    assert len(trade_cols) == 10 and (f[trade_cols] == 0).all().all()


def test_harbor_flags():
    p = players()
    p.loc[len(p)] = {**p.iloc[0].to_dict(), "seat": 3, "start_harbors": ""}
    f = player_features(p, TURNS, moves(), cards()).set_index("seat")
    assert (f.loc[1, "harbor_3to1"], f.loc[1, "harbor_2to1"]) == (1, 0)
    assert (f.loc[2, "harbor_3to1"], f.loc[2, "harbor_2to1"]) == (0, 1)
    assert (f.loc[3, "harbor_3to1"], f.loc[3, "harbor_2to1"]) == (0, 0)


# --- Task 2: how many groups, and the groups -----------------------------------------

from catan.analysis.archetypes import choose_k, fit_groups, stability, usable_features  # noqa: E402


def blobs(n, seed):
    rng = np.random.default_rng(seed)
    centers = np.array([[0, 0, 0, 0], [8, 8, 0, 0], [0, 8, 8, 8]])
    pts = np.vstack([c + rng.normal(0, 1, size=(n // 3, 4)) for c in centers])
    return pd.DataFrame(pts, columns=list("abcd"))


def test_stability_finds_three_clear_blobs():
    scores = stability(blobs(300, 1), blobs(300, 2), list("abcd"))
    assert set(scores) == set(range(3, 9))
    assert choose_k(scores) == (3, True)


def test_choose_k_tie_and_unstable():
    assert choose_k({3: 0.5, 4: 0.5}) == (3, False)
    assert choose_k({3: 0.79, 5: 0.81}) == (5, True)


def test_zero_spread_column_dropped():
    df = blobs(30, 1).assign(e=1.0)
    kept, dropped = usable_features(df, list("abcde"))
    assert dropped == ["e"] and kept == list("abcd")


def test_fit_groups_repeats_and_sorts_by_size():
    df = pd.concat([blobs(300, 1), blobs(60, 2).iloc[:20]], ignore_index=True)  # one blob bigger
    labels, _, model = fit_groups(df, list("abcd"), 3)
    again, _, _ = fit_groups(df, list("abcd"), 3)
    assert labels.equals(again)
    counts = labels.value_counts()
    assert counts.idxmax() == 0 and list(counts.sort_index()) == sorted(counts, reverse=True)
    assert len(model.cluster_centers_) == 3


# --- Task 3: the real-game check ------------------------------------------------------

from catan.analysis.archetypes import OPENING, nearest_group, real_openings  # noqa: E402

REAL_CSV = (
    "gameNum,player,points,me,2,3,4,5,6,7,8,9,10,11,12,"
    "settlement1,,,,,,settlement2,,,,,,production,tradeGain,robberCardsGain,totalGain,"
    "tradeLoss,robberCardsLoss,tribute,totalLoss,totalAvailable\n"
    "1,1,10,1,1,2,3,4,5,6,5,4,3,2,1,6,O,8,W,0,3G,5,L,9,C,0,B,40,5,2,47,6,1,0,7,40\n"
    "1,2,7,,1,2,3,4,5,6,5,4,3,2,1,11,S,4,S,0,2L,10,O,12,W,3,S,30,5,2,37,6,1,0,7,30\n"
)


def test_real_openings_parse(tmp_path):
    path = tmp_path / "catanstats.csv"
    path.write_text(REAL_CSV)
    r = real_openings(path)
    assert list(r.columns) == OPENING + ["won", "recorder"]
    a, b = r.iloc[0], r.iloc[1]
    assert (a.recorder, b.recorder) == (True, False)
    # player 1: 6 ore (5), 8 wheat (5), 3:1 harbor; 5 wood (4), 9 brick (4)
    assert (a.pips_ore, a.pips_wheat, a.pips_wood, a.pips_brick, a.pips_sheep) == (5, 5, 4, 4, 0)
    assert (a.harbor_3to1, a.harbor_2to1, a.start_resources, a.won) == (1, 0, 4, True)
    # player 2: 11 sheep (2), 4 sheep (3), 3 sheep (2); 10 ore (3), 12 wheat (1); a 2:1 wood harbor
    assert (b.pips_sheep, b.pips_ore, b.pips_wheat) == (7, 3, 1)
    assert (b.harbor_3to1, b.harbor_2to1, b.start_resources, b.won) == (0, 1, 3, False)


def test_nearest_group_uses_the_opening_only():
    bots = pd.DataFrame({c: [0.0] * 10 + [10.0] * 10 for c in OPENING}).assign(dev_bought=[5] * 10 + [0] * 10)
    groups = pd.Series([0] * 10 + [1] * 10)
    real = pd.DataFrame({c: [1.0, 9.0] for c in OPENING})
    assert list(nearest_group(real, bots, groups, OPENING)) == [0, 1]


def test_pip_bands_have_exact_edges_and_sizes():
    from catan.analysis.archetypes import pip_bands

    bands = pip_bands(pd.Series([14, 15, 16, 17, 18, 19, 19, 19, 20, 21, 22, 25]))
    labels = list(dict.fromkeys(bands))
    assert labels == ["17 or less", "18 to 19", "20 or more"]
    assert list(bands.value_counts()[labels]) == [4, 4, 4]  # thirds, no overlap
