"""Compare a batch of simulated games with the 50 real games.

Backs the "bots vs real games" and "seat order" entries in docs/FINDINGS.md
(2026-12-08 on). Run from the project folder, for example:

    .venv\\Scripts\\python scripts/sim_vs_real.py F_0_4000

Reads the players table of a batch made by scripts/sim_batch.py (or, for
Phase 2's files, a .parquet file of player rows). The real-game numbers are the
ones already in docs/FINDINGS.md (2026-11-29, from scripts/catanstats50.py;
the 50 games themselves stay on Eyal's computer): 50 games, 200 players,
playcatan.com 2014, all including the same player.
"""

import sys

import pandas as pd

from catan.data import load
from catan.stats import chi2_sf, two_sided_p, wilson

REAL = {
    "rolls_per_game": 3214 / 50,
    "seat_win": [0.16, 0.36, 0.28, 0.20],
    "winner_pips": 20.8,
    "other_pips": 19.8,
    "pip_bins": {"18 or less": "12% (5% to 26%, 40 players)",
                 "19 to 21": "24% (17% to 32%, 110 players)",
                 "22 or more": "38% (26% to 52%, 50 players)"},
}


def pct(x):
    return f"{100 * x:.1f}%"


def share(k, n):
    lo, hi = wilson(k, n)
    return f"{pct(k / n)} ({pct(lo)} to {pct(hi)}, {n} players)"


def main(path):
    df = pd.read_parquet(path) if path.endswith(".parquet") else load(path, "players")
    games = df.drop_duplicates("game_seed")
    n_games = len(games)
    print(f"{path}: {n_games} games, {len(df)} players, bots {sorted(df['bot'].unique())}")
    print(f"games without a winner: {n_games - int(df.groupby('game_seed')['won'].sum().eq(1).sum())}")

    print("\n1. Game length (dice rolls per game)")
    r = games["rolls"]
    print(f"   simulated: mean {r.mean():.1f}, median {r.median():.0f}, middle half {r.quantile(.25):.0f} to {r.quantile(.75):.0f}")
    print(f"   real:      mean {REAL['rolls_per_game']:.1f}")

    print("\n2. Share of 7s")
    sevens, rolls = int(games["sevens"].sum()), int(games["rolls"].sum())
    lo, hi = wilson(sevens, rolls)
    print(f"   simulated: {pct(sevens / rolls)} of {rolls} rolls ({pct(lo)} to {pct(hi)}); fair dice: 16.7%")

    print("\n3. Win rate by seat (placement order)")
    wins = df[df["won"]].groupby("seat").size().reindex([1, 2, 3, 4], fill_value=0)
    for seat in range(1, 5):
        k = int(wins[seat])
        lo, hi = wilson(k, n_games)
        print(f"   seat {seat}: {pct(k / n_games)} ({pct(lo)} to {pct(hi)})   real: {pct(REAL['seat_win'][seat - 1])}")
    expected = n_games / 4
    chi2 = sum((wins[s] - expected) ** 2 / expected for s in range(1, 5))
    print(f"   chi-square {chi2:.2f}: equal seats would spread this much {pct(chi2_sf(chi2, 3))} of the time")
    # Trend: do earlier seats win more? Under equal seats the winner's seat
    # averages 2.5, with a spread (variance) of 1.25 per game.
    mean_seat = sum(s * wins[s] for s in range(1, 5)) / n_games
    z = (mean_seat - 2.5) / (1.25 / n_games) ** 0.5
    print(f"   trend: the winner's seat averages {mean_seat:.3f} (equal seats: 2.500); "
          f"a tilt this big happens {pct(two_sided_p(z))} of the time with equal seats")

    print("\n4. Starting pips: winners vs everyone else")
    print(f"   simulated: winners {df[df['won']]['start_pips'].mean():.2f}, others {df[~df['won']]['start_pips'].mean():.2f}")
    print(f"   real:      winners {REAL['winner_pips']}, others {REAL['other_pips']}")

    print("\n5. Win rate by starting pips")
    bins = [("18 or less", 0, 18), ("19 to 21", 19, 21), ("22 or more", 22, 99), ("  of which 22 to 24", 22, 24), ("  of which 25 or more", 25, 99)]
    for name, lo_, hi_ in bins:
        part = df[(df["start_pips"] >= lo_) & (df["start_pips"] <= hi_)]
        if len(part):
            real = REAL["pip_bins"].get(name, "")
            print(f"   {name:22s} simulated {share(int(part['won'].sum()), len(part))}" + (f"   real {real}" if real else ""))


if __name__ == "__main__":
    main(sys.argv[1])
