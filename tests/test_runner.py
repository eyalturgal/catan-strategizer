"""The game runner: whole games on our boards, with our own dice.

Games use Catanatron's value-function bot (F), the fastest decent bot
(about 1 second per game).
"""

from collections import Counter

import pytest
from catanatron import ActionType

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.placement import is_legal
from catan.board.production import spot
from catan.sim.runner import dice_stream, player_rows, play_game, run_game, start_corners
from catan.sim.translate import NODE_TO_CORNER

BOTS = ["F", "F", "F", "F"]


@pytest.fixture(scope="module")
def example_game():
    return run_game(EXAMPLE_BOARD, BOTS, seed=1)


@pytest.fixture(scope="module")
def example_rows(example_game):
    return player_rows(example_game, EXAMPLE_BOARD, BOTS, seed=1, board_id="example")


def rolls_of(game):
    return [r.result for r in game.state.action_records if r.action.action_type == ActionType.ROLL]


# --- One game -------------------------------------------------------------------

def test_one_row_per_player_in_seats_1_to_4(example_rows):
    assert sorted(r["seat"] for r in example_rows) == [1, 2, 3, 4]
    assert len({r["color"] for r in example_rows}) == 4


def test_exactly_one_winner_with_10_points(example_rows):
    winners = [r for r in example_rows if r["won"]]
    assert len(winners) == 1
    assert winners[0]["points"] >= 10
    assert all(r["points"] < 10 for r in example_rows if not r["won"])


def test_starting_corners_are_what_catanatron_placed(example_game, example_rows):
    placed = {}
    for record in example_game.state.action_records:
        a = record.action
        if a.action_type == ActionType.BUILD_SETTLEMENT:
            placed.setdefault(a.color.value, []).append(NODE_TO_CORNER[a.value])
    for r in example_rows:
        assert [r["start_corner_1"], r["start_corner_2"]] == placed[r["color"]][:2]


def test_starting_spots_are_legal_and_scored_with_our_production_math(example_rows):
    taken = []
    for r in sorted(example_rows, key=lambda r: r["seat"]):
        taken += [r["start_corner_1"], r["start_corner_2"]]
    for i, corner in enumerate(taken):
        assert is_legal(corner, taken[:i] + taken[i + 1:])
    for r in example_rows:
        a, b = spot(EXAMPLE_BOARD, r["start_corner_1"]), spot(EXAMPLE_BOARD, r["start_corner_2"])
        assert r["start_pips"] == a.pips + b.pips
        for resource in ("wood", "brick", "sheep", "wheat", "ore"):
            expected = a.pips_by_resource.get(resource, 0) + b.pips_by_resource.get(resource, 0)
            assert r[f"pips_{resource}"] == expected


def test_rolls_and_sevens_are_counted(example_game, example_rows):
    rolls = rolls_of(example_game)
    assert all(r["rolls"] == len(rolls) for r in example_rows)
    assert all(r["sevens"] == sum(a + b == 7 for a, b in rolls) for r in example_rows)


# --- Our dice ---------------------------------------------------------------------

def test_games_use_our_dice(example_game):
    rolls = rolls_of(example_game)
    stream = dice_stream(1)
    assert rolls == [next(stream) for _ in rolls]


def test_our_dice_are_fair():
    """36,000 rolls: each total within 10% of its expected count (a gap that size
    is about 1 in 1,000 for fair dice on the least likely totals)."""
    stream = dice_stream(123)
    counts = Counter(sum(next(stream)) for _ in range(36_000))
    for total in range(2, 13):
        expected = 1000 * (6 - abs(7 - total))
        assert abs(counts[total] - expected) <= 0.1 * expected + 60, total


def test_same_seed_same_dice_even_with_different_bots():
    """The point of our own dice: two versions of an experiment see the same rolls."""
    a = rolls_of(run_game(EXAMPLE_BOARD, BOTS, seed=5))
    b = rolls_of(run_game(EXAMPLE_BOARD, ["F", "F", "F", "AB:1"], seed=5))
    n = min(len(a), len(b))
    assert a[:n] == b[:n]


# --- Repeats and other boards ---------------------------------------------------

def test_same_seed_same_game():
    assert play_game(EXAMPLE_BOARD, BOTS, seed=2, board_id="example") == play_game(
        EXAMPLE_BOARD, BOTS, seed=2, board_id="example"
    )


def test_a_colonist_board_plays_to_the_end():
    rows = play_game(COLONIST_BOARDS["board1"], BOTS, seed=3, board_id="colonist:board1")
    assert sum(r["won"] for r in rows) == 1
    assert all(r["board_id"] == "colonist:board1" for r in rows)


def test_rows_save_and_load_as_parquet(example_rows, tmp_path):
    import pandas as pd

    from catan.sim.runner import save_rows

    path = tmp_path / "games.parquet"
    save_rows(example_rows, path)
    assert pd.read_parquet(path).to_dict("records") == example_rows


def test_setup_only_stops_after_the_8_placements():
    game = run_game(EXAMPLE_BOARD, BOTS, seed=7, setup_only=True)
    assert not game.state.is_initial_build_phase
    assert not any(r.action.action_type == ActionType.ROLL for r in game.state.action_records)
    assert sum(len(c) for c in start_corners(game).values()) == 8


def test_setup_only_corners_match_the_full_game():
    full = run_game(EXAMPLE_BOARD, BOTS, seed=7)
    assert start_corners(run_game(EXAMPLE_BOARD, BOTS, seed=7, setup_only=True)) == start_corners(full)
