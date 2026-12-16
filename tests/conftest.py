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


# --- A made-up reference table, for the Strategizer tests (v1) ---------------------------

def make_reference(n: int = 4000, seed: int = 0):
    """A reference table with the real columns: random openings, wins likelier with more pips, random groups and plans."""
    import numpy as np
    import pandas as pd

    from catan.strategizer.lookalike import PIP_COLS
    from catan.strategizer.reference import GROUPS, NET_COLS, PLAN_COLS

    rng = np.random.default_rng(seed)
    pips = rng.integers(0, 9, (n, 5))
    ref = pd.DataFrame(pips, columns=PIP_COLS)
    ref.insert(0, "batch", "synthetic")
    ref.insert(1, "game_seed", np.arange(n) // 4)
    ref.insert(2, "seat", np.arange(n) % 4 + 1)
    ref.insert(3, "won", rng.random(n) < pips.sum(1) / 60)
    ref["harbor"] = rng.choice(["none", "none", "none", "3:1", "2:1"], n)
    ref["group"] = rng.choice(list(GROUPS) + [None], n, p=[0.5, 0.3, 0.15, 0.05])
    for col in PLAN_COLS:
        if col.startswith("turn_"):
            ref[col] = np.where(rng.random(n) < 0.9, rng.integers(5, 120, n), np.nan)
        elif col in ("longest_road", "largest_army"):
            ref[col] = rng.random(n) < 0.3
        else:
            ref[col] = rng.integers(0, 5, n)
    for col in NET_COLS:
        ref[col] = rng.integers(-5, 6, n)
    # The real table's types: whole numbers that can be missing ("Int64") and true/false that can be missing
    for col in PLAN_COLS + NET_COLS + PIP_COLS:
        ref[col] = ref[col].astype("boolean") if col in ("longest_road", "largest_army") else \
            pd.array(ref[col].to_numpy(float), dtype="Float64").round().astype("Int64")
    # winners who never built a city, in every group (one exists in the real data)
    for i, g in enumerate(GROUPS):
        ref.loc[i, ["won", "group", "turn_first_city"]] = [True, g, pd.NA]
    return ref


@pytest.fixture(scope="session")
def synthetic_ref():
    return make_reference()
