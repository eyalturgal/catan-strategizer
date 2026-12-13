"""Gate 2: does a bot that never trades fall well below 25% among three Traders?

Backs the Gate 2 entries in docs/FINDINGS.md (Phase 4). Run from the project
folder after playing the batches with scripts/sim_batch.py, for example:

    .venv\\Scripts\\python scripts/sim_batch.py G2_F 300000 2000 F T T T
    .venv\\Scripts\\python scripts/sim_batch.py G2_A 300000 2000 "T(max_offers=0)" T T T
    .venv\\Scripts\\python scripts/gate2.py G2_F G2_A

For each batch: the "odd" bot (the one bot that sits in a single seat of
every game) and its win rate with a 95% range; the other three bots' combined
rate; trades per game; how often offers were accepted; dice rolls per game.

Pass rule, fixed in advance (docs/superpowers/specs/2026-12-11-phase4-trading-design.md):
the never-trader's (F's) 95% range lies entirely below 20%, and the
accept-only Trader lands between the never-trader and 25%.
Option --root PATH: another data folder (tests).
"""

import argparse
from pathlib import Path

from catan.data import load
from catan.stats import wilson

PASS_BELOW = 0.20


def pct(x):
    return f"{100 * x:.1f}%"


def summarize(batch, root):
    players, moves, games = (load(batch, t, root=root) for t in ("players", "moves", "games"))
    n = len(games)
    per_game = players.groupby(["game_seed", "bot"]).size().unstack(fill_value=0)
    odd = [b for b in per_game.columns if (per_game[b] == 1).all()]
    odd = odd[0] if len(odd) == 1 else None

    m = moves.sort_values(["game_seed", "move"]).copy()
    m["offerer"] = m["seat"].where(m["type"] == "offer_trade").groupby(m["game_seed"]).ffill()
    accepts = (m["type"] == "accept_trade").sum()
    rejects = ((m["type"] == "reject_trade") & (m["seat"] != m["offerer"])).sum()
    trades = (m["type"] == "confirm_trade").sum()

    print(f"\n{batch}: {n} games, bots {sorted(per_game.columns)}")
    print(f"   trades per game {trades / n:.1f}; offers accepted {pct(accepts / max(accepts + rejects, 1))}; "
          f"rolls per game {games['rolls'].mean():.1f}")
    result = {"batch": batch, "odd": odd, "rate": None, "hi": None}
    if odd is None:
        return result
    k = int(players[(players["bot"] == odd) & players["won"]].shape[0])
    lo, hi = wilson(k, n)
    others = players[players["bot"] != odd]
    print(f"   odd bot {odd}: won {k} of {n} = {pct(k / n)} (range {pct(lo)} to {pct(hi)})")
    print(f"   the other three: {pct(others['won'].mean())} each")
    result.update(rate=k / n, hi=hi)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    results = [summarize(b, args.root) for b in args.batches]

    never = [r for r in results if r["odd"] == "F"]
    accept_only = [r for r in results if r["odd"] and "max_offers=0" in r["odd"]]
    for r in never:
        verdict = "PASS" if r["hi"] < PASS_BELOW else "FAIL"
        print(f"\nGate 2, {r['batch']}: the never-trader's range ends at {pct(r['hi'])} "
              f"(must be below {pct(PASS_BELOW)}): {verdict}")
        for a in accept_only:
            between = r["rate"] < a["rate"] < 0.25
            print(f"   accept-only ({a['batch']}) at {pct(a['rate'])}: "
                  f"{'between the never-trader and 25%' if between else 'NOT between the never-trader and 25%'}")


if __name__ == "__main__":
    main()
