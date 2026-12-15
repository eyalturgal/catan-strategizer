"""Archetypes: group players by what they did early, then measure who wins.

Design: docs/superpowers/specs/2026-12-15-archetypes-design.md. Reads saved
batches (no new games). On Eyal's PC, from the project folder:

    .venv\\Scripts\\python scripts/archetypes.py T_0_4000 T_4000_8000

Arguments: one or two batch names. Options: --root DIR (where data/ lives),
--real CSV (the 50 Kaggle games; default data/raw/catanstats50/catanstats.csv).

Rules fixed before running:
- Each player is described at the end of the first turn on which their visible
  points reach 4 (src/catan/analysis/archetypes.py). Players who never get
  there are counted, not grouped.
- The number of groups k (3 to 8) is the one whose groups come out the same in
  both halves (two batches, or even and odd game numbers): the highest adjusted
  Rand index. Stable if it is at least 0.8, otherwise the groups are tentative.
"""

import argparse
import math
from pathlib import Path

import pandas as pd

from catan.analysis.archetypes import (FEATURES, K_RANGE, OPENING, STABLE_ARI, choose_k, fit_groups,
                                       nearest_group, pip_bands, player_features, real_openings, stability,
                                       usable_features)
from catan.data import load
from catan.stats import chi2_sf, wilson

DEFAULT_REAL = Path(__file__).resolve().parent.parent / "data" / "raw" / "catanstats50" / "catanstats.csv"
TOP = 6


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def rate(won: pd.Series) -> str:
    n, k = len(won), int(won.sum())
    if n == 0:
        return "no players"
    lo, hi = wilson(k, n)
    return f"{pct(k / n)} ({pct(lo)} to {pct(hi)}), {n} players"


def chi2_p(wins: pd.Series, players: pd.Series, expected, df: int) -> float:
    """Chance that win counts this far from the expected rates (chi-square) come from luck alone.
    nan when it can't be measured (one group only, or an expected rate of 0% or 100%)."""
    x2 = float(((wins - players * expected) ** 2 / (players * expected * (1 - expected))).sum(min_count=1))
    if df < 1 or math.isnan(x2) or math.isinf(x2):
        return float("nan")
    return chi2_sf(x2, df) if x2 > 0 else 1.0


def load_features(batches: list[str], root) -> tuple[pd.DataFrame, list[str]]:
    """Features for each batch that exists; a missing batch is reported and skipped."""
    frames, found = [], []
    for batch in batches:
        try:
            tables = [load(batch, t, root=root) for t in ("players", "turns", "moves", "cards")]
        except FileNotFoundError:
            print(f"batch not found: {batch} (working with the rest)")
            continue
        frames.append(player_features(*tables))
        found.append(batch)
    if not frames:
        raise SystemExit("none of the batches were found")
    return pd.concat(frames, ignore_index=True), found


def halves(df: pd.DataFrame, batches: list[str]):
    if len(batches) == 2:
        return df[df["batch"] == batches[0]], df[df["batch"] == batches[1]], f"{batches[0]} vs {batches[1]}"
    odd = df["game_seed"] % 2 == 1
    return df[~odd], df[odd], "even vs odd game numbers (one batch given)"


def describe(group: pd.DataFrame, everyone: pd.DataFrame, cols) -> str:
    sd = everyone[cols].std(ddof=0)
    z = (group[cols].mean() - everyone[cols].mean()) / sd
    top = z.reindex(z.abs().sort_values(ascending=False).index)[:TOP]
    return ", ".join(f"{c} {v:+.1f}" for c, v in top.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--real", type=Path, default=DEFAULT_REAL)
    args = parser.parse_args()
    if len(args.batches) > 2:
        parser.error("give one or two batches")

    df, batches = load_features(args.batches, args.root)
    games = df.groupby(["batch", "game_seed"]).ngroups
    print(f"Archetypes from {', '.join(batches)}: {games} games, players: {len(df)}")
    never = df[~df["reached"]]
    print(f"never reached 4 visible points: {len(never)} ({pct(len(never) / len(df))}), "
          f"win rate {rate(never['won'])} (left out of the groups)")
    reached = df[df["reached"]].reset_index(drop=True)
    cols, dropped = usable_features(reached, FEATURES)
    print(f"measures used: {len(cols)}; dropped for having no spread: {', '.join(dropped) or 'none'}")

    a, b, how = halves(reached, batches)
    ks = [k for k in K_RANGE if k < min(len(a), len(b))]
    scores = stability(a, b, cols, ks)
    k, stable = choose_k(scores)
    print(f"\nstability (adjusted Rand index between halves, {how}; 1 = identical groups):")
    print("   " + ", ".join(f"k={kk}: {v:.2f}" for kk, v in scores.items()))
    print(f"chosen k = {k}: {'STABLE' if stable else 'TENTATIVE'} "
          f"(stable if the best index is at least {STABLE_ARI})")

    labels, _, _ = fit_groups(reached, cols, k)
    reached["group"] = labels
    bands = pip_bands(reached["start_pips"])
    band_names = list(dict.fromkeys(bands.sort_values(key=lambda s: reached.loc[s.index, "start_pips"])))
    print(f"\nall grouped players: win rate {rate(reached['won'])} (a fair share is 25%)")
    for g in range(k):
        grp = reached[reached["group"] == g]
        print(f"\ngroup {g}: {len(grp)} players ({pct(len(grp) / len(reached))})")
        print(f"   stands out by (standard scores vs everyone): {describe(grp, reached, cols)}")
        means = grp[cols].mean()
        print("   averages: " + ", ".join(f"{c} {means[c]:.2f}" for c in cols))
        print(f"   win rate {rate(grp['won'])}")
        print("   by seat: " + "; ".join(f"seat {s}: {rate(grp.loc[grp['seat'] == s, 'won'])}"
                                       for s in range(1, 5)))
        print("   by opening pips (about a third of all players in each band): " + "; ".join(
            f"{name}: {rate(grp.loc[bands[grp.index] == name, 'won'])}" for name in band_names))
        print(f"   reached 4 visible points on turn {grp['read_turn'].mean():.0f} on average (not used to group)")

    print()
    if not args.real.exists():
        print(f"real games: skipped (file not found: {args.real})")
    else:
        real = real_openings(args.real)
        real["group"] = nearest_group(real, reached, reached["group"], OPENING)
        # Like for like: every bot player (real players had no 4-point filter), placed by opening only too
        bots = df[OPENING + ["won"]].copy()
        bots["group"] = nearest_group(bots, reached, reached["group"], OPENING)
        by_opening = nearest_group(reached, reached, reached["group"], OPENING)
        own = (by_opening == reached["group"]).mean()
        chance = sum(reached["group"].value_counts(normalize=True).get(g, 0)
                     * by_opening.value_counts(normalize=True).get(g, 0) for g in range(k))
        print(f"real games: {len(real)} players from the 50 Kaggle games (one recorder's games, playcatan.com 2014), "
              "placed in the nearest group by opening only.")
        print(f"   the opening alone puts a bot in its own group {pct(own)} of the time ({pct(chance)} by chance), "
              "so this checks the openings, not the whole groups. Compared with every bot player placed the same way:")
        for g in range(k):
            in_g = real["group"] == g
            print(f"   group {g}: real {rate(real.loc[in_g, 'won'])}; bots {rate(bots.loc[bots['group'] == g, 'won'])}")
            print(f"      real without the recorder {rate(real.loc[in_g & ~real['recorder'], 'won'])}; "
                  f"the recorder alone {rate(real.loc[in_g & real['recorder'], 'won'])}")
        wins, players = real.groupby("group")["won"].sum(), real.groupby("group").size()
        p_groups = chi2_p(wins, players, wins.sum() / players.sum(), len(players) - 1)
        p_bots = chi2_p(wins, players, bots.groupby("group")["won"].mean().reindex(players.index), len(players))
        print(f"   do the real groups win at different rates? chance of a spread this big by luck alone: {p_groups:.2f}")
        print(f"   do real players win at the bots' rates? chance of a gap this big by luck alone: {p_bots:.2f} "
              "(below 0.05 would mean clearly different)")
        real_harbor, bot_harbor = ((d["harbor_3to1"] + d["harbor_2to1"]) > 0 for d in (real, bots))
        print(f"   opened on a harbor: real {rate(real_harbor)}; bots {rate(bot_harbor)}")

    print("\nThese are bot games (4 Traders), not people: the groups show how these bots play.")


if __name__ == "__main__":
    main()
