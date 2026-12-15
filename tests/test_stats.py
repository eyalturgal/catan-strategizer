"""Statistics helpers, checked against known values."""

import math

import pytest

from catan.stats import chi2_sf, ratio_range, wilson


def test_wilson_matches_the_50_game_finding():
    # docs/FINDINGS.md: the recorder won 25 of 50, range 37% to 63%
    lo, hi = wilson(25, 50)
    assert round(lo, 2) == 0.37 and round(hi, 2) == 0.63


def test_wilson_never_leaves_0_to_1():
    assert wilson(0, 20)[0] == 0
    assert wilson(20, 20)[1] == pytest.approx(1)


def test_wilson_narrows_with_more_games():
    small = wilson(25, 100)
    big = wilson(250, 1000)
    assert big[1] - big[0] < small[1] - small[0]


def test_chi2_sf_at_the_usual_cutoff():
    # 7.815 is the textbook 5% cutoff for 3 degrees of freedom
    assert chi2_sf(7.815, 3) == pytest.approx(0.05, abs=0.001)


def test_chi2_sf_matches_the_closed_form_for_3_degrees():
    x = 9.02
    closed = math.erfc(math.sqrt(x / 2)) + math.sqrt(2 * x / math.pi) * math.exp(-x / 2)
    assert chi2_sf(x, 3) == pytest.approx(closed, rel=1e-6)


def test_two_sided_p_known_values():
    from catan.stats import two_sided_p

    assert two_sided_p(1.96) == pytest.approx(0.05, abs=0.0005)
    assert two_sided_p(-1.96) == pytest.approx(0.05, abs=0.0005)
    assert two_sided_p(0) == pytest.approx(1)


def test_paired_diff():
    from catan.stats import paired_diff

    mean, lo, hi = paired_diff([1, 0, 1, 1], [0, 0, 1, 0])
    assert mean == 0.5 and lo < 0.5 < hi
    assert paired_diff([1, 1], [1, 1]) == (0.0, 0.0, 0.0)


def test_ratio_range_log_method():
    # 10 of 100 vs 20 of 100: ratio 0.5; spread sqrt(1/10 - 1/100 + 1/20 - 1/100) = 0.3606 in log terms
    lo, hi = ratio_range(10, 100, 20, 100)
    assert lo == pytest.approx(0.5 * math.exp(-1.96 * math.sqrt(0.13)), abs=1e-9)  # 0.247
    assert hi == pytest.approx(0.5 * math.exp(1.96 * math.sqrt(0.13)), abs=1e-9)   # 1.014


def test_ratio_range_narrows_with_more_games():
    lo1, hi1 = ratio_range(10, 100, 20, 100)
    lo2, hi2 = ratio_range(1000, 10000, 2000, 10000)
    assert lo1 < lo2 < 0.5 < hi2 < hi1


def test_ratio_range_needs_a_win_on_each_side():
    assert all(math.isnan(x) for x in ratio_range(0, 10, 5, 10))
    assert all(math.isnan(x) for x in ratio_range(5, 10, 0, 10))
