"""Catan Trainer's opening measures, rebuilt from our games (scripts/trainer_compare.py).

Catan Trainer (catantrainer.com, stats under CC BY 4.0, credit "Catan Trainer")
publishes summary numbers on how its users draft and which opening mistakes
cost them games. Only the measures they define clearly are rebuilt here:

- a pick's pips, the best pips still open at that moment (the distance rule
  is the only limit during the draft), the gap between the two, and how many
  open spots had 10+ and 11+ pips
- low production: a first settlement under 10 pips
- no wheat: neither settlement touches wheat
- missed scarcity: none of the board's scarcest resource (fewest pips on the
  board). Their tie rule isn't published; ours: on a tied board, having any one
  of the tied resources counts as covered
"""

import pandas as pd

from catan.board.board import RESOURCES, Board
from catan.board.placement import ALL_CORNERS, open_spots
from catan.board.production import spot

KEYS = ["batch", "game_seed"]
LOW_PRODUCTION = 10


def draft_picks(setup: pd.DataFrame, boards: dict[str, Board]) -> pd.DataFrame:
    """One row per setup settlement, in the order placed.

    setup: one row per setup settlement (batch, game_seed, board_id, move, seat, corner).
    Returns those keys with seat, pick (the seat's 1st or 2nd settlement), order (1 to 8),
    corner, pips, best_open (the best pips any legal spot had just before), gap
    (best_open - pips), open_10plus and open_11plus (legal spots with that many pips).
    """
    corner_pips: dict[str, list[int]] = {}
    rows = []
    for (batch, seed), game in setup.sort_values(KEYS + ["move"]).groupby(KEYS, sort=False):
        board_id = game["board_id"].iloc[0]
        if board_id not in corner_pips:
            corner_pips[board_id] = [spot(boards[board_id], c).pips for c in ALL_CORNERS]
        pips = corner_pips[board_id]
        taken: list[int] = []
        picks: dict[int, int] = {}
        for order, (seat, corner) in enumerate(zip(game["seat"], game["corner"]), start=1):
            seat, corner = int(seat), int(corner)
            legal = open_spots(taken)
            if corner not in legal:
                raise ValueError(f"game {seed}: seat {seat} settles corner {corner}, which the distance rule forbids")
            open_pips = [pips[c] for c in legal]
            best = max(open_pips)
            picks[seat] = picks.get(seat, 0) + 1
            rows.append({"batch": batch, "game_seed": seed, "board_id": board_id, "seat": seat, "pick": picks[seat],
                         "order": order, "corner": corner, "pips": pips[corner], "best_open": best,
                         "gap": best - pips[corner], "open_10plus": sum(p >= 10 for p in open_pips),
                         "open_11plus": sum(p >= 11 for p in open_pips)})
            taken.append(corner)
    return pd.DataFrame(rows)


def opening_flags(players: pd.DataFrame, picks: pd.DataFrame, boards: pd.DataFrame,
                  ties: str = "any") -> pd.DataFrame:
    """Per player: first_pips and the three flags (low_production, no_wheat, missed_scarcity), with won.

    players: the players table (keys, seat, board_id, won, pips_<resource> of both settlements).
    picks: draft_picks rows (only pick 1 is used). boards: the boards table (board_id, scarcest).
    ties: on a board where resources tie for scarcest, "any" counts having any one of them as
    covered; "first" counts only the first of them in the usual order (wood, brick, sheep, wheat, ore).
    """
    first = picks.loc[picks["pick"] == 1, KEYS + ["seat", "pips"]].rename(columns={"pips": "first_pips"})
    cols = KEYS + ["seat", "board_id", "won"] + [f"pips_{r}" for r in RESOURCES]
    out = players[cols].merge(first, on=KEYS + ["seat"], how="left")
    scarcest = out["board_id"].map(boards.set_index("board_id")["scarcest"]).str.split(",")
    if ties == "first":
        scarcest = scarcest.map(lambda tied: [min(tied, key=RESOURCES.index)])
    elif ties != "any":
        raise ValueError(f"ties must be 'any' or 'first', not {ties!r}")
    out["low_production"] = out["first_pips"] < LOW_PRODUCTION
    out["no_wheat"] = out["pips_wheat"] == 0
    out["missed_scarcity"] = [all(row[f"pips_{r}"] == 0 for r in scarce)
                              for (_, row), scarce in zip(out.iterrows(), scarcest)]
    return out[KEYS + ["seat", "board_id", "won", "first_pips", "low_production", "no_wheat", "missed_scarcity"]]
