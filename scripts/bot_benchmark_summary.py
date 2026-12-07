"""Summarize bot_benchmark.py results.

Backs the 2026-12-07 bot measurements in docs/FINDINGS.md. Run from the
project folder, for example:

    .venv\\Scripts\\python scripts/bot_benchmark_summary.py data/sim/benchmarks/ffff.jsonl

For each file: win rate per bot with 95% ranges (Wilson method), thinking
time, the slowest single decision (AlphaBeta stops searching at 20 seconds,
which would make results depend on the computer's speed), game length, win
rate by seat, and, when all four bots are the same, starting pips vs winning.
"""

import json
import math
import sys
from collections import Counter, defaultdict


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def pct(x):
    return f"{100 * x:.1f}%"


for path in sys.argv[1:]:
    rows = [json.loads(line) for line in open(path)]
    n = len(rows)
    print(f"\n== {path}: {n} games ==")
    no_winner = sum(r["winner"] is None for r in rows)
    print(f"games with no winner (hit turn limit): {no_winner}")

    # win rate per bot spec (a spec can appear several times per game)
    seats_of = Counter()
    wins_of = Counter()
    time_of = defaultdict(float)
    dec_of = Counter()
    for r in rows:
        for color, spec in r["specs"].items():
            seats_of[spec] += 1
            time_of[spec] += r["decide_time"][color]
            dec_of[spec] += r["decisions"][color]
        if r["winner"]:
            wins_of[r["specs"][r["winner"]]] += 1
    slowest = defaultdict(float)
    for r in rows:
        for color, spec in r["specs"].items():
            slowest[spec] = max(slowest[spec], r.get("max_decision", {}).get(color, 0.0))
    for spec in seats_of:
        k, m = wins_of[spec], seats_of[spec]
        lo, hi = wilson(k, m)
        print(
            f"  {spec:6s} won {k:4d} of {m:5d} seats = {pct(k / m):>6s}"
            f"  (95% range {pct(lo)} to {pct(hi)})"
            f"  | {1000 * time_of[spec] / max(1, dec_of[spec]):.1f} ms per decision,"
            f" {time_of[spec] / (m):.2f} s of thinking per game per seat"
            + (f", slowest decision {slowest[spec]:.1f} s" if slowest[spec] else "")
        )

    turns = sorted(r["turns"] for r in rows)
    walls = [r["wall"] for r in rows]
    print(
        f"  turns per game: median {turns[n // 2]}, middle half {turns[n // 4]} to {turns[3 * n // 4]};"
        f" wall time avg {sum(walls) / n:.2f}s, max {max(walls):.1f}s"
    )

    # seat (placement order) win rates
    seat_wins = Counter()
    for r in rows:
        if r["winner"]:
            seat_wins[r["seats"].index(r["winner"]) + 1] += 1
    print("  win rate by seat:", ", ".join(
        f"seat {s}: {pct(seat_wins[s] / n)}" for s in range(1, 5)))
    expected = n / 4
    chi2 = sum((seat_wins[s] - expected) ** 2 / expected for s in range(1, 5))
    print(f"  seat chi-square {chi2:.2f} (3 degrees of freedom; above 7.81 means p < 0.05)")

    # starting pips vs winning (only meaningful when all four bots are the same)
    if "start_pips" in rows[0] and len(set(rows[0]["specs"].values())) == 1:
        bins = {"<=18": (0, 18), "19-21": (19, 21), "22-24": (22, 24), ">=25": (25, 99)}
        k = Counter()
        m = Counter()
        win_pips, other_pips = [], []
        for r in rows:
            for color, p in r["start_pips"].items():
                for name, (lo_, hi_) in bins.items():
                    if lo_ <= p <= hi_:
                        m[name] += 1
                        k[name] += r["winner"] == color
                (win_pips if r["winner"] == color else other_pips).append(p)
        print(
            f"  starting pips: winners {sum(win_pips) / len(win_pips):.2f},"
            f" others {sum(other_pips) / len(other_pips):.2f}"
        )
        for name in bins:
            if m[name]:
                lo, hi = wilson(k[name], m[name])
                print(f"    {name:6s} pips: won {pct(k[name] / m[name]):>6s} of {m[name]} players"
                      f" (95% range {pct(lo)} to {pct(hi)})")
