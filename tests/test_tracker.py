"""The card tracker: each bot's estimate of the other hands, from public information only.

Three games with 4 Watchers (F bots that keep a tracker and check it after
every move against the real hands, which only the test can see).
"""

from catanatron import ActionType
from catanatron.players.value import ValueFunctionPlayer

import pytest

from catan.board.examples import EXAMPLE_BOARD
from catan.sim.runner import run_game
from catan.sim.tracker import CT_RESOURCES, CardTracker


def real_hand(game, color):
    i = game.state.color_to_index[color]
    return {r: game.state.player_state[f"P{i}_{r}_IN_HAND"] for r in CT_RESOURCES}


class Watcher(ValueFunctionPlayer):
    """An F bot that keeps a tracker and checks it after every move."""

    def __init__(self, color):
        super().__init__(color)
        self.tracker = CardTracker(color)
        self.moves_heard = 0
        self.exact_checks = self.exact_mismatches = self.size_mismatches = 0
        self.hidden_steals = []  # (thief's expected gain, stolen card) for steals this bot didn't see

    def after_move(self, game, setup):
        self.moves_heard += 1
        before = {c: self.tracker.expected(c) for c in game.state.colors}
        self.tracker.update(game)
        for color in game.state.colors:
            truth = real_hand(game, color)
            if sum(self.tracker.estimate(color).values()) != sum(truth.values()):
                self.size_mismatches += 1
            if color != self.color and self.tracker.is_exact(color):
                self.exact_checks += 1
                self.exact_mismatches += self.tracker.estimate(color) != truth
        record = game.state.action_records[-1]
        if record.action.action_type == ActionType.MOVE_ROBBER and record.result is not None:
            thief, victim = record.action.color, record.action.value[1]
            if self.color not in (thief, victim) and sum(v > 0 for v in before[victim].values()) >= 2:
                after = self.tracker.expected(thief)
                gained = {r: after[r] - before[thief][r] for r in CT_RESOURCES}
                self.hidden_steals.append((gained, record.result, self.tracker.is_exact(thief)))


@pytest.fixture(scope="module")
def games():
    played = []
    for seed in (1, 2, 3):
        game = run_game(EXAMPLE_BOARD, [Watcher] * 4, seed)
        played.append(game)
    return played


def watchers(games):
    return [p for game in games for p in game.state.players]


def test_players_hear_every_move(games):
    for game in games:
        for player in game.state.players:
            assert player.moves_heard == len(game.state.action_records)


def test_when_the_tracker_says_exact_it_is_right(games):
    assert sum(w.exact_checks for w in watchers(games)) > 1000
    assert sum(w.exact_mismatches for w in watchers(games)) == 0


def test_estimates_always_add_up_to_the_hand_size(games):
    assert sum(w.size_mismatches for w in watchers(games)) == 0


def test_a_hidden_steal_stays_hidden(games):
    cases = [case for w in watchers(games) for case in w.hidden_steals]
    assert cases, "no steal between two other players in these games"
    for gained, stolen, thief_exact in cases:
        assert sum(gained.values()) == pytest.approx(1)  # the thief gained exactly one card
        assert gained[stolen] < 0.999  # ... but the watcher doesn't know which
        assert not thief_exact
