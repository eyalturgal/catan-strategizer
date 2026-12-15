"""Rebuilding Catan Trainer's measures from our games: draft picks and opening flags."""

import pandas as pd
import pytest

from catan.analysis.trainer import draft_picks, opening_flags
from catan.board.examples import EXAMPLE_BOARD

# The example board, checked by hand (docs/FINDINGS.md, Phase 1): its best spots are
# corners 28, 31, 39 and 44 at 11 pips, then 14, 25, 40 and 45 at 10 pips.
# Neighbors: 28 (22, 33, 34), 31 (25, 36, 37), 39 (34, 43, 44), 8 (4, 12, 13), 14 (9, 10, 19).
BOARDS = {"ex": EXAMPLE_BOARD}


def setup(rows):
    """rows: (seat, corner) in the order placed."""
    return pd.DataFrame([{"batch": "b", "game_seed": 1, "board_id": "ex", "move": 2 * i, "seat": s, "corner": c}
                         for i, (s, c) in enumerate(rows)])


DRAFT = [(1, 28), (2, 39), (3, 8), (4, 31), (4, 14), (3, 45)]


def test_draft_picks_replay_the_draft_in_order():
    shuffled = setup(DRAFT).sample(frac=1, random_state=3)
    p = draft_picks(shuffled, BOARDS)
    cols = ["seat", "pick", "corner", "pips", "best_open", "gap", "open_10plus", "open_11plus"]
    assert p[cols].values.tolist() == [
        [1, 1, 28, 11, 11, 0, 8, 4],   # empty board
        [2, 1, 39, 11, 11, 0, 7, 3],   # 28 gone
        [3, 1, 8, 9, 11, 2, 5, 1],     # 39 blocks 44: only 31 is left at 11 pips; 9 pips gives up 2
        [4, 1, 31, 11, 11, 0, 5, 1],
        [4, 2, 14, 10, 10, 0, 3, 0],   # seat 4's second settlement; 31 blocks 25
        [3, 2, 45, 10, 10, 0, 2, 0],
    ]


def test_draft_picks_refuse_an_illegal_corner():
    with pytest.raises(ValueError, match="corner 34"):
        draft_picks(setup([(1, 28), (2, 34)]), BOARDS)  # 34 touches 28


def players(rows):
    """rows: (seat, board, won, wood, brick, sheep, wheat, ore)."""
    return pd.DataFrame([{"batch": "b", "game_seed": 1, "seat": s, "board_id": bd, "won": w, "pips_wood": a,
                          "pips_brick": b, "pips_sheep": c, "pips_wheat": d, "pips_ore": e}
                         for s, bd, w, a, b, c, d, e in rows])


def test_opening_flags():
    ps = players([(1, "t", True, 5, 5, 0, 4, 3),    # misses sheep, has ore: a tie counts as covered
                  (2, "t", False, 9, 5, 0, 0, 0),   # misses sheep and ore, no wheat, a 9-pip first spot
                  (3, "u", False, 5, 0, 5, 5, 5),   # misses brick, the only scarcest
                  (4, "u", False, 5, 2, 5, 5, 0)])
    picks = pd.DataFrame({"batch": "b", "game_seed": 1, "seat": [1, 2, 3, 4, 1, 2, 3, 4],
                          "pick": [1] * 4 + [2] * 4, "pips": [10, 9, 12, 11, 3, 13, 3, 3]})
    boards = pd.DataFrame({"board_id": ["t", "u"], "scarcest": ["sheep,ore", "brick"]})
    f = opening_flags(ps, picks, boards)
    assert f["first_pips"].tolist() == [10, 9, 12, 11]
    assert f["low_production"].tolist() == [False, True, False, False]
    assert f["no_wheat"].tolist() == [False, True, False, False]
    assert f["missed_scarcity"].tolist() == [False, True, True, False]
    assert f["won"].tolist() == [True, False, False, False]

    # The other tie rule: only the first tied resource in the usual order (wood, brick, sheep, wheat, ore)
    # counts, so on "sheep,ore" player 1 (no sheep) is flagged too
    first = opening_flags(ps, picks, boards, ties="first")
    assert first["missed_scarcity"].tolist() == [True, True, True, False]


def test_mixing_seats_keeps_values_only_some_seats_have():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from trainer_compare import median_of, weighted

    per_seat = {1: pd.Series([12, 12, 13, 13]), 2: pd.Series([10, 11, 11, 12])}
    mixed = weighted(per_seat, {1: 1, 2: 1})
    assert mixed.to_dict() == {10: 0.125, 11: 0.25, 12: 0.375, 13: 0.25}
    assert median_of(mixed) == 12
