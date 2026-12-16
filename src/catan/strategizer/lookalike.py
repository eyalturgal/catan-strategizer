"""Look-alike openings (Strategizer v1, design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md).

An opening is described by the pips of each resource its two settlements touch
and the kind of harbor it starts on. Its look-alikes are the K reference
players (recorded bot games) whose openings are nearest: the distance is the
sum of squared pip differences over the 5 resources, plus TOTAL_WEIGHT times
the squared difference in total pips, plus HARBOR_PENALTY when the harbor kind
differs (9). Their win rate, with a 95% range, is the opening's evidence.

With total pips weighted, 9 is only about one pip of difference, so harbor kind
is matched loosely: about a fifth of a harbor opening's look-alikes share its
harbor kind (19.8% for 3:1, 24.1% for 2:1, measured 2026-12-16). Harbor
openings are scored mostly by their pips.

Why total pips counts extra (ruling of 2026-12-16, after the Gate 1 check):
weak openings are rare in bot games (1% of bot players start under 16 pips),
so by resources alone a 16-pip opening's 1,000 nearest look-alikes were mostly
stronger openings, and Gate 1's strong and weak openings scored alike (52% of
boards). With TOTAL_WEIGHT 5 the strong one scores higher on 92%, and the
held-out checks hold (docs/FINDINGS.md).
"""

from collections.abc import Iterable, Sequence

import numpy as np
import pandas as pd

from catan.board.board import RESOURCES, Board
from catan.board.harbors import GENERIC
from catan.board.production import spot
from catan.stats import wilson

K = 1000
HARBOR_PENALTY = 9
TOTAL_WEIGHT = 5
HARBOR_KINDS = ("none", "3:1", "2:1")
PIP_COLS = [f"pips_{r}" for r in RESOURCES]


def harbor_kind(harbors: Iterable[str | None]) -> str:
    """"2:1" if any harbor is a resource's, else "3:1" if any is generic, else "none"."""
    hs = [h for h in harbors if h]
    if any(h in RESOURCES for h in hs):
        return "2:1"
    return "3:1" if GENERIC in hs else "none"


def opening_features(board: Board, corners: Sequence[int]) -> dict:
    """Pips of each resource over these corners, and the harbor kind they start on."""
    out = {c: 0 for c in PIP_COLS}
    for corner in corners:
        for resource, p in spot(board, corner).pips_by_resource.items():
            out[f"pips_{resource}"] += p
    out["harbor"] = harbor_kind(board.harbor_at(c) for c in corners)
    return out


def nearest(ref: pd.DataFrame, openings: pd.DataFrame, k: int = K) -> tuple[np.ndarray, np.ndarray]:
    """For each opening, the positions in ref of its k nearest rows and their distances (ties: lower position)."""
    k = min(k, len(ref))
    rx = ref[PIP_COLS].to_numpy(np.int64)
    rh = ref["harbor"].to_numpy()
    ox = openings[PIP_COLS].to_numpy(np.int64)
    oh = openings["harbor"].to_numpy()
    n = len(ref)
    pos = np.arange(n, dtype=np.int64)
    idx_all, dist_all = [], []
    for start in range(0, len(openings), 256):  # in blocks, so memory stays small with 32,000 reference rows
        a, ah = ox[start:start + 256], oh[start:start + 256]
        # squared distance = |a|^2 + |r|^2 - 2 a.r, exact in integers
        dist = (a * a).sum(1)[:, None] + (rx * rx).sum(1)[None, :] - 2 * a @ rx.T
        dist = dist + TOTAL_WEIGHT * (a.sum(1)[:, None] - rx.sum(1)[None, :]) ** 2
        dist = dist + HARBOR_PENALTY * (ah[:, None] != rh[None, :])
        key = dist * n + pos[None, :]  # unique keys: ties go to the lower position
        part = np.argpartition(key, k - 1, axis=1)[:, :k] if k < n else np.tile(pos, (len(a), 1))
        order = np.argsort(np.take_along_axis(key, part, axis=1), axis=1)
        idx = np.take_along_axis(part, order, axis=1)
        idx_all.append(idx)
        dist_all.append(np.take_along_axis(dist, idx, axis=1))
    if not idx_all:
        return np.empty((0, k), dtype=np.int64), np.empty((0, k), dtype=np.int64)
    return np.vstack(idx_all), np.vstack(dist_all)


def win_stats(won: np.ndarray, idx: np.ndarray, dist: np.ndarray) -> pd.DataFrame:
    """Per opening: look-alikes (n), how many won, the win rate with its 95% range, and the mean distance."""
    won = np.asarray(won, dtype=int)
    wins = won[idx].sum(axis=1)
    n = idx.shape[1]
    rows = []
    for w, d in zip(wins, dist):
        lo, hi = wilson(int(w), n)
        rows.append({"n": n, "wins": int(w), "rate": w / n if n else float("nan"), "lo": lo, "hi": hi,
                     "mean_dist": float(np.mean(d)) if n else float("nan")})
    return pd.DataFrame(rows)
