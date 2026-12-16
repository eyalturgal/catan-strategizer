"""Routes and plans for the Strategizer (v1, design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md).

Every opening open to the seat is scored by its look-alikes. There is one route
per archetype group (cities first, roads and settlements, development cards):
its opening is the one whose look-alikes produced the most winners who went
that way (ties: the higher win rate). Its plan summarizes those winners. All
of it is bot games: a pattern among winners, not proof that doing it wins.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from catan.board.board import RESOURCES, TILE_COUNTS, Board
from catan.board.dice import NUMBER_TOKENS, pips
from catan.board.harbors import HARBOR_CORNERS
from catan.board.production import resource_pips
from catan.strategizer.draft import Options, draft_options, pick_numbers, predict_draft, spots_to_head_for
from catan.strategizer.lookalike import K, nearest, opening_features, win_stats
from catan.strategizer.reference import GROUPS

MIN_WINNERS = 50
AVERAGE_TOKEN_PIPS = sum(pips(n) for n in NUMBER_TOKENS) / len(NUMBER_TOKENS)  # 58 / 18


def round_of(turn) -> int | None:
    """The round a turn falls in (turns 1 to 4 are round 1), or None."""
    if turn is None or (isinstance(turn, float) and math.isnan(turn)):
        return None
    return math.ceil(turn / 4)


@dataclass
class Route:
    group: str
    first: int
    second: int
    n: int
    wins: int
    rate: float
    lo: float
    hi: float
    group_wins: int
    group_share: float  # of the look-alikes' winners, the share who went this way
    label: str = ""
    thin: bool = False
    plan: dict = field(default_factory=dict)
    between: tuple[int, ...] = ()


def _median_round(col: pd.Series) -> int | None:
    col = col.dropna()
    return round_of(float(col.median())) if len(col) else None


def plan_for(winners: pd.DataFrame, board: Board) -> dict:
    """What these winners did, as rounds, medians and shares; {"winners": 0} if there are none."""
    if len(winners) == 0:
        return {"winners": 0}
    ts = winners["turn_third_settlement"].fillna(math.inf)
    fc = winners["turn_first_city"].fillna(math.inf)
    board_pips = resource_pips(board)
    nets = {r: float(winners[f"net_{r}"].mean()) for r in RESOURCES}
    trade_for = []
    for r in sorted((r for r in RESOURCES if nets[r] > 0), key=lambda r: -nets[r])[:2]:
        trade_for.append({"resource": r, "net": nets[r], "board_pips": board_pips[r],
                          "typical": TILE_COUNTS[r] * AVERAGE_TOKEN_PIPS,
                          "harbor_corners": HARBOR_CORNERS[board.harbors.index(r)]})
    return {
        "winners": len(winners),
        "third_settlement_round": _median_round(winners["turn_third_settlement"]),
        "first_city_round": _median_round(winners["turn_first_city"]),
        "settlement_first_share": float((ts < fc).mean()),
        "first_dev_round": _median_round(winners["turn_first_dev"]),
        "seven_points_round": _median_round(winners["turn_7_points"]),
        "ten_points_round": _median_round(winners["turn_10_points"]),
        "settlements": float(winners["settlements"].median()),
        "cities": float(winners["cities"].median()),
        "dev_bought": float(winners["dev_bought"].median()),
        "longest_road_share": float(winners["longest_road"].astype(bool).mean()),
        "largest_army_share": float(winners["largest_army"].astype(bool).mean()),
        "vp_card_share": float((winners["vp_cards"] > 0).mean()),
        "trade_for": trade_for,
    }


def pick_routes(pairs: Sequence[tuple[int, int]], stats: pd.DataFrame, idx: np.ndarray, ref: pd.DataFrame,
                cutoff: float) -> list[Route]:
    """One route per group, labeled against the best, ordered by win rate."""
    won = ref["won"].to_numpy(bool)[idx]
    grp = ref["group"].to_numpy(object)[idx]
    rate = stats["rate"].to_numpy(float)
    routes = []
    for g in GROUPS:
        gw = (won & (grp == g)).sum(axis=1)
        i = int(np.lexsort((-np.arange(len(gw)), rate, gw))[-1])  # most group winners, then rate, then first pair
        s = stats.iloc[i]
        wins = int(s["wins"])
        routes.append(Route(group=g, first=int(pairs[i][0]), second=int(pairs[i][1]), n=int(s["n"]), wins=wins,
                            rate=float(s["rate"]), lo=float(s["lo"]), hi=float(s["hi"]), group_wins=int(gw[i]),
                            group_share=gw[i] / wins if wins else 0.0,
                            thin=bool(s["mean_dist"] > cutoff or wins < MIN_WINNERS or gw[i] < MIN_WINNERS)))
    routes.sort(key=lambda r: -r.rate)
    best = routes[0]
    for r in routes:
        r.label = "best" if r is best else "clearly behind" if r.hi < best.lo else "tied with the best"
    return routes


def routes_for(board: Board, seat: int, placed: Sequence[int], ref: pd.DataFrame, cutoff: float,
               k: int = K) -> tuple[Options, list[Route]]:
    """The draft options and the 3 routes for this board, seat and draft so far."""
    opts = draft_options(board, seat, placed)
    feats = pd.DataFrame([opening_features(board, p) for p in opts.pairs])
    idx, dist = nearest(ref, feats, k)
    stats = win_stats(ref["won"].to_numpy(), idx, dist)
    routes = pick_routes(list(opts.pairs), stats, idx, ref, cutoff)
    pair_row = {p: i for i, p in enumerate(opts.pairs)}
    s1, s2 = pick_numbers(seat)
    for r in routes:
        rows = ref.iloc[idx[pair_row[(r.first, r.second)]]]
        r.plan = plan_for(rows[rows["won"].astype(bool) & (rows["group"] == r.group)], board)
        r.between = opts.between.get(r.first, ())
        fixed = {i + 1: c for i, c in enumerate(opts.before)}
        fixed.update({s1: r.first, s2: r.second})
        fixed.update({s1 + 1 + i: c for i, c in enumerate(r.between)})
        fixed.update({i + 1: c for i, c in enumerate(placed)})
        r.plan["head_for"] = spots_to_head_for(board, (r.first, r.second), predict_draft(board, fixed))
    return opts, routes
