"""The Strategizer's reference table (v1, design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md).

One row per recorded bot player: the opening (pips of each resource, harbor
kind), seat, whether they won, their archetype group (fitted like
scripts/archetypes.py, k = 3) and the plan measures from the players summary
(docs/DATA_SCHEMA.md). Built once by scripts/build_reference.py into
data/processed/reference/, then loaded by the page in a moment.
"""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from catan.analysis.archetypes import FEATURES, KEYS, fit_groups, player_features, usable_features
from catan.board.board import RESOURCES
from catan.data import load
from catan.data.store import DATA_ROOT
from catan.stats import wilson
from catan.strategizer.lookalike import K, PIP_COLS, harbor_kind, nearest

GROUPS = ("cities first", "roads and settlements", "development cards")
PLAN_COLS = ["turn_third_settlement", "turn_first_city", "turn_first_dev", "turn_7_points", "turn_10_points",
             "settlements", "cities", "dev_bought", "longest_road", "largest_army", "vp_cards"]
NET_COLS = [f"net_{r}" for r in RESOURCES]
GROUP_K = 3


def name_groups(features: pd.DataFrame, labels: pd.Series) -> pd.Series:
    """Names from each group's profile: most development cards bought, then most cities, then the rest."""
    means = features.groupby(labels.to_numpy())[["dev_bought", "cities"]].mean()
    dev = means["dev_bought"].idxmax()
    rest = means.drop(index=dev)
    cities = rest["cities"].idxmax()
    names = {dev: "development cards", cities: "cities first"}
    names.update({g: "roads and settlements" for g in means.index if g not in names})
    return labels.map(names)


def build_reference(batches: list[str], root: Path | None = None) -> pd.DataFrame:
    """The reference table for these batches (each needs its players, turns, moves and cards tables)."""
    frames, reads = [], []
    for batch in batches:
        players = load(batch, "players", root=root)
        reads.append(player_features(*(load(batch, t, root=root) for t in ("players", "turns", "moves", "cards"))))
        df = players[KEYS + ["won"] + PIP_COLS + PLAN_COLS].copy()
        df["harbor"] = players["start_harbors"].fillna("").str.split(",").map(harbor_kind)
        for r in RESOURCES:
            df[f"net_{r}"] = (players[f"player_got_{r}"].fillna(0) - players[f"player_gave_{r}"].fillna(0)
                              + players[f"bank_got_{r}"].fillna(0) - players[f"bank_gave_{r}"].fillna(0))
        frames.append(df)
    ref = pd.concat(frames, ignore_index=True)
    # Groups come from the early read (4 visible points), like scripts/archetypes.py; the plan uses end-of-game totals
    feats = pd.concat(reads, ignore_index=True)
    reached = feats[feats["reached"].astype(bool)].reset_index(drop=True)
    cols, _ = usable_features(reached, FEATURES)
    labels, _, _ = fit_groups(reached, cols, GROUP_K)
    named = reached[KEYS].assign(group=name_groups(reached, labels).to_numpy())
    ref = ref.merge(named, on=KEYS, how="left")
    ref["group"] = ref["group"].astype(object).where(ref["group"].notna(), None)
    ref["won"] = ref["won"].astype(bool)
    return ref[KEYS + ["won"] + PIP_COLS + ["harbor", "group"] + PLAN_COLS + NET_COLS].reset_index(drop=True)


def thin_cutoff(ref: pd.DataFrame, k: int = K, sample: int = 2000) -> float:
    """The 95th percentile of the mean look-alike distance over up to `sample` of the reference's own openings."""
    rows = ref.sample(min(sample, len(ref)), random_state=0)
    _, dist = nearest(ref, rows, k)
    return float(np.percentile(dist.mean(axis=1), 95))


def reference_dir(root: Path | None = None) -> Path:
    """Where the reference lives: <data>/processed/reference (data: root, else $CATAN_DATA_ROOT, else data/)."""
    base = root or os.environ.get("CATAN_DATA_ROOT") or DATA_ROOT
    return Path(base) / "processed" / "reference"


def save_reference(ref: pd.DataFrame, meta: dict, root: Path | None = None) -> None:
    """data/processed/reference/players.parquet and reference.json (cutoff, batches, built, checks)."""
    d = reference_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    ref.to_parquet(d / "players.parquet", index=False)
    (d / "reference.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_reference(root: Path | None = None) -> tuple[pd.DataFrame, dict]:
    """The saved reference table and its notes. root: data folder; default $CATAN_DATA_ROOT, else data/."""
    d = reference_dir(root)
    return pd.read_parquet(d / "players.parquet"), json.loads((d / "reference.json").read_text(encoding="utf-8"))


def seat_rates(ref: pd.DataFrame) -> dict[int, tuple[float, float, float, int]]:
    """Win rate by seat: (rate, lo, hi, players)."""
    out = {}
    for seat, won in ref.groupby("seat")["won"]:
        k, n = int(won.sum()), len(won)
        lo, hi = wilson(k, n)
        out[int(seat)] = (k / n, lo, hi, n)
    return out
