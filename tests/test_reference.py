"""The Strategizer's reference table: recorded bot players with their opening, group and plan (v1)."""

import pandas as pd

from catan.strategizer.lookalike import PIP_COLS
from catan.strategizer.reference import GROUPS, load_reference, name_groups, save_reference, seat_rates, thin_cutoff


def test_name_groups_by_profile():
    f = pd.DataFrame({"dev_bought": [3, 0, 0, 0], "cities": [0, 2, 0, 0]})
    names = name_groups(f, pd.Series([2, 0, 1, 1]))
    assert names.tolist() == ["development cards", "cities first", "roads and settlements", "roads and settlements"]
    assert set(names) == set(GROUPS)


def test_reference_round_trip(tmp_path):
    ref = pd.DataFrame({**{c: [1] for c in PIP_COLS}, "harbor": ["none"], "won": [True], "seat": [1],
                        "group": ["cities first"]})
    save_reference(ref, {"cutoff": 5.0, "checks": {"held_out": True}}, root=tmp_path)
    back, meta = load_reference(root=tmp_path)
    assert meta["cutoff"] == 5.0 and meta["checks"] == {"held_out": True}
    pd.testing.assert_frame_equal(back, ref, check_dtype=False)


def test_load_reference_reads_the_environment_root(tmp_path, monkeypatch):
    ref = pd.DataFrame({**{c: [2] for c in PIP_COLS}, "harbor": ["3:1"], "won": [False], "seat": [2], "group": [None]})
    save_reference(ref, {"cutoff": 1.0}, root=tmp_path)
    monkeypatch.setenv("CATAN_DATA_ROOT", str(tmp_path))
    back, meta = load_reference()
    assert len(back) == 1 and meta["cutoff"] == 1.0


def test_thin_cutoff_is_a_high_percentile_of_mean_distance():
    ref = pd.DataFrame({**{c: [0] * 10 for c in PIP_COLS}, "harbor": ["none"] * 10})
    ref.loc[9, "pips_ore"] = 10  # one odd opening: 100 + 5 x 100 = 600 from each of the others
    cut = thin_cutoff(ref, k=3)
    # 9 openings have mean distance 0, the odd one (0 + 600 + 600) / 3 = 400: the 95th percentile lies between
    assert 0 < cut < 400


def test_seat_rates():
    ref = pd.DataFrame({"seat": [1, 1, 2, 2], "won": [True, False, False, False]})
    rates = seat_rates(ref)
    assert rates[1][0] == 0.5 and rates[2][0] == 0.0 and rates[1][3] == 2
