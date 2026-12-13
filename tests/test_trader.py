"""Judging a trade: my gain, the partner's, the leader, and Longest Road or Largest Army swings."""

import pytest
from catanatron import ActionType, Game
from catanatron.models.enums import ActionRecord
from catanatron.state_functions import get_visible_victory_points

from catan.board.examples import EXAMPLE_BOARD
from catan.sim.runner import COLORS, _make, dice_stream
from catan.sim.trader import (
    SWING_UNITS,
    Dials,
    acceptance_chance,
    cards_short,
    closeness,
    gain,
    position_score,
    swing,
    trade_value,
    weight,
)
from catan.sim.translate import to_catanatron_map

EMPTY = {"WOOD": 0, "BRICK": 0, "SHEEP": 0, "WHEAT": 0, "ORE": 0}


def set_key(game, color, key, value):
    game.state.player_state[f"P{game.state.color_to_index[color]}_{key}"] = value


def set_hand(game, color, hand):
    for r, n in {**EMPTY, **hand}.items():
        set_key(game, color, f"{r}_IN_HAND", n)


@pytest.fixture
def mid_game():
    """A game 30 player-turns in (4 F bots, example board), with seat 1's hand set to ORE 4, WHEAT 1."""
    game = Game([_make("F", c) for c in COLORS], seed=1, catan_map=to_catanatron_map(EXAMPLE_BOARD),
                vps_to_win=10, discard_limit=7, friendly_robber=False)
    dice = dice_stream(1)
    while game.state.num_turns < 30:
        action = game.state.current_player().decide(game, game.playable_actions)
        record = ActionRecord(action=action, result=next(dice)) if action.action_type == ActionType.ROLL else None
        game.execute(action, action_record=record)
    me = game.state.colors[0]
    set_hand(game, me, {"ORE": 4, "WHEAT": 1})
    return game, me


def test_weight_examples():
    d = Dials()
    assert weight(5, 2, None, d) == 0                       # partner 3 behind me
    assert weight(5, 5, None, d) == pytest.approx(0.6)      # level
    assert weight(5, 7, None, d) == pytest.approx(1.0)      # 2 ahead
    assert weight(5, 3, 9, d) == pytest.approx(0.2 - 0.5)   # runaway leader: helping a trailer is a plus


def test_the_weight_depends_on_the_gap_not_a_fixed_limit():
    assert weight(9, 9, None, Dials()) == weight(3, 3, None, Dials())


def test_cards_short():
    assert cards_short({}) == 2
    assert cards_short({"WOOD": 1, "BRICK": 1}) == 0
    assert cards_short({"ORE": 3, "WHEAT": 1}) == 1


def test_dials_name():
    assert Dials().name() == "T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)"


def test_completing_a_city_is_a_gain(mid_game):
    # ORE 4, WHEAT 1: an ore for a wheat completes a city and costs nothing else.
    # (F's formula is the judge: with ORE 3, WHEAT 1, SHEEP 1, giving the sheep for the
    # wheat scores -2.5, because F counts the lost settlement progress more.)
    game, me = mid_game
    assert gain(game, me, {"ORE": 1}, {"WHEAT": 1}) > 0
    assert gain(game, me, {"WHEAT": 1}, {"ORE": 1}) < 0


def test_gain_uses_the_given_hand_and_changes_nothing(mid_game):
    game, me = mid_game
    before = dict(game.state.player_state)
    same = gain(game, me, {"ORE": 1}, {"WHEAT": 1}, hand={**EMPTY, "ORE": 4, "WHEAT": 1})
    assert game.state.player_state == before
    assert same == gain(game, me, {"ORE": 1}, {"WHEAT": 1})
    other = gain(game, me, {"ORE": 1}, {"WHEAT": 1}, hand={**EMPTY, "ORE": 1, "SHEEP": 2})
    assert other != same  # judged on the hand it was given


def test_swing_longest_road(mid_game):
    game, _ = mid_game
    partner, leader = game.state.colors[1], game.state.colors[2]
    for color, length, holds in ((leader, 6, True), (partner, 5, False)):
        set_key(game, color, "LONGEST_ROAD_LENGTH", length)
        set_key(game, color, "HAS_ROAD", holds)
    before, after = {**EMPTY, "WOOD": 1}, {**EMPTY, "WOOD": 2, "BRICK": 2}
    assert swing(game, partner, leader, before, after)
    assert not swing(game, partner, leader, after, after)  # nothing new


def test_swing_largest_army(mid_game):
    game, _ = mid_game
    partner, leader = game.state.colors[1], game.state.colors[2]
    for color, knights, holds in ((leader, 3, True), (partner, 3, False)):
        set_key(game, color, "PLAYED_KNIGHT", knights)
        set_key(game, color, "HAS_ARMY", holds)
    before, after = {**EMPTY, "ORE": 1, "WHEAT": 1}, {**EMPTY, "ORE": 1, "WHEAT": 1, "SHEEP": 1}
    assert swing(game, partner, leader, before, after)
    assert not swing(game, partner, leader, before, before)


def test_trade_value_is_the_sum_of_its_parts(mid_game):
    game, me = mid_game
    partner = game.state.colors[1]
    d = Dials()
    partner_hand = {**EMPTY, "WHEAT": 2, "WOOD": 1}
    gives, gets = {"ORE": 1}, {"WHEAT": 1}
    vp = {c: get_visible_victory_points(game.state, c) for c in game.state.colors}
    others = [c for c in game.state.colors if c not in (me, partner)]
    leader = max(others, key=lambda c: vp[c])
    w = weight(vp[me], vp[partner], vp[leader], d)
    after = {r: partner_hand[r] - gets.get(r, 0) + gives.get(r, 0) for r in partner_hand}
    bonus = d.team_up * SWING_UNITS if (vp[leader] - vp[partner] >= 2
                                        and swing(game, partner, leader, partner_hand, after)) else 0
    expected = gain(game, me, gives, gets) - w * gain(game, partner, gets, gives, hand=partner_hand) + bonus
    assert trade_value(game, me, partner, gives, gets, partner_hand, d) == pytest.approx(expected)


def test_acceptance_chance():
    """Human-like table (design 5.3): 72% if F's "closer to a settlement or city" measure goes up, else 22%."""
    assert acceptance_chance(Dials(), {}, {}) == 1.0
    human = Dials(table="human")
    # Closer to a city (second wheat)
    assert acceptance_chance(human, {"ORE": 3, "WHEAT": 1}, {"ORE": 3, "WHEAT": 2}) == 0.72
    # Already able to build a road, and the trade completes a settlement: still closer, so 72%
    assert acceptance_chance(human, {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "ORE": 1},
                             {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "WHEAT": 1}) == 0.72
    # Further from both (a city's wheat for a fourth ore)
    assert acceptance_chance(human, {"ORE": 3, "WHEAT": 2}, {"ORE": 4, "WHEAT": 1}) == 0.22
    # No change (a spare wood for a second brick)
    assert acceptance_chance(human, {"WOOD": 2, "BRICK": 1}, {"WOOD": 1, "BRICK": 2}) == 0.22


def test_closeness_is_fs_own_measure(mid_game):
    """Between two hands of the same size, F's score moves by exactly 100 x the change in closeness."""
    game, me = mid_game
    pairs = [({"ORE": 4, "WHEAT": 1}, {"ORE": 3, "WHEAT": 2}),
             ({"WOOD": 1, "BRICK": 1, "SHEEP": 1, "ORE": 1}, {"WOOD": 1, "BRICK": 1, "SHEEP": 1, "WHEAT": 1}),
             ({"WOOD": 2, "BRICK": 1}, {"WOOD": 1, "BRICK": 2}),
             ({"SHEEP": 3}, {"WHEAT": 1, "ORE": 2})]
    for a, b in pairs:
        set_hand(game, me, a)
        before = position_score(game, me)
        set_hand(game, me, b)
        after = position_score(game, me)
        assert after - before == pytest.approx(100 * (closeness(b) - closeness(a)))
