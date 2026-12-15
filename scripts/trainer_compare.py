"""Compare our boards and bot games with Catan Trainer's published stats.

Backs the "Catan Trainer comparison" entry in docs/FINDINGS.md (2026-12-15).
Reads saved batches (no new games). From the project folder:

    .venv\\Scripts\\python scripts/trainer_compare.py T_0_4000 T_4000_8000

Option: --root DIR (where data/ lives).

Their numbers are typed in below from catantrainer.com/blog/data/placement-stats.json,
generated 2026-12-09: 761 Colonist games imported by the tool's users (691 with a
result; the users win 38.4%), and 3,296 generated practice boards. Stats by Catan
Trainer (catantrainer.com), CC BY 4.0. Only summary numbers are published; their
engine and some definitions are not. What is rebuilt, and how:
src/catan/analysis/trainer.py.

Mistakes are compared as a ratio, win rate with the mistake divided by win rate
without it, because their users win 38.4% and bots 25%.
"""

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

from catan.analysis.trainer import draft_picks, opening_flags
from catan.board.board import RESOURCES, board_from_text
from catan.data import load
from catan.stats import ratio_range, two_sided_p, wilson

TRAINER = {
    "date": "2026-12-09",
    "games": 691, "win_rate": 0.384,  # games with a result; the users' overall win rate
    "scarcest": {"brick": 1301, "ore": 1165, "wood": 394, "sheep": 236, "wheat": 200},  # of 3,296 boards
    "best_open": {"hist": {9: 2, 10: 31, 11: 1142, 12: 1332, 13: 789}, "mean": 11.87, "median": 12,
                  "ten_plus": (7.75, 8), "eleven_plus": (3.64, 3),  # (mean, median) open spots
                  "seats": {1: 1003, 2: 761, 3: 760, 4: 772}},
    "picks": {
        1: {"median": 11, "mean": 11.0, "under_10": 0.076,
            "gap_mean": 0.64, "gap": {0: 429, 1: 219, 2: 75, 3: 30, 4: 6, 5: 1}},
        2: {"median": 9, "mean": 9.14,
            "gap_mean": 0.85, "gap": {0: 411, 1: 180, 2: 94, 3: 40, 4: 21, 5: 10, 6: 3, 7: 1}},
    },
    # flag: (share of openings, win rate when flagged, decided games when flagged)
    "flags": {"low_production": (0.076, 0.216, 51), "no_wheat": (0.055, 0.229, 35),
              "missed_scarcity": (0.271, 0.296, 189)},
}
FLAG_NAMES = {"low_production": "first settlement under 10 pips", "no_wheat": "no wheat",
              "missed_scarcity": "none of the scarcest resource"}


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def share(k: float, n: int) -> str:
    if n == 0:
        return "no players"
    lo, hi = wilson(round(k), n)
    return f"{pct(k / n)} ({pct(lo)} to {pct(hi)}), {n}"


def weighted(per_seat: dict[int, pd.Series], weights: dict[int, int]) -> pd.Series:
    """Share of each value, mixing the seats in the given proportions."""
    total = sum(weights.values())
    parts = [per_seat[s].value_counts(normalize=True) * w / total for s, w in weights.items()]
    return pd.concat(parts).groupby(level=0).sum().sort_index()


def median_of(shares: pd.Series) -> float:
    return float(shares.index[np.searchsorted(shares.cumsum().to_numpy(), 0.5)])


def hist_line(shares: pd.Series, top: int, low: int | None = None) -> str:
    """Shares by value, with everything at or below `low` and at or above `top` lumped."""
    parts = []
    lo = low if low is not None else int(shares.index.min())
    for v in range(lo, top + 1):
        if v == lo and low is not None:
            parts.append(f"{v} or less {pct(shares[shares.index <= v].sum())}")
        elif v == top:
            parts.append(f"{v}+ {pct(shares[shares.index >= v].sum())}")
        else:
            parts.append(f"{v} {pct(shares.get(v, 0.0))}")
    return ", ".join(parts)


def boards_section(boards: pd.DataFrame, picks: pd.DataFrame):
    print("\n1. BOARDS: do our generated boards look like theirs?")
    n = len(boards)
    split = {r: 0.0 for r in RESOURCES}
    for scarce in boards["scarcest"].str.split(","):
        for r in scarce:
            split[r] += 1 / len(scarce)
    ties = (boards["scarcest"].str.contains(",")).sum()
    first = boards["scarcest"].str.split(",").map(lambda tied: min(tied, key=RESOURCES.index)).value_counts()
    anywhere = {r: boards["scarcest"].str.split(",").map(lambda tied: r in tied).sum() for r in RESOURCES}
    theirs_n = sum(TRAINER["scarcest"].values())
    print(f"   scarcest resource (fewest pips on the board); theirs: {theirs_n} practice boards, tie rule unpublished; "
          f"ours: {n} boards, {ties} ({pct(ties / n)}) with a tie, shown two ways: split evenly, "
          "or to the first in the usual order (wood, brick, sheep, wheat, ore). Last: scarcest alone or tied, "
          "the most any tie rule could give")
    for r in sorted(RESOURCES, key=lambda r: -TRAINER["scarcest"][r]):
        print(f"      {r:6s} theirs {share(TRAINER['scarcest'][r], theirs_n)}   ours {share(split[r], n)}; "
              f"first in order {pct(first.get(r, 0) / n)}; alone or tied {pct(anywhere[r] / n)}")

    first = picks[picks["pick"] == 1]
    seats = TRAINER["best_open"]["seats"]
    per_seat = {s: first.loc[first["seat"] == s, "best_open"] for s in seats}
    mixed = weighted(per_seat, seats)
    hist = TRAINER["best_open"]["hist"]
    theirs = pd.Series(hist) / sum(hist.values())
    empty = per_seat[1].value_counts(normalize=True).sort_index()
    print("   best spot still open at a seat's first pick (pips); theirs: practice boards, seats mixed "
          f"{', '.join(f'{s}: {w}' for s, w in seats.items())}, earlier picks made by their tool or users (unpublished)")
    print(f"      theirs:                       mean {TRAINER['best_open']['mean']:.2f}, median "
          f"{TRAINER['best_open']['median']}; {hist_line(theirs, 13, 10)}")
    mixed_mean = sum(per_seat[s].mean() * w for s, w in seats.items()) / sum(seats.values())
    print(f"      ours, seats mixed like theirs: mean {mixed_mean:.2f}, median {median_of(mixed):.0f}; "
          f"{hist_line(mixed, 13, 10)}")
    print(f"      ours, seat 1 (empty board):   mean {per_seat[1].mean():.2f}, median {median_of(empty):.0f}; "
          f"{hist_line(empty, 13, 10)}")
    for col, key, label in (("open_10plus", "ten_plus", "10+"), ("open_11plus", "eleven_plus", "11+")):
        per = {s: first.loc[first["seat"] == s, col] for s in seats}
        m = sum(per[s].mean() * w for s, w in seats.items()) / sum(seats.values())
        tm, tmed = TRAINER["best_open"][key]
        print(f"   open spots with {label} pips at a first pick: theirs mean {tm:.2f}, median {tmed}; "
              f"ours (seats mixed) mean {m:.2f}, median {median_of(weighted(per, seats)):.0f}")
    print(f"   CHECK highest spot on any of our boards: {picks['best_open'].max()} pips "
          "(13 is the most when red numbers never touch)")


def picks_section(picks: pd.DataFrame):
    print("\n2. DRAFTING: do the bots pick like Catan Trainer's users?")
    for pick, label in ((1, "first"), (2, "second")):
        t = TRAINER["picks"][pick]
        ours = picks[picks["pick"] == pick]
        gaps = pd.Series(t["gap"])
        n_t = int(gaps.sum())
        print(f"   {label} settlement; theirs: {n_t} games, ours: {len(ours)} bot players")
        line = f"      pips: theirs median {t['median']}, mean {t['mean']:.2f}"
        if "under_10" in t:
            line += f", under 10: {pct(t['under_10'])}"
        line += f"; ours median {ours['pips'].median():.0f}, mean {ours['pips'].mean():.2f}"
        if "under_10" in t:
            line += f", under 10: {share((ours['pips'] < 10).sum(), len(ours))}"
        print(line)
        two_plus_t = gaps[gaps.index >= 2].sum()
        print(f"      gap to the best spot still open: theirs mean {t['gap_mean']:.2f}, "
              f"2+ pips given up {share(two_plus_t, n_t)}; ours mean {ours['gap'].mean():.2f}, "
              f"2+ {share((ours['gap'] >= 2).sum(), len(ours))}")
        print(f"      gap shares: theirs {hist_line(gaps / n_t, 4)}; ours "
              f"{hist_line(ours['gap'].value_counts(normalize=True).sort_index(), 4)}")


def ratio_text(k1, n1, k2, n2) -> tuple[str, float, float]:
    """'0.54 (0.31 to 0.95)', with the log ratio and its standard error (for comparing two ratios)."""
    if min(k1, k2) == 0 or min(n1, n2) == 0:
        return "no wins on one side", math.nan, math.nan
    r = (k1 / n1) / (k2 / n2)
    lo, hi = ratio_range(k1, n1, k2, n2)
    return f"{r:.2f} ({lo:.2f} to {hi:.2f})", math.log(r), (math.log(hi) - math.log(lo)) / (2 * 1.96)


def flags_section(flags: pd.DataFrame, flags_first: pd.DataFrame):
    print("\n3. OPENING MISTAKES: do they cost bots what they cost Catan Trainer's users?")
    total_wins = round(TRAINER["win_rate"] * TRAINER["games"])
    print(f"   ratio = win rate with the mistake / without it (1 = costs nothing, 0.5 = halves your chances). "
          f"Theirs: {TRAINER['games']} decided games, users win {pct(TRAINER['win_rate'])}; "
          f"ours: {len(flags)} bot players, {pct(flags['won'].mean())}")
    for flag, (t_share, t_rate, t_n) in TRAINER["flags"].items():
        t_k = round(t_rate * t_n)
        t_k0, t_n0 = total_wins - t_k, TRAINER["games"] - t_n
        t_text, t_log, t_se = ratio_text(t_k, t_n, t_k0, t_n0)
        on, off = flags[flags[flag]], flags[~flags[flag]]
        o_text, o_log, o_se = ratio_text(int(on["won"].sum()), len(on), int(off["won"].sum()), len(off))
        print(f"   {FLAG_NAMES[flag]}:")
        print(f"      theirs: {pct(t_share)} of openings; win rate {share(t_k, t_n)} with it, "
              f"{share(t_k0, t_n0)} without; ratio {t_text}")
        print(f"      ours:   {pct(len(on) / len(flags))} of openings; win rate {share(on['won'].sum(), len(on))} "
              f"with it, {share(off['won'].sum(), len(off))} without; ratio {o_text}")
        if not (math.isnan(t_log) or math.isnan(o_log)):
            p = two_sided_p((t_log - o_log) / math.hypot(t_se, o_se))
            print(f"      same cost for both? chance of a gap this big between the two ratios by luck alone: {p:.2f}")
        if flag == "missed_scarcity":
            on, off = flags_first[flags_first[flag]], flags_first[~flags_first[flag]]
            f_text, _, _ = ratio_text(int(on["won"].sum()), len(on), int(off["won"].sum()), len(off))
            print(f"      ours with ties going to the first resource in the usual order: {pct(len(on) / len(flags))} "
                  f"of openings; win rate {share(on['won'].sum(), len(on))} with it; ratio {f_text}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()

    players = load(args.batches, "players", root=args.root)
    boards = load(args.batches, "boards", root=args.root)
    moves = load(args.batches, "moves", root=args.root)
    setup = moves[(moves["type"] == "build_settlement") & (moves["phase"] == "setup")]
    setup = setup.merge(players[["batch", "game_seed", "board_id"]].drop_duplicates(), on=["batch", "game_seed"])
    board_objects = {b.board_id: board_from_text(b.terrains, b.numbers, b.harbors) for b in boards.itertuples()}
    picks = draft_picks(setup, board_objects)
    flags = opening_flags(players, picks, boards)

    games = players.groupby(["batch", "game_seed"]).ngroups
    print(f"Catan Trainer comparison: {', '.join(args.batches)}, {games} games, {len(players)} players, "
          f"{len(boards)} boards. Theirs: placement-stats.json of {TRAINER['date']} (Catan Trainer, CC BY 4.0)")
    first = picks[picks["pick"] == 1].merge(players, on=["batch", "game_seed", "seat"])
    second = picks[picks["pick"] == 2].merge(players, on=["batch", "game_seed", "seat"])
    same = (first["corner"] == first["start_corner_1"]).sum()
    pips_ok = (first["pips"].to_numpy() + second.set_index(["batch", "game_seed", "seat"]).loc[
        list(zip(first["batch"], first["game_seed"], first["seat"])), "pips"].to_numpy()
               == first["start_pips"].to_numpy()).sum()
    print(f"CHECK first picks match the players table's first corner: {same} of {len(first)}; "
          f"both picks' pips add up to its start_pips: {pips_ok} of {len(first)}")

    boards_section(boards, picks)
    picks_section(picks)
    flags_section(flags, opening_flags(players, picks, boards, ties="first"))
    print("\nOurs are bot games (4 Traders unless the batch says otherwise): how these bots draft and win, "
          "not people. Theirs are Catan Trainer's self-selected, stronger-than-average users.")


if __name__ == "__main__":
    main()
