"""Shared fixtures: three recorded games and the tables built from them.

Three boards of three kinds: the hand-checked example board, one of Eyal's
Colonist screenshot boards, and a generated board. 4 F bots, about 1 second
per game. Used by the summary tests and the check tests.
"""

import pytest
from catanatron import Game
from catanatron.models.enums import CITY, ActionPrompt
from catanatron.players.value import ValueFunctionPlayer

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import generate_board
from catan.data.store import to_frames
from catan.sim.recorder import record_game
from catan.sim.runner import COLORS
from catan.sim.translate import to_catanatron_map

BOTS = ["F", "F", "F", "F"]
GAMES = [  # (board, seed, board_id)
    (EXAMPLE_BOARD, 1, "example"),
    (COLONIST_BOARDS["board1"], 2, "colonist:board1"),
    (generate_board(5), 1_000_005, "gen:5"),
]


@pytest.fixture(scope="session")
def records():
    """(GameRecord, board, seed, board_id) for each of the three games."""
    return [(record_game(board, BOTS, seed, board_id, batch="test"), board, seed, board_id)
            for board, seed, board_id in GAMES]


@pytest.fixture(scope="session")
def raw(records):
    return to_frames([rec.tables for rec, *_ in records])


@pytest.fixture(scope="session")
def s(raw):
    from catan.data.summaries import build_summaries

    return build_summaries(raw)


@pytest.fixture(scope="session")
def trade_records():
    """(GameRecord, board, seed, board_id) for two games of 4 Traders on the example board."""
    from catan.sim.trader import parse_bot

    return [(record_game(EXAMPLE_BOARD, [parse_bot("T")] * 4, seed, "example", batch="test"),
             EXAMPLE_BOARD, seed, "example") for seed in (1, 2)]


@pytest.fixture(scope="session")
def trade_raw(trade_records):
    return to_frames([rec.tables for rec, *_ in trade_records])


@pytest.fixture(scope="session")
def trade_s(trade_raw):
    from catan.data.summaries import build_summaries

    return build_summaries(trade_raw)


# --- Robber moments, for the robber deal tests (Phase 4 part 2) ------------------------

def moment(seed: int, ok=lambda game: True) -> Game:
    """Four F bots on the example board, stopped at the first robber move where ok(game) holds.
    Tests that use one must leave it as they found it (restore its random state if they play on it)."""
    game = Game([ValueFunctionPlayer(c) for c in COLORS], seed=seed, catan_map=to_catanatron_map(EXAMPLE_BOARD))
    while game.winning_color() is None:
        if game.state.current_prompt == ActionPrompt.MOVE_ROBBER and ok(game):
            return game
        game.play_tick()
    raise AssertionError("no such robber move in this game")


def _opponent_has_city(game) -> bool:
    return any(game.state.buildings_by_color[c][CITY] for c in game.state.colors if c != game.state.current_color())


@pytest.fixture(scope="session")
def robber_moment():
    return moment(1)


@pytest.fixture(scope="session")
def city_moment():
    return moment(1, _opponent_has_city)


def _shared_hex(game) -> bool:
    victims = {}
    for a in game.playable_actions:
        if a.value[1] is not None:
            victims.setdefault(a.value[0], set()).add(a.value[1])
    return any(len(v) >= 2 for v in victims.values())


@pytest.fixture(scope="session")
def shared_hex_moment():
    """A robber move where some hex has two opponents with cards (so "no steal" deals are possible)."""
    for seed in range(1, 30):
        try:
            return moment(seed, _shared_hex)
        except AssertionError:
            continue
    raise AssertionError("no robber move with a shared hex in seeds 1 to 29")
