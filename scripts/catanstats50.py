"""First Lab questions on a small real dataset: 50 four-player games (docs/FINDINGS.md).

Data: "My Settlers of Catan Games" by Lumin (Kaggle), CC BY-NC-SA 4.0. 50 games
played by one person on playcatan.com in 2014. Kept locally in
data/raw/catanstats50/catanstats.csv (never committed).

    .venv\\Scripts\\python scripts/catanstats50.py

Methods, in plain words:
- 95% ranges for percentages use the Wilson interval (works for small samples).
- "Could this be chance?" uses a shuffle test: within each game, pretend a
  random one of the 4 players was the winner, 20,000 times, and count how often
  the made-up winners look as different from the others as the real ones do.
"""

import math
import random
from pathlib import Path

import pandas as pd

from catan.board.dice import pips

CSV = Path(__file__).resolve().parent.parent / "data" / "raw" / "catanstats50" / "catanstats.csv"
ROLLS = [str(n) for n in range(2, 13)]


def load():
    raw = pd.read_csv(CSV, header=None, skiprows=1, dtype=str)
    names = ["game", "seat", "points", "me"] + ROLLS
    settle = [f"s{s}_{k}{i}" for s in (1, 2) for i in range(3) for k in ("num", "res")]
    names += settle + ["production", "tradeGain", "robberGain", "totalGain",
                       "tradeLoss", "robberLoss", "tribute", "totalLoss", "totalAvailable"]
    raw.columns = names
    df = raw.copy()
    for col in ["game", "seat", "points"] + ROLLS + names[-9:]:
        df[col] = df[col].astype(int)
    df["me"] = df["me"].fillna("0").astype(int)
    for s in (1, 2):
        for i in range(3):
            df[f"s{s}_num{i}"] = df[f"s{s}_num{i}"].astype(int)
    return df


def wilson(k, n, z=1.96):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def chi2_sf(x, df):
    """Chance of a chi-square value at least x if nothing is going on (series formula)."""
    s, z = df / 2, x / 2
    term = total = 1 / s
    for n in range(1, 500):
        term *= z / (s + n)
        total += term
    lower = math.exp(-z + s * math.log(z) - math.lgamma(s)) * total
    return max(0.0, 1 - lower)


def hexes(row):
    """The (number, resource) pairs of a player's two starting settlements, producing ones only."""
    out = []
    for s in (1, 2):
        for i in range(3):
            n = row[f"s{s}_num{i}"]
            if 2 <= n <= 12 and n != 7:
                out.append((n, row[f"s{s}_res{i}"]))
    return out


def shuffle_test(df, column, trials=20_000, seed=7):
    """Average gap (winner minus the other 3) and how often random 'winners' show a gap as big."""
    games = [g[column].to_numpy() for _, g in df.groupby("game")]
    winners = [int(g["is_winner"].to_numpy().argmax()) for _, g in df.groupby("game")]

    def gap(win_idx):
        return sum(v[w] - (v.sum() - v[w]) / 3 for v, w in zip(games, win_idx)) / len(games)

    real = gap(winners)
    rng = random.Random(seed)
    as_big = sum(gap([rng.randrange(4) for _ in games]) >= real for _ in range(trials))
    return real, as_big / trials


def main():
    df = load()
    n_games = df["game"].nunique()
    df["is_winner"] = df.groupby("game")["points"].transform(lambda p: p == p.max())
    assert df.groupby("game")["is_winner"].sum().eq(1).all(), "every game needs exactly one winner"
    print(f"{n_games} games, {len(df)} player rows\n")

    # Q1. Does starting position matter?
    print("Q1. Wins by starting position (1 places first)")
    wins = []
    for seat, g in df.groupby("seat"):
        k = int(g["is_winner"].sum())
        wins.append(k)
        lo, hi = wilson(k, n_games)
        print(f"  seat {seat}: {k:2d} wins of {n_games} = {k / n_games:4.0%}  (95% range {lo:.0%} to {hi:.0%})")
    chi2_seat = sum((k - n_games / 4) ** 2 / (n_games / 4) for k in wins)
    print(f"  all seats equal? chi-square {chi2_seat:.1f} on 3 degrees of freedom, "
          f"chance of this much spread if seats don't matter: {chi2_sf(chi2_seat, 3):.2f}")

    # Q2. Is the person who recorded the games better than average?
    me = df[df["me"] == 1]
    k = int(me["is_winner"].sum())
    lo, hi = wilson(k, n_games)
    print(f"\nQ2. The recorder ('me') won {k} of {n_games} = {k / n_games:.0%}  (95% range {lo:.0%} to {hi:.0%}); "
          f"an average player wins 25%")

    # Q3. Were the dice fair, and how lucky can one game be?
    per_game = df.drop_duplicates("game")[ROLLS]
    totals = per_game.sum()
    total_rolls = int(totals.sum())
    expected = {n: total_rolls * (6 - abs(7 - n)) / 36 for n in range(2, 13)}
    chi2 = sum((totals[str(n)] - e) ** 2 / e for n, e in expected.items())
    p_fair = chi2_sf(chi2, 10)
    print(f"\nQ3. Dice: {total_rolls} rolls over {n_games} games ({total_rolls / n_games:.0f} per game)")
    print("  number:   " + " ".join(f"{n:>5}" for n in range(2, 13)))
    print("  rolled:   " + " ".join(f"{int(totals[str(n)]):>5}" for n in range(2, 13)))
    print("  expected: " + " ".join(f"{expected[n]:>5.0f}" for n in range(2, 13)))
    print(f"  chi-square {chi2:.1f} on 10 degrees of freedom, chance of a gap this big with fair dice: {p_fair:.2f}")
    sevens = per_game["7"] / per_game.sum(axis=1)
    print(f"  share of 7s per game: lowest {sevens.min():.0%}, highest {sevens.max():.0%} (expected 17%)")

    # Q4. Starting production (a decision) vs starting luck (dice) and who wins.
    df["start_pips"] = df.apply(lambda r: sum(pips(n) for n, _ in hexes(r)), axis=1)
    df["game_rolls"] = df[ROLLS].sum(axis=1)

    def luck(row):
        expected_hits = sum(row["game_rolls"] * pips(n) / 36 for n, _ in hexes(row))
        actual_hits = sum(row[str(n)] for n, _ in hexes(row))
        return actual_hits / expected_hits - 1 if expected_hits else 0.0

    df["start_luck"] = df.apply(luck, axis=1)
    w, o = df[df["is_winner"]], df[~df["is_winner"]]
    gap_pips, p_pips = shuffle_test(df, "start_pips")
    gap_luck, p_luck = shuffle_test(df, "start_luck")
    print("\nQ4. Starting spots: production (decision) vs how often those numbers came up (luck)")
    print(f"  starting pips:  winners {w['start_pips'].mean():.1f}, others {o['start_pips'].mean():.1f}; "
          f"gap {gap_pips:+.1f} pips, chance by luck alone {p_pips:.3f}")
    print(f"  starting luck:  winners {w['start_luck'].mean():+.0%}, others {o['start_luck'].mean():+.0%} "
          f"(their numbers rolled vs expected); chance by luck alone {p_luck:.3f}")
    for label, part in [("without the recorder", df[df["me"] == 0])]:
        part = part[part["game"].isin(part[part["is_winner"]]["game"])]
        print(f"  ({label}: winners {part[part['is_winner']]['start_pips'].mean():.1f} pips vs "
              f"{part[~part['is_winner']]['start_pips'].mean():.1f}; luck {part[part['is_winner']]['start_luck'].mean():+.0%} vs "
              f"{part[~part['is_winner']]['start_luck'].mean():+.0%}; {part['game'].nunique()} games)")
    me = df[df["me"] == 1]
    print(f"  recorder's starting pips: {me['start_pips'].mean():.1f} vs opponents {df[df['me'] == 0]['start_pips'].mean():.1f}")
    print("  win rate by starting pips:")
    groups = pd.cut(df["start_pips"], bins=[0, 18, 21, 40], labels=["18 or less", "19 to 21", "22 or more"])
    for label, g in df.groupby(groups, observed=True):
        k, n = int(g["is_winner"].sum()), len(g)
        lo, hi = wilson(k, n)
        print(f"    {label:>10}: {k:2d} wins of {n:3d} players = {k / n:4.0%}  (95% range {lo:.0%} to {hi:.0%})")

    # Q5. A trap: whole-game production vs winning (reverse causation).
    print("\nQ5. Whole-game production: winners "
          f"{w['production'].mean():.0f} cards, others {o['production'].mean():.0f}. "
          "(Partly a result of winning: winners build more, and buildings produce.)")


if __name__ == "__main__":
    main()
