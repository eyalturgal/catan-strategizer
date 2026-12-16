"""Build the Strategizer's reference table and run its trust checks (Strategizer v1).

Design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md. Uses saved
batches only (no new games). On Eyal's PC, from the project folder:

    .venv\\Scripts\\python scripts/build_reference.py T_0_4000 T_4000_8000

Arguments: one or more batch names (default T_0_4000 T_4000_8000). Options:
--root DIR (the data folder), --gate1 FILE (a Gate 1 results file, for the
Gate 1 agreement check).

Writes data/processed/reference/players.parquet and reference.json. The checks,
with pass rules fixed before running:
- held-out: look-alikes from the first batch only, scoring the players of the
  second (or, with one batch, even game numbers scoring odd ones). Passes if the
  top fifth of scores wins more than the bottom fifth, ranges not overlapping.
- within-game: in each held-out game, the player whose opening scores highest.
  Passes if their win rate's range lies entirely above 25%.
- Gate 1 (with --gate1): passes if the forced strong opening scores above the
  forced weak one on at least 80% of boards.
The page shows win rates and rankings only if every check run passed.
"""

import argparse
import datetime
import math

import pandas as pd

from catan.stats import wilson
from catan.strategizer.lookalike import K, harbor_kind, nearest, win_stats
from catan.strategizer.reference import GROUPS, build_reference, save_reference, thin_cutoff

GATE1_SHARE = 0.8


def pct(x: float) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f}%"


def rate_line(won: pd.Series) -> tuple[str, float, float]:
    k, n = int(won.sum()), len(won)
    lo, hi = wilson(k, n)
    return f"{pct(k / n if n else float('nan'))} ({pct(lo)} to {pct(hi)}), {n} players", lo, hi


def scores(train: pd.DataFrame, test: pd.DataFrame) -> pd.Series:
    """Each test player's look-alike win rate, from the train players only."""
    idx, dist = nearest(train, test, K)
    return pd.Series(win_stats(train["won"].to_numpy(), idx, dist)["rate"].to_numpy(), index=test.index)


def held_out_checks(ref: pd.DataFrame, batches: list[str]) -> dict:
    if len(batches) >= 2:
        train, test, how = ref[ref["batch"] == batches[0]], ref[ref["batch"] == batches[1]], \
            f"{batches[0]} scoring {batches[1]}"
    else:
        odd = ref["game_seed"] % 2 == 1
        train, test, how = ref[~odd], ref[odd], "even game numbers scoring odd ones"
    test = test.assign(score=scores(train, test))
    print(f"\nheld-out check ({how}): win rate by fifths of the look-alike score")
    fifth = pd.qcut(test["score"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    ranges = {}
    for f in [1, 2, 3, 4, 5]:
        line, lo, hi = rate_line(test.loc[fifth == f, "won"])
        ranges[f] = (lo, hi)
        print(f"   fifth {f} (score {pct(test.loc[fifth == f, 'score'].min())} to "
              f"{pct(test.loc[fifth == f, 'score'].max())}): {line}")
    held = ranges[5][0] > ranges[1][1]
    print(f"   held-out check: {'PASS' if held else 'FAIL'} (top fifth's range above the bottom fifth's)")

    top = test.sort_values(["score", "seat"], ascending=[False, True]).groupby(["batch", "game_seed"]).head(1)
    line, lo, _ = rate_line(top["won"])
    within = lo > 0.25
    print(f"within-game check: the top-scored player of each held-out game won {line} (games); "
          f"{'PASS' if within else 'FAIL'} (range above 25%)")
    return {"held_out": bool(held), "within_game": bool(within)}


def gate1_check(train: pd.DataFrame, path: str) -> bool:
    g = pd.read_parquet(path)
    g = g[g["forced"].astype(bool)].copy()
    g["harbor"] = g["start_harbors"].fillna("").str.split(",").map(harbor_kind)
    g = g.assign(score=scores(train, g))
    wide = g.pivot_table(index="board_id", columns="version", values="score", aggfunc="first").dropna()
    share = float((wide["strong"] > wide["weak"]).mean()) if len(wide) else float("nan")
    ok = len(wide) > 0 and share >= GATE1_SHARE
    print(f"\nGate 1 check ({path}): the strong opening scored above the weak one on {pct(share)} of "
          f"{len(wide)} boards; {'PASS' if ok else 'FAIL'} (at least {pct(GATE1_SHARE)})")
    return bool(ok)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batches", nargs="*", default=["T_0_4000", "T_4000_8000"])
    ap.add_argument("--root", default=None)
    ap.add_argument("--gate1", default=None)
    args = ap.parse_args()

    ref = build_reference(args.batches, root=args.root)
    print(f"reference players: {len(ref)} from {', '.join(args.batches)} (bot games)")
    grouped = ref[ref["group"].notna()]
    print(f"   never reached 4 visible points (no group): {len(ref) - len(grouped)}")
    for g in GROUPS:
        part = grouped[grouped["group"] == g]
        line, _, _ = rate_line(part["won"])
        print(f"   {g}: {pct(len(part) / len(grouped) if len(grouped) else float('nan'))} of grouped players; "
              f"win rate {line}")
    cutoff = thin_cutoff(ref)
    print(f"thin-evidence cutoff: mean look-alike distance above {cutoff:.1f} "
          f"(95th percentile of the reference's own openings, {K} look-alikes)")

    checks = held_out_checks(ref, args.batches)
    if args.gate1:
        checks["gate1"] = gate1_check(ref, args.gate1)
    meta = {"cutoff": cutoff, "k": K, "batches": args.batches, "built": datetime.date.today().isoformat(),
            "checks": checks}
    save_reference(ref, meta, root=args.root)
    print(f"\nsaved; checks: {checks}. These are bot games (our Traders), not people.")


if __name__ == "__main__":
    main()
