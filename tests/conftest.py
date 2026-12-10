"""Shared fixtures: three recorded games and the tables built from them.

Three boards of three kinds: the hand-checked example board, one of Eyal's
Colonist screenshot boards, and a generated board. 4 F bots, about 1 second
per game. Used by the summary tests and the check tests.
"""

import pytest

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import generate_board
from catan.data.store import to_frames
from catan.sim.recorder import record_game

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
