"""S9: what is a harbor worth, and when? A controlled test.

Design: docs/superpowers/specs/2026-12-15-s9-harbors-design.md (approved by Eyal,
2026-12-15). Run from the project folder, for example (Eyal's PC, about 6.5 hours):

    .venv\\Scripts\\python scripts/s9_harbors.py data/sim/s9 9000 6000
    .venv\\Scripts\\python scripts/s9_harbors.py data/sim/s9 --summary

Arguments: output folder, first board number, number of boards. Options:
--chunk N (boards per saved file, default 500), --workers N (default: all CPU
cores), --summary (only report on the saved files). If the run stops, start the
same command again: finished chunks are skipped.

Each board is played 8 ways with the same seed (seat, dice, steals, deck). Red's
first settlement is the bot's own choice. Its second is:
- "own":   the bot's own choice, on the board as dealt
- "match": the best open harbor corner, its spot holding the 2:1 for red's main resource
- "3:1":   the same corner, holding a 3:1
- "off":   the same corner, holding the 2:1 for red's weakest resource (close to no harbor)
Each version without trading (4 F bots) and with it (4 Traders at the human-like
table). Board n: generate_board(n). Game seed: 2,000,000 + n. Red's corners are
found by playing the setup alone first (src/catan/sim/harbor_versions.py).

Rules fixed before running (per board: D_match = win(match) - win(off),
D_3 = win(3:1) - win(off), D_own_3 = win(own) - win(3:1), D_own_match =
win(own) - win(match); main condition: with trading):
- H1: D_match where red has 8+ pips of the matched resource (10+ for sheep):
  supported if the whole 95% range is above 0. Below that: "only from 8+" holds
  if the whole range is below +2 points, fails if the whole range is above 0.
- H2: S9's "a 3:1 isn't worth 2 pips": D_own_3 when red gave up 2 or 3 pips:
  holds if the whole range is above 0, fails if it is below 0.
- H3: D_3 in the top third of red's starting pips minus the bottom third:
  supported if the whole range is above 0.
- H4: I = D(with trading) - D(without), for D_match and D_3: supported if the
  whole range is below 0.
Exploratory: D_match and D_3 by whether red has wheat; red's discards and bank
trades per version.
"""

import argparse
import math
import os
import time
from multiprocessing import Pool
from pathlib import Path

import pandas as pd
from catanatron import Color

from catan.board.generate import generate_board
from catan.board.harbors import CORNER_HARBOR_SPOT, GENERIC
from catan.board.production import spot
from catan.sim.forced import harbor_bot
from catan.sim.harbor_versions import KINDS, harbor_use, harbor_versions
from catan.sim.runner import COLORS, ensure_hash_seed, player_rows, run_game, save_rows, start_corners
from catan.sim.trader import parse_bot
from catan.stats import wilson

GAME_SEED_OFFSET = 2_000_000
CONDITIONS = (("none", "F"), ("trading", "T(table=human)"))
VERSIONS = ("own",) + KINDS
MAIN = "trading"


def one_board(n: int) -> list[dict]:
    board = generate_board(n)
    seed, board_id = GAME_SEED_OFFSET + n, f"gen:{n}"
    rows = []
    for condition, spec in CONDITIONS:
        rest = parse_bot(spec)
        base = {"board_n": n, "board_id": board_id, "game_seed": seed, "condition": condition}
        setup = run_game(board, [harbor_bot(spec, board), rest, rest, rest], seed, setup_only=True)
        first, second = start_corners(setup)[Color.RED]
        v = harbor_versions(board, first, second)
        if isinstance(v, str):
            rows.append({**base, "version": "", "status": v, "seat": 0})
            continue
        games = [("own", board, [rest] * 4)] + [(k, v.boards[k], [harbor_bot(spec, v.boards[k]), rest, rest, rest])
                                                 for k in KINDS]
        board_rows = []
        for version, b, bots in games:
            game = run_game(b, bots, seed)
            for color, row in zip(COLORS, player_rows(game, b, bots, seed, board_id)):
                board_rows.append({**base, **row, **harbor_use(game, color), "version": version, "status": "played",
                                   "forced": color == Color.RED, "actions": len(game.state.action_records),
                                   "ports_end": ports_end(game, color),
                                   "already": None if version == "own" else v.already[version]})
        own_second = next(r["start_corner_2"] for r in board_rows if r["forced"] and r["version"] == "own")
        info = {"red_spot": v.spot, "match": v.match, "off": v.off, "pips_match": v.pips_match,
                "harbor_second": second, "own_second": own_second, "own_on_harbor": own_second in CORNER_HARBOR_SPOT,
                "pips_given_up": spot(board, own_second).pips - spot(board, second).pips}
        rows += [{**r, **info} for r in board_rows]
    return rows


def ports_end(game, color) -> str:
    """The harbors this player could use when the game ended ("3:1" and resource names, comma-separated)."""
    return ",".join(sorted("3:1" if r is None else r.lower()
                           for r in game.state.board.get_player_port_resources(color)))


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


MIN_BOARDS = 30  # fewer boards than this is too thin to judge (CLAUDE.md: say when evidence is thin)
EXPECTED = {"match": "match", GENERIC: None, "off": "off"}  # the column holding each version's 2:1 resource


def corner_mismatches(red: pd.DataFrame) -> int:
    """Board-and-condition groups where red's corners differ among the harbor versions,
    or red's first corner differs from the "own" version."""
    bad = 0
    for _, g in red.groupby(["board_n", "condition"]):
        harbor = g[g["version"] != "own"]
        own = g[g["version"] == "own"]
        moved = harbor["start_corner_1"].nunique() > 1 or harbor["start_corner_2"].nunique() > 1
        first_moved = not own.empty and not harbor.empty and (
            set(own["start_corner_1"]) != set(harbor["start_corner_1"]))
        bad += bool(moved or first_moved)
    return bad


def wrong_harbor(red: pd.DataFrame) -> int:
    """Red's harbor-version rows not on the corner the swap was made for, or not holding the intended type.
    (Red's first settlement is never on a harbor, so start_harbors is the second corner's harbor.)"""
    h = red[red["version"] != "own"]
    want = [GENERIC if EXPECTED[v] is None else row[EXPECTED[v]] for v, (_, row) in zip(h["version"], h.iterrows())]
    return int(((h["start_corner_2"] != h["harbor_second"]) | (h["start_harbors"] != pd.Series(want, index=h.index)))
               .sum())


def identical_share(played: pd.DataFrame) -> dict[str, float]:
    """Per condition: the share of boards whose three harbor games came out the same for every player
    (won, points, number of moves). The rest are the boards where the harbor type changed the game."""
    h = played[played["version"] != "own"].sort_values(["board_n", "condition", "version", "seat"])
    out = {}
    for c, part in h.groupby("condition"):
        same = [len({tuple(map(tuple, vg[["won", "points", "actions"]].astype(int).to_numpy()))
                     for _, vg in g.groupby("version")}) == 1
                for _, g in part.groupby("board_n")]
        out[c] = sum(same) / len(same)
    return out


def unfinished(played: pd.DataFrame) -> set[tuple[int, str]]:
    """(board_n, condition) with a game that didn't end with exactly one winner (the 1,000-turn limit)."""
    wins = played.groupby(["board_n", "condition", "version"])["won"].sum()
    return {(int(b), c) for (b, c, _), k in wins.items() if k != 1}


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def pts(x: float) -> str:
    return f"{100 * x:+.1f}"


def mean_range(x: pd.Series):
    """Mean with a 95% range (normal approximation), or None when under MIN_BOARDS boards."""
    n = len(x)
    if n < MIN_BOARDS:
        return None
    m = x.mean()
    half = 1.96 * x.std(ddof=1) / math.sqrt(n)
    return m, m - half, m + half


def diff_range(a: pd.Series, b: pd.Series):
    """mean(a) - mean(b) for two separate groups of boards, with a 95% range."""
    ra, rb = mean_range(a), mean_range(b)
    if ra is None or rb is None:
        return None
    m = ra[0] - rb[0]
    half = math.hypot(ra[2] - ra[0], rb[2] - rb[0])
    return m, m - half, m + half


def h3_diff(d3: pd.Series, start_pips: pd.Series):
    """D_3 in the top third of starting pips minus the bottom third: (range or None, boards used)."""
    third = pd.qcut(start_pips.rank(method="first"), 3, labels=["bottom", "middle", "top"])
    top, bottom = d3[third == "top"], d3[third == "bottom"]
    return diff_range(top, bottom), len(top) + len(bottom)


def text(r, n) -> str:
    if r is None:
        return f"too few boards ({n}; under {MIN_BOARDS} is too thin to judge)"
    return f"{pts(r[0])} points (95% range {pts(r[1])} to {pts(r[2])}), {n} boards"


def show(label: str, x: pd.Series):
    r = mean_range(x)
    print(f"   {label}: {text(r, len(x))}")
    return r


def condition_label(c: str) -> str:
    return f"{c} ({'with' if c == 'trading' else 'without'} trading)"


def report(c: str, dm: pd.DataFrame, im: pd.DataFrame, verdicts: bool) -> None:
    """H1 to H3 and the exploratory splits for one condition; verdict words only for the main one."""
    big = (im["pips_match"] >= 8) & ((im["match"] != "sheep") | (im["pips_match"] >= 10))

    print(f"\nH1 (a matching 2:1 pays, only from 8+ pips of its resource, 10+ for sheep), {condition_label(c)}:")
    h1_big = show("D_match with 8+ pips", dm["match"][big])
    h1_small = show("D_match below that", dm["match"][~big])
    for label, lo, hi in (("4 or less", 0, 4), ("5 to 7", 5, 7), ("8 to 10", 8, 10), ("11 or more", 11, 99)):
        show(f"   pips of the matched resource {label}", dm["match"][(im["pips_match"] >= lo) & (im["pips_match"] <= hi)])
    if verdicts:
        verdict = "too few boards" if h1_big is None else "SUPPORTED" if h1_big[1] > 0 else "NOT SHOWN"
        below = ("too few boards" if h1_small is None else "FAILS (it pays below 8 too)" if h1_small[1] > 0
                 else "HOLDS" if h1_small[2] < 0.02 else "INCONCLUSIVE")
        print(f"   H1 pays from 8+: {verdict}; only from 8+: {below}")

    print(f"\nH2 (S9: a 3:1 isn't worth 2 pips): own pick vs the harbor spot, by pips given up, {condition_label(c)}:")
    h2 = None
    for label, lo, hi in (("1 or less", -99, 1), ("2 to 3", 2, 3), ("4 or more", 4, 99)):
        band = (im["pips_given_up"] >= lo) & (im["pips_given_up"] <= hi)
        r = show(f"D_own_3, {label} pips given up", dm["own_3"][band])
        show(f"D_own_match, {label} pips given up", dm["own_match"][band])
        if label == "2 to 3":
            h2 = r
            show("D_own_3, 2 to 3 pips given up, own pick not on a harbor",
                 dm["own_3"][band & ~im["own_on_harbor"].astype(bool)])
    if verdicts:
        print("   H2: " + ("too few boards" if h2 is None else "HOLDS" if h2[1] > 0 else "FAILS" if h2[2] < 0
                           else "INCONCLUSIVE"))

    print(f"\nH3 (Eyal: a 3:1 is worth more the more you produce), {condition_label(c)}:")
    h3, n3 = (None, 0) if len(im) < 3 else h3_diff(dm["3"], im["start_pips"])
    if len(im) >= 3:
        third = pd.qcut(im["start_pips"].rank(method="first"), 3, labels=["bottom", "middle", "top"])
        for t in ("bottom", "top"):
            p = im["start_pips"][third == t]
            show(f"D_3, {t} third of starting pips ({p.min():.0f} to {p.max():.0f})", dm["3"][third == t])
    print(f"   top minus bottom: {text(h3, n3)}")
    if verdicts:
        print("   H3: " + ("too few boards" if h3 is None else "SUPPORTED" if h3[1] > 0 else "NOT SHOWN"))

    print(f"\nExploratory (leads, not findings), {condition_label(c)}:")
    wheat = im["pips_wheat"] > 0
    for key, label in (("match", "D_match"), ("3", "D_3")):
        show(f"{label}, red has wheat", dm[key][wheat])
        show(f"{label}, red has no wheat", dm[key][~wheat])


def summarize(outdir: Path) -> None:
    files = sorted(outdir.glob("chunk_*.parquet"))
    if not files:
        raise SystemExit(f"no saved chunks in {outdir}")
    df = pd.concat((pd.read_parquet(p) for p in files), ignore_index=True)
    print(f"S9 harbors from {len(files)} saved chunks in {outdir}: {df['board_n'].nunique()} boards")
    played = df[df["status"] == "played"]
    for cond, _ in CONDITIONS:
        skipped = df[(df["status"] != "played") & (df["condition"] == cond)]["status"].value_counts()
        n_played = played[played["condition"] == cond]["board_n"].nunique()
        print(f"   {cond}: {n_played} boards played; skipped: "
              + (", ".join(f"{reason} {k}" for reason, k in skipped.items()) or "none"))

    sizes = played.groupby(["board_n", "condition", "version"]).size()
    if (sizes != 4).any():
        raise SystemExit(f"{int((sizes != 4).sum())} games without exactly 4 players (overlapping chunk files?)")
    late = unfinished(played)
    print(f"CHECK every game has 4 players and one winner: "
          f"{'OK' if not late else f'{len(late)} boards left out (a game with no winner)'} ({len(sizes)} games)")
    keep = ~pd.Series(list(zip(played["board_n"], played["condition"])), index=played.index).isin(late)
    played = played[keep]
    red = played[played["forced"].astype(bool)].copy()
    moved = corner_mismatches(red) if len(red) else 0
    wrong = wrong_harbor(red) if len(red) else 0
    print(f"CHECK red's corners are the same in every version: {'OK' if moved == 0 else f'STOP ({moved} boards)'}")
    print(f"CHECK red's spot holds the intended harbor type in every version: "
          f"{'OK' if wrong == 0 else f'STOP ({wrong} games)'}")
    if moved or wrong:
        raise SystemExit("find out why before reading the results")

    red["won"] = red["won"].astype(int)
    w = red.pivot_table(index=["board_n", "condition"], columns="version", values="won", aggfunc="first")
    w = w.reindex(columns=list(VERSIONS)).dropna().astype(int)
    info = red[red["version"] == "match"].set_index(["board_n", "condition"]).reindex(w.index)
    d = pd.DataFrame({"match": w["match"] - w["off"], "3": w["3:1"] - w["off"],
                      "own_3": w["own"] - w["3:1"], "own_match": w["own"] - w["match"]}, index=w.index)
    conds = [c for c, _ in CONDITIONS if c in w.index.get_level_values("condition")]

    if len(w):
        already = red[red["version"] != "own"].groupby("version")["already"].mean()
        print("checks: spot already held the type: "
              + ", ".join(f"{k} {pct(already.get(k, 0))}" for k in KINDS)
              + f"; red's own second pick was itself a harbor corner: {pct(info['own_on_harbor'].mean())}"
              + f"; pips given up for the harbor spot: {info['pips_given_up'].mean():.2f} on average")
        print("matched resources: " + ", ".join(f"{r} {k}" for r, k in info["match"].value_counts().items()))
        same = identical_share(played)
        print("games identical across the three harbor versions (every player's result, points and moves): "
              + "; ".join(f"{c} {pct(same[c])}" for c in conds if c in same)
              + ". D_match is not 0 on: "
              + "; ".join(f"{c} {pct((d.xs(c, level='condition')['match'] != 0).mean())}" for c in conds))
        print("\nWin rate of red (a fair share is 25%):")
        for c in conds:
            part = w.xs(c, level="condition")
            n = len(part)
            print(f"   {c:8} " + "; ".join(
                f"{v}: {pct(part[v].mean())} ({pct(wilson(int(part[v].sum()), n)[0])} to "
                f"{pct(wilson(int(part[v].sum()), n)[1])})" for v in VERSIONS) + f"; {n} boards")

    for c in [MAIN] + [x for x, _ in CONDITIONS if x != MAIN]:
        if c in conds:
            report(c, d.xs(c, level="condition"), info.xs(c, level="condition"), verdicts=c == MAIN)
        else:
            for h in ("H1", "H2", "H3"):
                print(f"\n{h}, {condition_label(c)}: too few boards (0)")

    print("\nH4 (T4: harbors are worth less with trading), I = D(with trading) - D(without):")
    both = d.unstack("condition").dropna()
    for key, label in (("match", "D_match"), ("3", "D_3")):
        if both.empty or (key, "none") not in both or (key, "trading") not in both:
            print(f"   H4 for {label}: too few boards (0)")
            continue
        show(f"{label} without trading", both[(key, "none")])
        show(f"{label} with trading", both[(key, "trading")])
        r = show(f"I for {label}", both[(key, "trading")] - both[(key, "none")])
        print(f"   H4 for {label}: " + ("too few boards" if r is None else "SUPPORTED" if r[2] < 0 else "NOT SHOWN"))

    print("\nHow red used harbors (exploratory), per game on average: cards discarded on 7s; bank trades at "
          "4:1, 3:1, 2:1; share of games red ended with a harbor besides the one it started on")
    start_type = red.apply(lambda r: r["match"] if r["version"] == "match" else r["off"] if r["version"] == "off"
                           else GENERIC if r["version"] == GENERIC else "", axis=1)
    red["other_harbor"] = [bool(set(filter(None, str(e).split(","))) - {s})
                           for e, s in zip(red["ports_end"].fillna(""), start_type)]
    use = red.groupby(["condition", "version"])[["discarded", "bank_4to1", "bank_3to1", "bank_2to1",
                                                 "other_harbor"]].mean()
    for (c, v), row in use.iterrows():
        print(f"   {c:8} {v:6} discarded {row['discarded']:.2f}; 4:1 {row['bank_4to1']:.2f}, "
              f"3:1 {row['bank_3to1']:.2f}, 2:1 {row['bank_2to1']:.2f}; another harbor {pct(row['other_harbor'])}")

    print("\nThese are bot games (F and our Traders), not people. The bots use a harbor's rate when a trade "
          "helps, but never plan around a harbor: this is a harbor's worth to an opportunistic user.")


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
