"""Openings with trading on: does trading change how much the opening matters? (Run A, 2026-12-12)

Backs the "Openings with trading on" entry in docs/FINDINGS.md. Run from the
project folder:

    .venv\\Scripts\\python scripts/trading_openings.py data/sim/gate1_F_0_3000.parquet data/sim/gate1_T_0_3000.parquet

The first file is the baseline without player trading (4 F bots); each later
file is a set with trading on the same boards. All files come from
scripts/gate1.py: every board played twice, red forced into the strong
opening (most pips) and the weak one, same seat and dice.

Rules fixed before running: docs/superpowers/plans/2026-12-12-lab-runs.md.
- A1 Gate 1 at this table: gap of at least 5 points, 95% range above zero
- A2 does trading shrink the gap: per board (strong - weak with trading)
  minus (strong - weak without), mean with a 95% range
- A3 does "most pips" still fall short of 25%: the strong opening's win rate
- A4 (exploratory) does trading help narrow openings more: the strong
  opening's change in wins (trading minus not), for openings touching 3 or
  fewer resource types vs 4 or 5
Caveat, always: bots, not people.
"""

import math
import sys

import pandas as pd

from catan.board.board import RESOURCES
from catan.stats import wilson


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def pts(x: float) -> str:
    return f"{100 * x:+.1f}"


def mean_range(x: pd.Series) -> tuple[float, float, float] | None:
    """Mean with a 95% range (normal approximation); None if fewer than 2 values."""
    n = len(x)
    if n < 2:
        return None
    m = x.mean()
    half = 1.96 * x.std(ddof=1) / math.sqrt(n)
    return m, m - half, m + half


def show(label: str, x: pd.Series) -> None:
    r = mean_range(x)
    if r is None:
        print(f"   {label}: too few boards ({len(x)})")
    else:
        print(f"   {label}: {pts(r[0])} points (95% range {pts(r[1])} to {pts(r[2])}), {len(x)} boards")


def red(path: str) -> pd.DataFrame:
    """Red (the forced player) on each board: one row per board, columns (field, version)."""
    df = pd.read_parquet(path)
    r = df[df["forced"]].copy()
    r["won"] = r["won"].astype(int)
    r["types"] = sum((r[f"pips_{x}"] > 0).astype(int) for x in RESOURCES)
    r["corners"] = r["start_corner_1"].astype(str) + "-" + r["start_corner_2"].astype(str)
    out = r.pivot(index="board_id", columns="version", values=["won", "types", "corners", "seat", "bot"])
    out.attrs["bots"] = sorted(df.loc[~df["forced"], "bot"].unique())
    return out


def gate(name: str, r: pd.DataFrame) -> None:
    n = len(r)
    s, w = r["won"]["strong"], r["won"]["weak"]
    print(f"\n{name}: {n} boards, bots {r.attrs['bots']}")
    for label, wins in (("strong", s), ("weak", w)):
        lo, hi = wilson(int(wins.sum()), n)
        print(f"   red won with the {label} opening: {pct(wins.mean())} ({pct(lo)} to {pct(hi)})")
    d = s - w
    res = mean_range(d)
    print(f"   only strong won {int((d == 1).sum())}, only weak {int((d == -1).sum())}, same {int((d == 0).sum())}")
    if res:
        gap, lo, hi = res
        print(f"   gap {pts(gap)} points (95% range {pts(lo)} to {pts(hi)}): "
              f"Gate 1 {'PASSED' if gap >= 0.05 and lo > 0 else 'NOT PASSED'}")
    lo, hi = wilson(int(s.sum()), n)
    print(f"   A3: strong opening {pct(s.mean())} ({pct(lo)} to {pct(hi)}): "
          f"{'below 25%' if hi < 0.25 else 'not clearly below 25%'}")


def main(paths: list[str]) -> None:
    base = red(paths[0])
    gate(paths[0], base)
    first = base[base.index.isin([f"gen:{n}" for n in range(1000)])]
    if len(first) == 1000:
        d = first["won"]["strong"] - first["won"]["weak"]
        print(f"   replay check, boards 0 to 999: strong {pct(first['won']['strong'].mean())}, "
              f"weak {pct(first['won']['weak'].mean())}, only strong {int((d == 1).sum())}, "
              f"only weak {int((d == -1).sum())}, same {int((d == 0).sum())} "
              f"(2026-12-08: 20.3%, 4.7%, 189, 33, 778)")

    for path in paths[1:]:
        t = red(path)
        gate(path, t)
        b = base.loc[base.index.intersection(t.index)]
        t = t.loc[b.index]
        same = (b["corners"] == t["corners"]).all(axis=1).mean()
        print(f"   red's openings identical to the baseline's on {pct(same)} of {len(b)} boards")
        gap_t = t["won"]["strong"] - t["won"]["weak"]
        gap_b = b["won"]["strong"] - b["won"]["weak"]
        print(" A2, change in the gap (with trading minus without), per board:")
        show("gap change", gap_t - gap_b)
        show("strong opening change", t["won"]["strong"] - b["won"]["strong"])
        show("weak opening change", t["won"]["weak"] - b["won"]["weak"])
        print(" A4 (exploratory), strong opening's change by how many resource types it touches:")
        change = t["won"]["strong"] - b["won"]["strong"]
        narrow = b["types"]["strong"] <= 3
        show("3 or fewer types", change[narrow])
        show("4 or 5 types", change[~narrow])
        a, c = mean_range(change[narrow]), mean_range(change[~narrow])
        if a and c:
            se = math.sqrt(change[narrow].var(ddof=1) / narrow.sum() + change[~narrow].var(ddof=1) / (~narrow).sum())
            diff = a[0] - c[0]
            print(f"   narrow minus wide: {pts(diff)} points (95% range {pts(diff - 1.96 * se)} to {pts(diff + 1.96 * se)})")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
