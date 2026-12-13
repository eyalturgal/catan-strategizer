"""Record a whole game as table rows: every move, every card change, every turn.

Phase 3 (design: docs/superpowers/specs/2026-12-10-phase3-game-tables-design.md).
The recorder only reads the game's state after each move. It never draws a
random number or changes anything, so a recorded game is exactly the game
that would have been played without it.

Four tables, one row per:
- games: game (the board as text, the bots, who won, versions, rules)
- moves: move, in order ("roll", "build_city", "maritime_trade", "confirm_trade" ...)
- cards: change to one player's hand, with the move that caused it
- turns: player at the end of each turn, plus a final row per player
- deals: robber deals (Phase 4 part 2): each post, answer, promise kept or
  broken, and grudge, with the move it happened on

Players are named by seat (1 to 4, the placement order), not by color.
Turn numbers: 0 during setup, 1 for the first turn after it, then one more
after every "end_turn" move.
"""

import functools
import importlib.metadata
import json
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from catanatron import Color, Game

from catan.board.board import RESOURCES, Board, board_to_text
from catan.sim.runner import COLORS, Bot, bot_name, run_game
from catan.sim.translate import EDGE_TO_ROAD, NODE_TO_CORNER, hex_of

DEV_CARDS = ("knight", "victory_point", "monopoly", "year_of_plenty", "road_building")
CARDS = RESOURCES + DEV_CARDS
SOURCE = "sim"

# Pieces each player has (official rules, docs/RULES.md)
SETTLEMENT_PIECES, CITY_PIECES, ROAD_PIECES = 5, 4, 15


@functools.cache
def catanatron_version() -> str:
    """The Catanatron commit these games ran on (its version number if unknown)."""
    dist = importlib.metadata.distribution("catanatron")
    try:
        return json.loads(dist.read_text("direct_url.json") or "{}")["vcs_info"]["commit_id"][:7]
    except (KeyError, TypeError, json.JSONDecodeError):
        return dist.version


@functools.cache
def code_version() -> str:
    """This project's git commit, or "unknown" outside git."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True, cwd=Path(__file__).parent,
        )
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _seat(state, color: Color) -> int:
    return state.color_to_index[color] + 1


def _name(card) -> str | None:
    """Catanatron's "WOOD" or "KNIGHT" as our "wood" or "knight"."""
    return None if card is None else str(card).lower()


TRADE_MOVES = ("offer_trade", "accept_trade", "reject_trade", "confirm_trade")


def _trade_cards(counts) -> str:
    """Catanatron's 5 counts (wood, brick, sheep, wheat, ore) as card names, e.g. "brick,brick"."""
    return ",".join(r for r, n in zip(RESOURCES, counts) for _ in range(n))


def _hand(state, seat: int) -> dict[str, int]:
    return {c: state.player_state[f"P{seat - 1}_{c.upper()}_IN_HAND"] for c in CARDS}


class Recorder:
    """Collects one game's rows. The runner calls after_move after every move."""

    def __init__(self, batch: str, seed: int):
        self.base = {"batch": batch, "game_seed": seed, "source": SOURCE}
        self.moves: list[dict] = []
        self.cards: list[dict] = []
        self.turns: list[dict] = []
        self.deals: list[dict] = []
        self.chat = None  # the game's TableChat; the runner sets it
        self.turn = 0
        self.hands = {seat: dict.fromkeys(CARDS, 0) for seat in range(1, 5)}  # everyone starts empty

    def after_move(self, game: Game, setup: bool) -> None:
        state = game.state
        if not setup and self.turn == 0:
            self.turn = 1  # the first move after setup starts turn 1
        row = self._move_row(state, state.action_records[-1], setup)
        self.moves.append(row)
        self._collect_deals(state)
        for seat in range(1, 5):
            now = _hand(state, seat)
            for card in CARDS:
                change = now[card] - self.hands[seat][card]
                if change:
                    self.cards.append({**self.base, "move": row["move"], "seat": seat, "card": card, "change": change})
            self.hands[seat] = now
        if row["type"] == "end_turn":
            self.turns += self._turn_rows(state, final=False)
            self.turn += 1

    def after_game(self, game: Game) -> None:
        """Deal events from the end of the game (promises that lapsed), on the last move."""
        if self.moves:
            self._collect_deals(game.state)

    def _collect_deals(self, state) -> None:
        """The chat's new events, stamped with the move just made. Seats come from the colors."""
        if self.chat is None:
            return
        seat_of = lambda color: _seat(state, color)  # noqa: E731
        for event in self.chat.drain():
            self.deals.append({
                **self.base, "move": self.moves[-1]["move"], "turn": self.moves[-1]["turn"],
                "event": event["event"], "deal": event["deal"],
                "seat": None if event["color"] is None else seat_of(event["color"]),
                "partner_seat": None if event["partner"] is None else seat_of(event["partner"]),
                "card": _name(event["card"]), "card_given": _name(event["card_given"]),
                "hex": None if event["coordinate"] is None else hex_of(event["coordinate"]),
                "result": event["result"],
            })

    def _move_row(self, state, record, setup: bool) -> dict:
        action, result, value = record.action, record.result, record.action.value
        kind = action.action_type.name.lower()
        row = {
            **self.base, "move": len(self.moves), "turn": self.turn, "phase": "setup" if setup else "play",
            "seat": _seat(state, action.color), "type": kind,
            "corner": None, "road": None, "hex": None, "victim_seat": None, "card": None,
            "die_1": None, "die_2": None, "give": None, "give_count": None, "get": None,
            "trade_give": None, "trade_get": None, "partner_seat": None,
        }
        if kind in ("build_settlement", "build_city"):
            row["corner"] = NODE_TO_CORNER[value]
        elif kind == "build_road":
            row["road"] = EDGE_TO_ROAD[value]
        elif kind == "roll":
            row["die_1"], row["die_2"] = result
        elif kind == "move_robber":
            coordinate, victim = value
            row["hex"] = hex_of(coordinate)
            row["victim_seat"] = None if victim is None else _seat(state, victim)
            row["card"] = _name(result)  # the card stolen, if any
        elif kind in ("discard_resource", "play_monopoly"):
            row["card"] = _name(value)
        elif kind == "buy_development_card":
            row["card"] = _name(result)
        elif kind == "play_year_of_plenty":
            row["card"] = ",".join(_name(r) for r in value)
        elif kind == "maritime_trade":
            # 5 slots: the cards given (unused slots empty: 4:1 fills 4, 3:1 fills 3, 2:1 fills 2), then the card got
            given = [r for r in value[:4] if r is not None]
            row["give"], row["give_count"], row["get"] = _name(given[0]), len(given), _name(value[4])
        elif kind in TRADE_MOVES:
            # Player trades: the first 10 numbers are the offerer's 5 counts given, then 5 asked
            row["trade_give"], row["trade_get"] = _trade_cards(value[:5]), _trade_cards(value[5:10])
            if kind == "confirm_trade":
                row["partner_seat"] = _seat(state, value[10])
        return row

    def _turn_rows(self, state, final: bool) -> list[dict]:
        rows = []
        for seat in range(1, 5):
            def p(key):
                return state.player_state[f"P{seat - 1}_{key}"]

            rows.append({
                **self.base, "turn": self.turn, "final": final, "seat": seat,
                "points": p("ACTUAL_VICTORY_POINTS"),
                "visible_points": p("VICTORY_POINTS"),
                "settlements": SETTLEMENT_PIECES - p("SETTLEMENTS_AVAILABLE"),
                "cities": CITY_PIECES - p("CITIES_AVAILABLE"),
                "roads": ROAD_PIECES - p("ROADS_AVAILABLE"),
                "road_length": p("LONGEST_ROAD_LENGTH"),
                "longest_road": bool(p("HAS_ROAD")),
                "largest_army": bool(p("HAS_ARMY")),
                "knights_played": p("PLAYED_KNIGHT"),
                "cards_in_hand": sum(p(f"{r.upper()}_IN_HAND") for r in RESOURCES),
                "dev_cards_in_hand": sum(p(f"{d.upper()}_IN_HAND") for d in DEV_CARDS),
            })
        return rows

    def finish(self, game: Game, board: Board, bots: Sequence[Bot], board_id: str) -> dict[str, list[dict]]:
        """Add the final turn rows and the game row; return all five tables."""
        state = game.state
        self.turns += self._turn_rows(state, final=True)
        winner = game.winning_color()
        game_row = {
            **self.base,
            "board_id": board_id,
            **board_to_text(board),
            **{f"bot_{seat}": bot_name(bots[COLORS.index(c)]) for seat, c in enumerate(state.colors, 1)},
            **{f"color_{seat}": c.value for seat, c in enumerate(state.colors, 1)},
            "winner_seat": None if winner is None else _seat(state, winner),
            "finished": winner is not None,
            "turns": self.turn,
            "rolls": sum(m["type"] == "roll" for m in self.moves),
            "catanatron_version": catanatron_version(),
            "code_version": code_version(),
            "vps_to_win": game.vps_to_win,
            "discard_limit": state.discard_limit,
            "friendly_robber": state.friendly_robber,
        }
        return {"games": [game_row], "moves": self.moves, "cards": self.cards, "turns": self.turns,
                "deals": self.deals}


@dataclass
class GameRecord:
    """A finished game and its four tables (lists of row dicts)."""

    game: Game
    tables: dict[str, list[dict]]


def record_game(board: Board, bots: Sequence[Bot], seed: int, board_id: str, batch: str) -> GameRecord:
    """Play one game (exactly as run_game would) and record it."""
    recorder = Recorder(batch, seed)
    game = run_game(board, bots, seed, recorder=recorder)
    return GameRecord(game, recorder.finish(game, board, bots, board_id))
