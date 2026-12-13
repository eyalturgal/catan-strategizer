"""Forced openings (for Gate 1): one player's two setup picks follow a rule."""

import pytest
from catanatron import ActionType, Color

from catan.board.examples import EXAMPLE_BOARD
from catan.board.placement import open_spots
from catan.board.production import spot
from catan.sim.forced import forced_bot, pick_corner
from catan.sim.runner import run_game
from catan.sim.trader import Trader, parse_bot
from catan.sim.translate import NODE_TO_CORNER


def settlement_order(game):
    """(color, corner) of the 8 setup settlements, in the order they were placed."""
    out = []
    for record in game.state.action_records:
        a = record.action
        if a.action_type == ActionType.BUILD_SETTLEMENT:
            out.append((a.color.value, NODE_TO_CORNER[a.value]))
        if len(out) == 8:
            break
    return out


def forced_picks(board, mode, seed, base="F"):
    rest = parse_bot(base)
    game = run_game(board, [forced_bot(base, mode, board), rest, rest, rest], seed=seed)
    order = settlement_order(game)
    picks = []
    for i, (color, corner) in enumerate(order):
        if color == "RED":  # bots[0] plays red
            taken = [c for _, c in order[:i]]
            picks.append((corner, open_spots(taken)))
    return picks


# --- The rule itself --------------------------------------------------------------

def test_strong_takes_the_most_pips():
    open_corners = list(range(54))
    best = max(spot(EXAMPLE_BOARD, c).pips for c in open_corners)
    assert spot(EXAMPLE_BOARD, pick_corner(EXAMPLE_BOARD, open_corners, "strong")).pips == best


def test_weak_takes_an_inland_corner_at_the_one_third_point():
    """Two thirds of the open inland corners (touching 3 hexes) are better."""
    open_corners = list(range(54))
    inland = [c for c in open_corners if len(spot(EXAMPLE_BOARD, c).hexes) == 3]
    ranked = sorted(inland, key=lambda c: (spot(EXAMPLE_BOARD, c).pips, c))
    assert pick_corner(EXAMPLE_BOARD, open_corners, "weak") == ranked[len(ranked) // 3]


def test_weak_is_never_a_coastal_corner_while_inland_ones_are_open():
    inland = next(c for c in range(54) if len(spot(EXAMPLE_BOARD, c).hexes) == 3)
    coastal = [c for c in range(54) if len(spot(EXAMPLE_BOARD, c).hexes) < 3][:4]
    assert pick_corner(EXAMPLE_BOARD, coastal + [inland], "weak") == inland


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        pick_corner(EXAMPLE_BOARD, list(range(54)), "medium")


# --- In a real game ---------------------------------------------------------------

@pytest.mark.parametrize("mode", ["strong", "weak"])
def test_forced_player_follows_the_rule_at_both_picks(mode):
    picks = forced_picks(EXAMPLE_BOARD, mode, seed=11)
    assert len(picks) == 2
    for corner, open_corners in picks:
        assert corner == pick_corner(EXAMPLE_BOARD, open_corners, mode)


def test_strong_starts_have_more_pips_than_weak_ones():
    for seed in (11, 12):
        strong = sum(spot(EXAMPLE_BOARD, c).pips for c, _ in forced_picks(EXAMPLE_BOARD, "strong", seed))
        weak = sum(spot(EXAMPLE_BOARD, c).pips for c, _ in forced_picks(EXAMPLE_BOARD, "weak", seed))
        assert strong > weak


def test_forced_bot_has_a_readable_name():
    assert forced_bot("F", "strong", EXAMPLE_BOARD).name == "F forced strong"


def test_a_trader_can_be_forced_and_stays_a_trader():
    make = forced_bot("T(max_offers=1)", "weak", EXAMPLE_BOARD)
    assert make.name == parse_bot("T(max_offers=1)").name + " forced weak"
    player = make(Color.RED)
    assert isinstance(player, Trader)
    assert player.dials.max_offers == 1


def test_a_forced_trader_follows_the_rule_among_traders():
    picks = forced_picks(EXAMPLE_BOARD, "weak", seed=11, base="T")
    assert len(picks) == 2
    for corner, open_corners in picks:
        assert corner == pick_corner(EXAMPLE_BOARD, open_corners, "weak")
