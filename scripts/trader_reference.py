"""Four Traders vs four F bots on the same games: seats, game length, trades (Run C, 2026-12-12).

Backs the "Reference batch of 4 Traders" entry in docs/FINDINGS.md. Run from
the project folder:

    .venv\\Scripts\\python scripts/trader_reference.py F_0_4000 T_0_4000

Arguments: two batches built by scripts/sim_batch.py on the same game numbers
(same boards, seating and dice), the one without player trading first.
Option --root PATH (another data folder, for tests).

Rules fixed before running: docs/superpowers/plans/2026-12-12-lab-runs.md, C1 and C2.
Caveat, always: bots, not people.
"""

import argparse
import math
from pathlib import Path

from catan.data import load
from catan.stats import chi2_sf, two_sided_p, wilson


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def winners(batch: str, root):
    players = load(batch, "players", root=root)
    return players, players[players["won"]].set_index("game_seed")["seat"]


def seats(batch: str, seat) -> None:
    n = len(seat)
    wins = seat.value_counts().reindex([1, 2, 3, 4], fill_value=0)
    line = ", ".join(f"{pct(wins[s] / n)} ({pct(wilson(int(wins[s]), n)[0])} to {pct(wilson(int(wins[s]), n)[1])})"
                     for s in range(1, 5))
    print(f"   seats 1 to 4 won: {line}")
    expected = n / 4
    chi2 = sum((wins[s] - expected) ** 2 / expected for s in range(1, 5))
    print(f"   chi-square {chi2:.2f}: equal seats would spread this much {pct(chi2_sf(chi2, 3))} of the time")
    mean_seat = seat.mean()
    z = (mean_seat - 2.5) / math.sqrt(1.25 / n)
    print(f"   the winner's seat averages {mean_seat:.3f} (equal seats: 2.500); "
          f"a tilt this big happens {pct(two_sided_p(z))} of the time with equal seats")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("without")
    parser.add_argument("with_trading")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()

    winner_seat = {}
    for batch in (args.without, args.with_trading):
        players, seat = winners(batch, args.root)
        moves = load(batch, "moves", root=args.root)
        n = players["game_seed"].nunique()
        winner_seat[batch] = seat
        print(f"\n{batch}: {n} games, bots {sorted(players['bot'].unique())}, {len(seat)} with a winner")
        seats(batch, seat)
        rolls = players.groupby("game_seed")["rolls"].first().mean()
        print(f"   rolls per game {rolls:.1f} (real games: 64.3)")
        kinds = moves["type"].value_counts()
        for kind, label in (("maritime_trade", "bank and harbor trades"), ("confirm_trade", "player trades")):
            print(f"   {label} per game {kinds.get(kind, 0) / n:.1f}")

    a, b = winner_seat[args.without], winner_seat[args.with_trading]
    both = a.index.intersection(b.index)
    d = b.loc[both] - a.loc[both]
    m = d.mean()
    half = 1.96 * d.std(ddof=1) / math.sqrt(len(d)) if len(d) > 1 else float("nan")
    print(f"\nwinner's seat, with trading minus without, paired by game: {m:+.3f} "
          f"(95% range {m - half:+.3f} to {m + half:+.3f}), {len(d)} games; "
          f"the same seat won both versions in {pct((d == 0).mean())} of them")


if __name__ == "__main__":
    main()
