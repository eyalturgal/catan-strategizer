"""T2: does trading change which opening is best? A controlled test.

Design: docs/superpowers/specs/2026-12-13-t2-narrow-openings-design.md.
Run from the project folder, for example (Eyal's PC, about 3 hours):

    .venv\\Scripts\\python scripts/t2_openings.py data/sim/t2 3000 6000
    .venv\\Scripts\\python scripts/t2_openings.py data/sim/t2 --summary

Arguments: output folder, first board number, number of boards. Options:
--chunk N (boards per saved file, default 500), --workers N (default: all CPU
cores), --summary (only report on the saved files). If the run stops, start the
same command again: finished chunks are skipped.

Each board is played 4 times with the same seed (seat, dice, steals, deck).
Red's first settlement is the bot's own choice; its second follows a plan
(src/catan/sim/forced.py):
- "fill":    add the most resource types the first settlement lacks
- "focused": the most production for a strategy the first settlement fits
             (roads: wood, brick, wheat, sheep; cities: ore, wheat, sheep)
Each plan is played without trading (4 F bots) and with it (4 Traders at the
human-like table). Board n: generate_board(n). Game seed: 2,000,000 + n.

Rules fixed before running (per board, D = win(focused) - win(fill)):
- H1, trading favors the focused plan: I = mean(D with trading - D without).
  Supported if I's whole 95% range is above zero; rejected if its whole range
  is below +2 points; otherwise inconclusive.
- H2, without trading fill in wins more: D without trading, whole range below zero.
- H3 (exploratory): I where the focused plan's skipped resources are common
  on the board (more pips than those resources average across the run's
  boards) vs where they are not.
"""

import argparse
import math
import os
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

from catan.board.board import RESOURCES
from catan.board.generate import generate_board
from catan.board.production import resource_pips
from catan.sim.forced import FOCUS_PLANS, PLANS, focus_plan, plan_bot
from catan.sim.runner import ensure_hash_seed, play_game, save_rows
from catan.sim.trader import parse_bot
from catan.stats import wilson

GAME_SEED_OFFSET = 2_000_000
CONDITIONS = (("none", "F"), ("trading", "T(table=human)"))


def one_board(n: int) -> list[dict]:
    board = generate_board(n)
    rows = []
    for condition, spec in CONDITIONS:
        bot = parse_bot(spec)
        for plan in PLANS:
            for row in play_game(board, [plan_bot(spec, plan, board), bot, bot, bot],
                                 seed=GAME_SEED_OFFSET + n, board_id=f"gen:{n}"):
                rows.append({**row, "condition": condition, "version": plan, "forced": row["color"] == "RED"})
    return rows


def run(outdir: Path, first: int, count: int, chunk: int, workers: int) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    done = 0
    with Pool(workers) as pool:
        for lo in range(first, first + count, chunk):
            hi = min(lo + chunk, first + count) - 1
            path = outdir / f"chunk_{lo}_{hi}.parquet"
            if path.exists():
                print(f"skipping chunk_{lo}_{hi} (already saved)", flush=True)
                continue
            rows = []
            for board_rows in pool.imap_unordered(one_board, range(lo, hi + 1), chunksize=1):
                rows += board_rows
            rows.sort(key=lambda r: (r["game_seed"], r["condition"], r["version"], r["seat"]))
            tmp = path.with_suffix(".tmp")
            save_rows(rows, tmp)
            os.replace(tmp, path)  # a chunk is either complete or absent
            done += hi - lo + 1
            secs = time.perf_counter() - start
            print(f"saved chunk_{lo}_{hi}: {done} boards this run, {secs:.0f} s ({secs / done:.1f} s per board)",
                  flush=True)


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def pts(x: float) -> str:
    return f"{100 * x:+.1f}"


def mean_range(x: pd.Series):
    n = len(x)
    if n < 2:
        return None
    m = x.mean()
    half = 1.96 * x.std(ddof=1) / math.sqrt(n)
    return m, m - half, m + half


def show(label: str, x: pd.Series):
    r = mean_range(x)
    if r is None:
        print(f"   {label}: too few boards ({len(x)})")
    else:
        print(f"   {label}: {pts(r[0])} points (95% range {pts(r[1])} to {pts(r[2])}), {len(x)} boards")
    return r


def summarize(outdir: Path) -> None:
    files = sorted(outdir.glob("chunk_*.parquet"))
    if not files:
        raise SystemExit(f"no saved chunks in {outdir}")
    df = pd.concat((pd.read_parquet(p) for p in files), ignore_index=True)
    games = df.groupby(["board_id", "condition", "version"])
    dup = int((games.size() != 4).sum())
    no_single_winner = int((games["won"].sum() != 1).sum())
    print(f"CHECK every game has 4 players and one winner: "
          f"{'OK' if dup == 0 and no_single_winner == 0 else 'FAILED'} ({games.ngroups} games)")
    if dup or no_single_winner:
        raise SystemExit("games with the wrong number of players or winners (overlapping chunk files?)")
    r = df[df["forced"]].copy()
    r["won"] = r["won"].astype(int)
    r["types"] = sum((r[f"pips_{x}"] > 0).astype(int) for x in RESOURCES)
    r["corners"] = r["start_corner_1"].astype(str) + "-" + r["start_corner_2"].astype(str)
    b = r.pivot(index="board_id", columns=["condition", "version"],
                values=["won", "types", "start_pips", "corners", "seat", "start_corner_1"])
    played = len(b)
    b = b.dropna()  # only boards with all 4 versions
    n = len(b)
    if n < played:
        print(f"note: {played - n} boards lack one of the 4 versions and are left out")
    print(f"T2 from {len(files)} saved chunks in {outdir}")
    print(f"boards: {n} (each played 4 ways); seats: "
          + ", ".join(f"{s}: {int((b['seat']['none']['fill'] == s).sum())}" for s in range(1, 5)))

    same = all((b["corners"]["none"][p] == b["corners"]["trading"][p]).all() for p in PLANS)
    print(f"CHECK same setup corners in both conditions: {'OK' if same else 'FAILED'}")
    if not same:
        raise SystemExit("red's setup differs between the conditions; find out why before reading the results")
    same_pick = b["corners"]["none"]["fill"] == b["corners"]["none"]["focused"]
    wider = (b["types"]["none"]["fill"] >= b["types"]["none"]["focused"]).mean()
    print(f"CHECK fill in covers at least as many resource types as focused: {pct(wider)} of boards")

    boards = {bid: generate_board(int(bid.split(":")[1])) for bid in b.index}
    strategy = pd.Series({bid: focus_plan(boards[bid], int(b["start_corner_1"]["none"]["fill"][bid]))
                          for bid in b.index})
    print(f"focused strategy chosen: roads {int((strategy == 'roads').sum())}, "
          f"cities {int((strategy == 'cities').sum())}")
    print("red's start (average): " + "; ".join(
        f"{p}: {b['start_pips']['none'][p].mean():.1f} pips, {b['types']['none'][p].mean():.2f} resource types"
        for p in PLANS))

    print("\nWin rate of red (a fair share is 25%):")
    for cond, _ in CONDITIONS:
        for p in PLANS:
            w = b["won"][cond][p].astype(int)
            lo, hi = wilson(int(w.sum()), n)
            print(f"   {cond:8} {p:8}: {pct(w.mean())} ({pct(lo)} to {pct(hi)})")

    d_none = (b["won"]["none"]["focused"] - b["won"]["none"]["fill"]).astype(int)
    d_trade = (b["won"]["trading"]["focused"] - b["won"]["trading"]["fill"]).astype(int)
    inter = d_trade - d_none
    print("\nD = win(focused) - win(fill), per board:")
    h2 = show("without trading", d_none)
    show("with trading", d_trade)
    h1 = show("I = change in D from turning trading on", inter)

    if h1 is None:
        print("H1: too few boards to judge")
    else:
        verdict = "SUPPORTED" if h1[1] > 0 else "REJECTED" if h1[2] < 0.02 else "INCONCLUSIVE"
        if h1[2] < 0:
            verdict += ", and trading favors FILL IN instead (whole range below 0)"
        print(f"H1 (trading favors the focused plan): {verdict} "
              "(supported if the whole range is above 0; rejected if the whole range is below +2 points)")
    if h2 is not None:
        print(f"H2 (without trading, fill in wins more): {'YES' if h2[2] < 0 else 'NOT SHOWN'} "
              "(yes if the whole range of D without trading is below 0)")

    print(f"\nBoards where both plans took the same second corner: {int(same_pick.sum())} (D = 0 there)")
    show("I on the other boards", inter[~same_pick])

    # "Common": the skipped resources have more pips on this board than those resources
    # average across all boards in the run (ore and brick have 3 hexes, so comparing with
    # the other resources would almost always call them scarce).
    pips = pd.DataFrame({bid: resource_pips(boards[bid]) for bid in b.index}).T
    usual = pips.mean()
    common = pd.Series({
        bid: sum(pips.loc[bid, x] - usual[x] for x in RESOURCES if x not in FOCUS_PLANS[strategy[bid]]) > 0
        for bid in b.index})
    print("\nH3 (exploratory, not a pass/fail): I by whether the skipped resources are common on the board")
    show("skipped resources common", inter[common])
    show("skipped resources not common", inter[~common])

    print("\nThese are bot games (F and our Traders), not people: they show what works against these bots.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("first", type=int, nargs="?")
    parser.add_argument("count", type=int, nargs="?")
    parser.add_argument("--chunk", type=int, default=500)
    parser.add_argument("--workers", type=int, default=os.cpu_count())
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if not args.summary:
        if args.first is None or args.count is None:
            parser.error("give the first board number and the number of boards, or --summary")
        run(args.outdir, args.first, args.count, args.chunk, args.workers)
    summarize(args.outdir)


if __name__ == "__main__":
    ensure_hash_seed()  # every game repeats exactly
    main()
