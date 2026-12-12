"""How often bots make, keep and break robber deals, batch by batch (Phase 4 part 2).

Backs the "How often bots make and keep robber deals" entry in docs/FINDINGS.md.
Run from the project folder, for example:

    .venv\\Scripts\\python scripts/deals_report.py D_0_2000

For each batch: robber moves, posts per robber move, the share of answers that
agreed, how each side of each promise ended (kept, broken, could not pay,
lapsed), grudges, payments per game, rolls per game, and wins by seat with 95%
ranges. Caveat, always: bots at a table where everyone deals, with honesty and
grudges set by us, not measured from people.
"""

import argparse
from pathlib import Path

from catan.data import load
from catan.stats import wilson

SIDES = (("spare", "the robber player sparing the agreer"), ("pay", "the agreer paying the card"),
         ("favor", "the agreer returning the favor"))
RESULTS = ("kept", "broken", "could_not_pay", "lapsed")


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def report(batch: str, root: Path | None) -> None:
    games, moves, deals = load(batch, "games", root), load(batch, "moves", root), load(batch, "deals", root)
    n = len(games)
    robber_moves = int((moves["type"] == "move_robber").sum())
    posts, answers = deals[deals["event"] == "post"], deals[deals["event"] == "answer"]
    bots = sorted(set(games[[f"bot_{s}" for s in range(1, 5)]].stack()))
    print(f"\n{batch}: {n} games, bots {bots}")
    print(f"   robber moves: {robber_moves} ({robber_moves / n:.1f} per game)")
    print(f"   posts per robber move: {len(posts) / max(robber_moves, 1):.2f} ({len(posts)} posts)")
    for deal, count in posts["deal"].value_counts().items():
        print(f"      {deal}: {count}")
    agreed = int((answers["result"] == "agreed").sum())
    print(f"   answers agreed: {pct(agreed / max(len(answers), 1))} of {len(answers)}")
    for side, meaning in SIDES:
        rows = deals[deals["event"] == side]
        counts = ", ".join(f"{r.replace('_', ' ')} {int((rows['result'] == r).sum())}" for r in RESULTS)
        print(f"   {meaning}: {counts}")
    grudges = deals[deals["event"] == "grudge"]
    print(f"   grudges: short {int((grudges['result'] == 'short').sum())}, "
          f"long {int((grudges['result'] == 'long').sum())}")
    paid = int(((deals["event"] == "pay") & (deals["result"] == "kept")).sum())
    print(f"   payments per game: {paid / n:.2f}")
    print(f"   rolls per game: {games['rolls'].mean():.1f} (real games: 64.3)")
    winners = games["winner_seat"].dropna().astype(int)
    shares = []
    for seat in range(1, 5):
        k = int((winners == seat).sum())
        lo, hi = wilson(k, len(winners))
        shares.append(f"{pct(k / len(winners))} ({pct(lo)} to {pct(hi)})")
    print(f"   seats 1 to 4 won: {', '.join(shares)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    for batch in args.batches:
        report(batch, args.root)


if __name__ == "__main__":
    main()
