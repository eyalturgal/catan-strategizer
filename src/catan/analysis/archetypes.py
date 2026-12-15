"""Archetypes: group players by what they did early, then measure who wins.

Design: docs/superpowers/specs/2026-12-15-archetypes-design.md (Eyal, 2026-12-15).

The early read is Eyal's "until people are on 3 to 4 points": for each player,
the end of the first turn on which their visible points reach 4. Only what the
player did up to then describes them, so "winners won" can't leak in. Players
who never get there are counted, not grouped.

A player is described by:
- the opening: pips of each resource from the two setup settlements, the
  harbor they touch (3:1, 2:1), how many resource types
- the early game: settlements and roads built after setup, cities, development
  cards bought, knights played, Longest Road or Largest Army held
- early trading: cards got minus given, per resource, with players and with
  the bank and harbors
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler

from catan.board.board import RESOURCES

READ_POINTS = 4
KEYS = ["batch", "game_seed", "seat"]
OPENING = [f"pips_{r}" for r in RESOURCES] + ["harbor_3to1", "harbor_2to1", "start_resources"]
EARLY = ["settlements_built", "cities", "roads_built", "dev_bought", "knights_played", "longest_road",
         "largest_army"]
TRADING = [f"player_net_{r}" for r in RESOURCES] + [f"bank_net_{r}" for r in RESOURCES]
FEATURES = OPENING + EARLY + TRADING
STABLE_ARI = 0.8
K_RANGE = range(3, 9)


def early_read(turns: pd.DataFrame, points: int = READ_POINTS) -> pd.DataFrame:
    """The turn each player first ended with at least `points` visible points (NaN if never)."""
    t = turns[~turns["final"].astype(bool)]
    hit = t[t["visible_points"] >= points].groupby(KEYS)["turn"].min().rename("read_turn")
    everyone = turns[KEYS].drop_duplicates().set_index(KEYS)
    return everyone.join(hit).reset_index()


def _net_by_resource(moves, cards, reads, move_type: str, prefix: str) -> pd.DataFrame:
    """Cards got minus given per resource on one kind of move, up to each player's read."""
    m = moves.loc[moves["type"] == move_type, ["batch", "game_seed", "move", "turn"]]
    c = cards.merge(m, on=["batch", "game_seed", "move"])
    c = c[c["card"].isin(RESOURCES)].merge(reads, on=KEYS)
    c = c[c["turn"] <= c["read_turn"]]
    net = c.pivot_table(index=KEYS, columns="card", values="change", aggfunc="sum", fill_value=0)
    net = net.reindex(columns=list(RESOURCES), fill_value=0)
    net.columns = [f"{prefix}{r}" for r in net.columns]
    return net


def player_features(players: pd.DataFrame, turns: pd.DataFrame, moves: pd.DataFrame,
                    cards: pd.DataFrame) -> pd.DataFrame:
    """One row per player: keys, FEATURES (0 if the read was never reached), won, start_pips, read_turn, reached."""
    out = players[KEYS + ["won", "start_pips"] + [f"pips_{r}" for r in RESOURCES] + ["start_resources"]].copy()
    harbors = players["start_harbors"].fillna("").str.split(",")
    out["harbor_3to1"] = harbors.apply(lambda hs: int("3:1" in hs))
    out["harbor_2to1"] = harbors.apply(lambda hs: int(any(h in RESOURCES for h in hs)))

    reads = early_read(turns)
    out = out.merge(reads, on=KEYS, how="left")
    out["reached"] = out["read_turn"].notna()
    got = reads.dropna(subset=["read_turn"])

    t = turns[~turns["final"].astype(bool)].merge(got, on=KEYS)
    at = t[t["turn"] == t["read_turn"]].set_index(KEYS)
    early = pd.DataFrame(index=at.index)
    early["settlements_built"] = at["settlements"] + at["cities"] - 2
    early["cities"] = at["cities"]
    early["roads_built"] = at["roads"] - 2
    early["knights_played"] = at["knights_played"]
    early["longest_road"] = at["longest_road"].astype(int)
    early["largest_army"] = at["largest_army"].astype(int)
    dev = moves[moves["type"] == "buy_development_card"].merge(got, on=KEYS)
    early["dev_bought"] = dev[dev["turn"] <= dev["read_turn"]].groupby(KEYS).size()

    out = out.set_index(KEYS)
    out = out.join(early)
    out = out.join(_net_by_resource(moves, cards, got, "confirm_trade", "player_net_"))
    out = out.join(_net_by_resource(moves, cards, got, "maritime_trade", "bank_net_"))
    for col in EARLY + TRADING:
        if col not in out:
            out[col] = 0
        out[col] = out[col].fillna(0).astype(int)
    out.loc[~out["reached"], EARLY + TRADING] = 0
    return out.reset_index()[KEYS + FEATURES + ["won", "start_pips", "read_turn", "reached"]]


def usable_features(df: pd.DataFrame, cols=FEATURES) -> tuple[list[str], list[str]]:
    """(kept, dropped): measures with no spread can't be scaled, so they're left out and listed."""
    kept = [c for c in cols if df[c].std(ddof=0) > 0]
    return kept, [c for c in cols if c not in kept]


def _kmeans(k: int) -> KMeans:
    return KMeans(n_clusters=k, random_state=0, n_init=10)


def stability(a: pd.DataFrame, b: pd.DataFrame, cols, ks=K_RANGE) -> dict[int, float]:
    """For each k: group b with the groups found on a, and with groups found on b itself; their adjusted Rand index."""
    scaler = StandardScaler().fit(pd.concat([a[cols], b[cols]]).to_numpy(float))
    xa, xb = scaler.transform(a[cols].to_numpy(float)), scaler.transform(b[cols].to_numpy(float))
    return {k: float(adjusted_rand_score(_kmeans(k).fit(xa).predict(xb), _kmeans(k).fit_predict(xb)))
            for k in ks}


def choose_k(scores: dict[int, float]) -> tuple[int, bool]:
    """The k with the highest index (ties: the smaller k), and whether it reaches the fixed 0.8."""
    best = max(sorted(scores), key=lambda k: scores[k])
    return best, scores[best] >= STABLE_ARI


def fit_groups(df: pd.DataFrame, cols, k: int) -> tuple[pd.Series, StandardScaler, KMeans]:
    """Group labels (0 = the largest group), with the scaler and model used."""
    scaler = StandardScaler().fit(df[cols].to_numpy(float))
    model = _kmeans(k).fit(scaler.transform(df[cols].to_numpy(float)))
    raw = pd.Series(model.labels_, index=df.index)
    order = raw.value_counts().sort_values(ascending=False, kind="stable").index
    relabel = {old: new for new, old in enumerate(order)}
    model.cluster_centers_ = model.cluster_centers_[list(order)]
    return raw.map(relabel), scaler, model


# --- The real-game check (opening only) -----------------------------------------------

KAGGLE_RESOURCES = {"L": "wood", "C": "brick", "S": "sheep", "W": "wheat", "O": "ore"}


def real_openings(csv_path) -> pd.DataFrame:
    """The 50 Kaggle games (one recorder, CC BY-NC-SA 4.0, credit Lumin): OPENING columns, won,
    and recorder (True on the row of the person who played in every game).

    Format in docs/DATA_SCHEMA.md: each settlement is 3 (number, code) pairs; ports
    are 3G (3:1) or 2X (2:1 for X) with number 0; D desert and B sea produce nothing.
    """
    from catan.board.dice import pips

    raw = pd.read_csv(csv_path, header=None, skiprows=1, dtype=str)
    rows = []
    for _, r in raw.iterrows():
        vals = list(r)
        settle = vals[15:27]
        row = {f"pips_{x}": 0 for x in RESOURCES}
        row["harbor_3to1"] = row["harbor_2to1"] = 0
        for i in range(0, 12, 2):
            number, code = int(settle[i]), str(settle[i + 1]).strip()
            if code == "3G":
                row["harbor_3to1"] = 1
            elif len(code) == 2 and code[0] == "2" and code[1] in KAGGLE_RESOURCES:
                row["harbor_2to1"] = 1
            elif code in KAGGLE_RESOURCES and 2 <= number <= 12 and number != 7:
                row[f"pips_{KAGGLE_RESOURCES[code]}"] += pips(number)
        row["start_resources"] = sum(row[f"pips_{x}"] > 0 for x in RESOURCES)
        row["won"] = int(vals[2]) >= 10
        row["recorder"] = str(vals[3]).strip() == "1"
        rows.append(row)
    return pd.DataFrame(rows)[OPENING + ["won", "recorder"]]


def nearest_group(real: pd.DataFrame, bots: pd.DataFrame, groups: pd.Series, cols) -> pd.Series:
    """Each real player's group: the nearest group center, measured on `cols` only, in the bots' standard scores."""
    scaler = StandardScaler().fit(bots[cols].to_numpy(float))
    xb = pd.DataFrame(scaler.transform(bots[cols].to_numpy(float)), index=bots.index)
    centers = xb.groupby(groups.to_numpy()).mean()
    xr = scaler.transform(real[cols].to_numpy(float))
    dist = ((xr[:, None, :] - centers.to_numpy()[None, :, :]) ** 2).sum(axis=2)
    return pd.Series(centers.index[dist.argmin(axis=1)], index=real.index)


def pip_bands(start_pips: pd.Series) -> pd.Series:
    """Opening pips in three bands of about a third of the players each, with whole-pip edges
    (for example "16 or less", "17 to 19", "20 or more"), so no band overlaps another."""
    low, high = (int(np.floor(start_pips.quantile(q))) for q in (1 / 3, 2 / 3))
    if high <= low:
        high = low + 1

    def band(p):
        if p <= low:
            return f"{low} or less"
        if p <= high:
            return f"{low + 1} to {high}" if high > low + 1 else f"{high}"
        return f"{high + 1} or more"

    return start_pips.map(band)
