"""The draft for the Strategizer: pick order, predicted picks, candidate openings (v1)."""

import time

import pytest

from catan.board.generate import generate_board
from catan.board.grid import CORNER_NEIGHBORS
from catan.board.harbors import CORNER_HARBOR_SPOT
from catan.board.placement import is_legal
from catan.strategizer.draft import (check_placed, draft_options, first_candidates, pick_numbers, predict_draft,
                                     spots_to_head_for)


def test_pick_numbers():
    assert pick_numbers(1) == (1, 8) and pick_numbers(4) == (4, 5)


def test_predict_draft_keeps_fixed_picks_and_obeys_the_distance_rule():
    picks = predict_draft(generate_board(5), {1: 36, 3: 8})
    assert picks[0] == 36 and picks[2] == 8 and len(set(picks)) == 8
    assert all(is_legal(c, picks[:i]) for i, c in enumerate(picks))


def test_predict_draft_is_repeatable():
    b = generate_board(5)
    assert predict_draft(b, {}) == predict_draft(b, {})


def test_fixed_pick_that_is_not_open_raises():
    with pytest.raises(ValueError):
        predict_draft(generate_board(5), {1: 36, 2: 36})


def test_check_placed_finds_repeats_and_neighbors():
    c = 10
    n = next(iter(CORNER_NEIGHBORS[c]))
    assert check_placed([c, c]) and check_placed([c, n]) and check_placed(list(range(0, 54, 6))[:9])
    assert check_placed([]) == [] and check_placed([0, 20]) == []


def test_first_candidates_add_harbor_corners():
    b = generate_board(5)
    cands = first_candidates(b, [])
    assert len(set(cands)) == len(cands) and 15 <= len(cands) <= 18
    assert any(c in CORNER_HARBOR_SPOT for c in cands)


def test_seat_4_has_nothing_between_and_seat_1_has_six():
    b = generate_board(5)
    o4 = draft_options(b, 4, [])
    assert len(o4.before) == 3 and all(len(v) == 0 for v in o4.between.values())
    t = time.time()
    o1 = draft_options(b, 1, [])
    assert time.time() - t < 5
    assert len(o1.before) == 0 and all(len(v) == 6 for v in o1.between.values())


def test_options_never_use_a_taken_spot():
    b = generate_board(5)
    o = draft_options(b, 2, [36])
    assert o.before == (36,) and o.marked == 1
    for first, second in o.pairs:
        taken = [*o.before, first, *o.between[first]]
        assert first not in o.before and is_legal(first, o.before) and is_legal(second, taken)


def test_both_picks_marked_gives_one_pair():
    b = generate_board(5)
    picks = predict_draft(b, {})
    assert draft_options(b, 2, picks[:7]).pairs == ((picks[1], picks[6]),)


def test_spots_to_head_for_are_two_roads_away_and_open():
    b = generate_board(5)
    out = spots_to_head_for(b, [36], [36])
    assert 1 <= len(out[36]) <= 3
    for s in out[36]:
        assert s.corner not in CORNER_NEIGHBORS[36]
        assert any(s.corner in CORNER_NEIGHBORS[m] for m in CORNER_NEIGHBORS[36])
