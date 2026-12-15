"""S9 report helpers (scripts/s9_harbors.py): the checks and the thin-sample rule.

Design: docs/superpowers/specs/2026-12-15-s9-harbors-design.md.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from s9_harbors import MIN_BOARDS, h3_diff, identical_share, mean_range, unfinished, wrong_harbor  # noqa: E402


def red_rows(**changes):
    """Red's rows for one board and condition; changes: {version: {column: value}}."""
    rows = []
    for v, harbor in (("own", ""), ("match", "wood"), ("3:1", "3:1"), ("off", "brick")):
        row = {"board_n": 1, "condition": "trading", "version": v, "start_corner_1": 31, "start_corner_2": 33,
               "harbor_second": 33, "start_harbors": harbor, "match": "wood", "off": "brick"}
        if v == "own":
            row["start_corner_2"] = 14
        row.update(changes.get(v, {}))
        rows.append(row)
    return pd.DataFrame(rows)


def test_wrong_harbor_counts_rows_with_the_wrong_type_or_corner():
    assert wrong_harbor(red_rows()) == 0
    assert wrong_harbor(red_rows(off={"start_harbors": "ore"})) == 1  # not the intended 2:1
    assert wrong_harbor(red_rows(match={"start_corner_2": 10})) == 1  # not the corner the swap was made for
    assert wrong_harbor(red_rows(own={"start_harbors": "ore"})) == 0  # own keeps the board as dealt


def games(outcomes):
    """outcomes: {(board_n, version): [(won, points, actions) for seats 1 to 4]}, condition "trading"."""
    return pd.DataFrame([{"board_n": b, "condition": "trading", "version": v, "seat": s + 1, "won": w, "points": p,
                          "actions": a}
                         for (b, v), players in outcomes.items() for s, (w, p, a) in enumerate(players)])


SAME = [(True, 10, 400), (False, 7, 400), (False, 6, 400), (False, 5, 400)]


def test_identical_share_counts_boards_whose_harbor_games_did_not_change():
    other = [(False, 8, 377), (True, 10, 377), (False, 6, 377), (False, 5, 377)]
    df = games({**{(1, v): SAME for v in ("own", "match", "3:1", "off")},
                **{(2, v): SAME for v in ("own", "match", "3:1")}, (2, "off"): other})
    assert identical_share(df) == {"trading": 0.5}  # own may differ freely; board 2's "off" game changed


def test_unfinished_finds_games_without_exactly_one_winner():
    nobody = [(False, 9, 9000), (False, 7, 9000), (False, 6, 9000), (False, 5, 9000)]
    df = games({(1, "match"): SAME, (2, "match"): SAME, (2, "off"): nobody})
    assert unfinished(df) == {(2, "trading")}


def test_thin_samples_count_as_too_few():
    assert mean_range(pd.Series([0] * (MIN_BOARDS - 1))) is None
    assert mean_range(pd.Series([0, 1] * MIN_BOARDS)) is not None


def test_h3_counts_only_the_top_and_bottom_thirds():
    pips = pd.Series(range(90))
    d3 = pd.Series([0] * 30 + [0] * 30 + [1] * 30)  # the top third gains 100 points
    r, n = h3_diff(d3, pips)
    assert n == 60
    assert round(r[0], 6) == 1.0
