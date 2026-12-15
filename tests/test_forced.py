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


# --- T2: second-pick plans (fill in, focused) ---------------------------------------

from catan.sim.forced import FOCUS_PLANS, PLANS, focus_plan, pick_second, plan_bot  # noqa: E402


def plan_pips(c, plan, board=EXAMPLE_BOARD):
    s = spot(board, c)
    return sum(s.pips_by_resource.get(r, 0) for r in FOCUS_PLANS[plan])


def new_types(first, c, board=EXAMPLE_BOARD):
    have = set(spot(board, first).pips_by_resource)
    return len(set(spot(board, c).pips_by_resource) - have)


def best_corner():
    return max(range(54), key=lambda c: (spot(EXAMPLE_BOARD, c).pips, -c))


def test_fill_adds_the_most_new_types():
    first = best_corner()
    open_corners = open_spots([first])
    pick = pick_second(EXAMPLE_BOARD, first, open_corners, "fill")
    most = max(new_types(first, c) for c in open_corners)
    assert new_types(first, pick) == most
    tied = [c for c in open_corners if new_types(first, c) == most]
    assert spot(EXAMPLE_BOARD, pick).pips == max(spot(EXAMPLE_BOARD, c).pips for c in tied)


def test_focus_plan_follows_the_first_settlement():
    cities = [c for c in range(54) if plan_pips(c, "cities") > plan_pips(c, "roads")]
    roads = [c for c in range(54) if plan_pips(c, "roads") > plan_pips(c, "cities")]
    ties = [c for c in range(54) if plan_pips(c, "roads") == plan_pips(c, "cities")]
    assert cities and roads and ties
    assert focus_plan(EXAMPLE_BOARD, cities[0]) == "cities"
    assert focus_plan(EXAMPLE_BOARD, roads[0]) == "roads"
    assert focus_plan(EXAMPLE_BOARD, ties[0]) == "roads"


def test_focused_takes_the_most_plan_pips():
    first = best_corner()
    plan = focus_plan(EXAMPLE_BOARD, first)
    open_corners = open_spots([first])
    pick = pick_second(EXAMPLE_BOARD, first, open_corners, "focused")
    most = max(plan_pips(c, plan) for c in open_corners)
    assert plan_pips(pick, plan) == most
    tied = [c for c in open_corners if plan_pips(c, plan) == most]
    assert spot(EXAMPLE_BOARD, pick).pips == max(spot(EXAMPLE_BOARD, c).pips for c in tied)


def test_unknown_plan_raises():
    with pytest.raises(ValueError):
        pick_second(EXAMPLE_BOARD, 0, [5, 6], "ows")
    with pytest.raises(ValueError):
        plan_bot("F", "ows", EXAMPLE_BOARD)


def red_setup(board, seed, first_bot):
    rest = parse_bot("F")
    game = run_game(board, [first_bot, rest, rest, rest], seed=seed)
    order = settlement_order(game)
    reds = [i for i, (color, _) in enumerate(order) if color == "RED"]
    return order, reds


@pytest.mark.parametrize("plan", PLANS)
def test_plan_bot_keeps_the_bots_first_pick(plan):
    """The first pick is the bot's own; only the second follows the plan (any seat, seat 4 included)."""
    seats = set()
    for seed in range(1, 9):
        plain, plain_reds = red_setup(EXAMPLE_BOARD, seed, parse_bot("F"))
        order, reds = red_setup(EXAMPLE_BOARD, seed, plan_bot("F", plan, EXAMPLE_BOARD))
        seats.add(reds[0])
        first = order[reds[0]][1]
        assert first == plain[plain_reds[0]][1]
        taken = [c for _, c in order[:reds[1]]]
        assert order[reds[1]][1] == pick_second(EXAMPLE_BOARD, first, open_spots(taken), plan)
    assert len(seats) > 1  # more than one seat was tried


def test_plan_bot_works_for_traders():
    bot = plan_bot("T(table=human)", "focused", EXAMPLE_BOARD)
    rest = parse_bot("T(table=human)")
    game = run_game(EXAMPLE_BOARD, [bot, rest, rest, rest], seed=3)
    assert game.winning_color() is not None
    assert bot.name.endswith("plan focused")


# --- S9: red's second settlement on a harbor -------------------------------------------
# Example board facts: harbor corner 33 has 9 pips (the wood 2:1, spot 7); corners 10 and
# 49 have 7 pips and 2 resource types each; 28, 31 and 39 touch no harbor.

def test_pick_harbor_takes_the_best_open_harbor_corner():
    from catan.sim.forced import pick_harbor

    assert pick_harbor(EXAMPLE_BOARD, range(54)) == 33
    assert pick_harbor(EXAMPLE_BOARD, [c for c in range(54) if c != 33]) == 10  # 10 and 49 tie: lower corner
    assert pick_harbor(EXAMPLE_BOARD, [28, 31, 39]) is None  # no harbor corner open


@pytest.mark.parametrize("seed", [3, 7, 11])
def test_harbor_bot_forces_only_the_second_pick(seed):
    from catan.sim.forced import harbor_bot, pick_harbor
    from catan.sim.runner import start_corners

    plain = run_game(EXAMPLE_BOARD, ["F"] * 4, seed=seed, setup_only=True)
    forced = run_game(EXAMPLE_BOARD, [harbor_bot("F", EXAMPLE_BOARD), "F", "F", "F"], seed=seed, setup_only=True)
    first, second = start_corners(forced)[Color.RED]
    assert first == start_corners(plain)[Color.RED][0]
    order = settlement_order(forced)
    before = [c for _, c in order[:order.index(("RED", second))]]
    assert second == pick_harbor(EXAMPLE_BOARD, open_spots(before))


def test_harbor_bot_has_a_readable_name():
    from catan.sim.forced import harbor_bot

    assert harbor_bot("F", EXAMPLE_BOARD).name == "F harbor"
