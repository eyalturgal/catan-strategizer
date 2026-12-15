"""S9: the three harbor versions of a board, and how much each player used harbors and lost to 7s.

Design: docs/superpowers/specs/2026-12-15-s9-harbors-design.md.
"""

from catanatron import ActionType

from catan.board.examples import EXAMPLE_BOARD
from catan.sim.harbor_versions import harbor_use, harbor_versions, match_and_off
from catan.sim.runner import COLORS, run_game

# Example board: red first on 31 (wood 2, ore 5, sheep 4), second on 33 (wheat 4, wood 5),
# so wood 7, ore 5, sheep 4, wheat 4, brick 0. 31 and 33 are not neighbors; 33 is on the
# wood 2:1 (spot 7). Corner 10 is on a 3:1 (spot 2); corner 14 touches no harbor.


def test_match_and_off_ties_follow_the_usual_order():
    assert match_and_off({"wood": 7, "brick": 0, "sheep": 4, "wheat": 4, "ore": 5}) == ("wood", "brick")
    assert match_and_off({"wood": 3, "brick": 3, "sheep": 0, "wheat": 0, "ore": 3}) == ("wood", "sheep")
    assert match_and_off({"wood": 0, "brick": 0, "sheep": 0, "wheat": 0, "ore": 0}) == ("wood", "wood")


def test_harbor_versions_on_the_example_board():
    v = harbor_versions(EXAMPLE_BOARD, 31, 33)
    assert (v.spot, v.match, v.off, v.pips_match) == (7, "wood", "brick", 7)
    assert [v.boards[k].harbors[7] for k in ("match", "3:1", "off")] == ["wood", "3:1", "brick"]
    assert v.already == {"match": True, "3:1": False, "off": False}
    assert v.boards["match"] == EXAMPLE_BOARD


def test_harbor_versions_skips():
    assert harbor_versions(EXAMPLE_BOARD, 10, 33) == "first on a harbor"
    assert harbor_versions(EXAMPLE_BOARD, 31, 14) == "no harbor open"


def test_harbor_use_adds_up_to_the_game_record():
    game = run_game(EXAMPLE_BOARD, ["F"] * 4, seed=7)
    uses = [harbor_use(game, c) for c in COLORS]
    records = [r.action for r in game.state.action_records]
    assert sum(u["discarded"] for u in uses) == sum(a.action_type == ActionType.DISCARD_RESOURCE for a in records)
    trades = [a for a in records if a.action_type == ActionType.MARITIME_TRADE]
    assert trades, "this game should have some bank trades to count"
    assert sum(u["bank_4to1"] + u["bank_3to1"] + u["bank_2to1"] for u in uses) == len(trades)
    assert sum(u["bank_4to1"] for u in uses) == sum(sum(x is not None for x in a.value[:4]) == 4 for a in trades)
