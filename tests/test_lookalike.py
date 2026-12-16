"""Look-alike scoring: an opening's nearest openings in the reference data (Strategizer v1)."""

import numpy as np
import pandas as pd

from catan.board.examples import EXAMPLE_BOARD
from catan.board.harbors import CORNER_HARBOR_SPOT
from catan.board.production import spot
from catan.strategizer.lookalike import PIP_COLS, harbor_kind, nearest, opening_features, win_stats


def test_harbor_kind_prefers_two_to_one():
    assert harbor_kind([None, "3:1"]) == "3:1"
    assert harbor_kind(["3:1", "ore"]) == "2:1"
    assert harbor_kind([None, None]) == "none"


def test_opening_features_add_both_corners():
    b = EXAMPLE_BOARD
    c1, c2 = 20, min(CORNER_HARBOR_SPOT)  # an inland corner and a harbor corner
    f = opening_features(b, [c1, c2])
    assert sum(f[c] for c in PIP_COLS) == spot(b, c1).pips + spot(b, c2).pips
    for c in PIP_COLS:
        r = c.removeprefix("pips_")
        assert f[c] == spot(b, c1).pips_by_resource.get(r, 0) + spot(b, c2).pips_by_resource.get(r, 0)
    assert f["harbor"] == harbor_kind([b.harbor_at(c1), b.harbor_at(c2)]) != "none"


def test_nearest_uses_pips_and_harbor_penalty():
    ref = pd.DataFrame({**{c: [0, 0, 0] for c in PIP_COLS}, "harbor": ["none", "2:1", "none"]})
    ref.loc[2, "pips_ore"] = 1  # 1 + 5 x 1 = 6 away from an all-zero opening; row 1 is 9 away (harbor kind)
    q = pd.DataFrame({**{c: [0] for c in PIP_COLS}, "harbor": ["none"]})
    idx, dist = nearest(ref, q, k=2)
    assert idx.tolist() == [[0, 2]] and dist.tolist() == [[0, 6]]


def test_nearest_weighs_total_pips():
    # q has 15 pips. ref 0 matches each resource closely but has 20 pips; ref 1 is lopsided but has 12.
    # Per resource alone ref 0 is nearer (5 vs 9); with total pips weighted (5 x 25 vs 5 x 9) ref 1 is.
    ref = pd.DataFrame([[4, 4, 4, 4, 4], [3, 3, 3, 3, 0]], columns=PIP_COLS).assign(harbor="none")
    q = pd.DataFrame([[3, 3, 3, 3, 3]], columns=PIP_COLS).assign(harbor="none")
    idx, dist = nearest(ref, q, k=1)
    assert idx.tolist() == [[1]] and dist.tolist() == [[9 + 5 * 9]]


def test_nearest_breaks_ties_by_lower_position_and_caps_k():
    ref = pd.DataFrame({**{c: [1, 1, 1] for c in PIP_COLS}, "harbor": ["none"] * 3})
    q = pd.DataFrame({**{c: [1] for c in PIP_COLS}, "harbor": ["none"]})
    idx, dist = nearest(ref, q, k=10)
    assert idx.tolist() == [[0, 1, 2]] and dist.shape == (1, 3)


def test_win_stats_counts_and_range():
    s = win_stats(np.array([1, 0, 1, 0]), np.array([[0, 1, 2]]), np.array([[0.0, 1.0, 2.0]]))
    assert s.loc[0, "n"] == 3 and s.loc[0, "wins"] == 2 and s.loc[0, "mean_dist"] == 1.0
    assert s.loc[0, "lo"] < 2 / 3 < s.loc[0, "hi"]
    assert abs(s.loc[0, "rate"] - 2 / 3) < 1e-9
