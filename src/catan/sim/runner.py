"""Play whole games on our boards with Catanatron's bots, and record them.

One game = one of our boards, 4 bots, one seed. The seed fixes everything
random: Catanatron's choices (seating order, robber steals, the development
card deck) and our own dice.

Our own dice: the runner rolls from its own stream (seeded by the game seed)
instead of letting Catanatron roll. Two versions of an experiment with the
same seed then see exactly the same rolls, even when the players decide
differently, so the comparison isn't muddied by dice luck. Random dice only:
that's how Eyal plays (2026-12-09), so Colonist's balanced dice aren't modeled.

Settings: Colonist's 4-player ranked rules (docs/RULES.md): 10 points,
discard half above 7 cards, no friendly robber. Bank and harbor trades only:
Catanatron's bots never trade with each other (docs/TRADING.md 7a).

Repeating a game exactly also needs PYTHONHASHSEED=0 (see ensure_hash_seed):
the bots break ties by the order of some internal sets, which Python shuffles
between runs otherwise.
"""

import contextlib
import io
import os
import random
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence

import pandas as pd
from catanatron import ActionType, Color, Game
from catanatron.game import TURNS_LIMIT
from catanatron.models.enums import ActionRecord
from catanatron.models.player import Player
from catanatron.observer import GameObserver
from catanatron.players import register_builtins
from catanatron.registry import REGISTRY
from catanatron.state_functions import player_key

from catan.board.board import RESOURCES, Board
from catan.board.production import spot
from catan.sim.deals import TableChat
from catan.sim.translate import NODE_TO_CORNER, to_catanatron_map

register_builtins()
COLORS = (Color.RED, Color.BLUE, Color.ORANGE, Color.WHITE)

# A bot is a Catanatron code ("F", "AB", "AB:1", ...) or a function that makes
# a player for a color (used for special bots, like forced openings).
Bot = str | Callable[[Color], Player]


def ensure_hash_seed() -> None:
    """Restart this script once with PYTHONHASHSEED=0, so games repeat exactly.

    Call it at the top of every simulation script, before anything else runs.
    """
    if os.environ.get("PYTHONHASHSEED") != "0":
        env = {**os.environ, "PYTHONHASHSEED": "0"}
        sys.exit(subprocess.call([sys.executable, *sys.argv], env=env))


def dice_stream(seed: int) -> Iterator[tuple[int, int]]:
    """Fair dice for one game: an endless series of (die 1, die 2)."""
    rng = random.Random(f"dice:{seed}")  # separate from Catanatron's own random stream
    while True:
        yield rng.randint(1, 6), rng.randint(1, 6)


def bot_name(bot: Bot) -> str:
    return bot if isinstance(bot, str) else getattr(bot, "name", bot.__name__)


def _make(bot: Bot, color: Color) -> Player:
    return REGISTRY.build(bot, color) if isinstance(bot, str) else bot(color)


def run_game(board: Board, bots: Sequence[Bot], seed: int, recorder=None, setup_only: bool = False) -> Game:
    """Play one game to the end and return Catanatron's finished game.

    bots[i] plays color COLORS[i]; Catanatron decides the seating order (from
    the seed), and the rows record it.

    recorder (optional, see recorder.py): told about every move right after
    it happens. It only reads the game, so the game is the same with or
    without it. Players that have an after_move(game, setup) method (the
    Trader's card tracker, Phase 4) are told the same way, first.

    setup_only: stop as soon as the 8 setup placements are done (S9 uses it to
    see where a forced player settles before choosing the board's harbors).
    """
    if len(bots) != 4:
        raise ValueError("a game needs exactly 4 bots")
    players = [_make(bot, color) for bot, color in zip(bots, COLORS)]
    chat = TableChat()  # robber deals (Phase 4 part 2); empty unless a player deals
    for player in players:
        if hasattr(player, "join_chat"):
            player.join_chat(chat)
    if recorder is not None:
        recorder.chat = chat
    game = Game(
        players,
        seed=seed,
        catan_map=to_catanatron_map(board),
        vps_to_win=10,
        discard_limit=7,
        friendly_robber=False,
    )
    dice = dice_stream(seed)
    # Players that watch every move (none of Catanatron's own bots do)
    watchers = [p for p in game.state.players if type(p).step is not GameObserver.step]
    listeners = [p for p in game.state.players if hasattr(p, "after_move")]

    # Catanatron's own game loop (Game.play), except that we roll the dice
    with contextlib.redirect_stdout(io.StringIO()):  # some bots print every move
        while game.winning_color() is None and game.state.num_turns < TURNS_LIMIT:
            if setup_only and not game.state.is_initial_build_phase:
                break
            player = game.state.current_player()
            action = player.decide(game, game.playable_actions)
            for watcher in watchers:
                watcher.step(game, action)
            setup = game.state.is_initial_build_phase
            if action.action_type == ActionType.ROLL:
                game.execute(action, action_record=ActionRecord(action=action, result=next(dice)))
            else:
                game.execute(action)
            for listener in listeners:
                listener.after_move(game, setup)
            if recorder is not None:
                recorder.after_move(game, setup)
        for observer in game.observers:
            observer.after(game)
    chat.end_game(game)
    if recorder is not None:
        recorder.after_game(game)
    return game


def start_corners(game: Game) -> dict[Color, list[int]]:
    """Each color's setup settlements (our corner numbers), in the order placed."""
    starts: dict[Color, list[int]] = {c: [] for c in COLORS}
    for record in game.state.action_records:
        a = record.action
        if a.action_type == ActionType.BUILD_SETTLEMENT and len(starts[a.color]) < 2:
            starts[a.color].append(NODE_TO_CORNER[a.value])
    return starts


def player_rows(game: Game, board: Board, bots: Sequence[Bot], seed: int, board_id: str) -> list[dict]:
    """One row per player: who they were, where they started, how it ended."""
    state = game.state
    winner = game.winning_color()
    rolls = [r.result for r in state.action_records if r.action.action_type == ActionType.ROLL]
    sevens = sum(a + b == 7 for a, b in rolls)

    starts = start_corners(game)

    rows = []
    for bot, color in zip(bots, COLORS):
        first, second = (spot(board, c) for c in starts[color])
        row = {
            "game_seed": seed,
            "board_id": board_id,
            "seat": state.colors.index(color) + 1,
            "color": color.value,
            "bot": bot_name(bot),
            "won": color == winner,
            "points": state.player_state[player_key(state, color) + "_ACTUAL_VICTORY_POINTS"],
            "rolls": len(rolls),
            "sevens": sevens,
            "start_corner_1": first.corner,
            "start_corner_2": second.corner,
            "start_pips": first.pips + second.pips,
        }
        for resource in RESOURCES:
            row[f"pips_{resource}"] = first.pips_by_resource.get(resource, 0) + second.pips_by_resource.get(
                resource, 0
            )
        row["start_harbors"] = ",".join(h for h in (first.harbor, second.harbor) if h)
        rows.append(row)
    return rows


def play_game(board: Board, bots: Sequence[Bot], seed: int, board_id: str) -> list[dict]:
    """Play one game and return its 4 player rows."""
    return player_rows(run_game(board, bots, seed), board, bots, seed, board_id)


def save_rows(rows: list[dict], path) -> None:
    """Save player rows as a Parquet table (under data/, never committed)."""
    pd.DataFrame(rows).to_parquet(path, index=False)
