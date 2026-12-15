# T2 Narrow Openings Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Play 6,000 boards four ways (fill in vs focused second settlement, with and without trading) and report whether trading favors narrow openings.

**Architecture:** A new forced-player variant in `src/catan/sim/forced.py` leaves the first setup pick to the bot and applies a plan only to the second. A new script `scripts/t2_openings.py` (modeled on `scripts/gate1.py`) plays each board four times with the same seed, saves in resumable chunks, and with `--summary` prints the checks and H1 to H3.

**Tech Stack:** Python 3.12, Catanatron (pinned), pandas, Parquet, pytest, multiprocessing.

**Spec:** `docs/superpowers/specs/2026-12-13-t2-narrow-openings-design.md`

## Global Constraints

- Boards `generate_board(n)`, n = 3,000 to 8,999; game seed 2,000,000 + n; red is the forced player (bots[0]), as in Gate 1.
- No trading = 4 F bots. Trading = 4 Traders at the human-like table: bot spec `T(table=human)`.
- Fill in: most new resource types vs red's first settlement; ties by pips, then lower corner number.
- Focused: plans roads = (wood, brick, wheat, sheep), cities = (ore, wheat, sheep). Plan = the one whose resources the first settlement has more pips of (tie: roads). Second corner = most pips in the plan resources; ties by total pips, then lower corner number. Harbors ignored by both.
- Pass rules (fixed): H1 supported if the interaction I's whole 95% range is above 0; rejected if its whole range is below +2 points; otherwise inconclusive. H2: mean D without trading has its whole range below 0. H3 exploratory.
- Every printed result shows its sample size and says it comes from bot games. No em dashes in printed text.
- Runs replay exactly: call `ensure_hash_seed()` as `gate1.py` does.

## Review Focus

- A resumed run after a crash mid-chunk: half-written chunk files must not be counted; chunks are written atomically (temp file, then rename), and existing complete chunks are skipped.
- Red's first pick is the bot's own; the plan must not also override it (test: red's first corner equals plain F's first corner on the same seed).
- Seat 4 picks twice in a row: the plan must still apply to the second pick, using the first corner it just took.
- `--summary` on a directory with only some chunks: reports on what is there, with the board count, rather than failing.
- Boards where both plans pick the same corner: D = 0 exactly; counted and reported separately.

---

### Task 1: Second-pick plans

**Files:**
- Modify: `src/catan/sim/forced.py`
- Test: `tests/test_forced.py`

**Interfaces:**
- Produces: `PLANS = ("fill", "focused")`; `FOCUS_PLANS = {"roads": ("wood", "brick", "wheat", "sheep"), "cities": ("ore", "wheat", "sheep")}`; `focus_plan(board: Board, first: int) -> str`; `pick_second(board: Board, first: int, open_corners, plan: str) -> int`; `plan_bot(base: str, plan: str, board: Board)` a runner bot factory with `.name = f"{bot_name(bot)} plan {plan}"`.

- [ ] **Step 1: Write the failing tests** in `tests/test_forced.py`:
  - `test_fill_adds_the_most_new_types`: on `EXAMPLE_BOARD`, with first = the corner with most pips among all 54, `pick_second(..., "fill")` returns a corner whose count of resources not in the first's `pips_by_resource` is the maximum over open corners (open = `open_spots([first])`), and among those has the most pips.
  - `test_focused_plan_choice`: `focus_plan(board, first)` returns "roads" or "cities" by the first settlement's pips in each plan's resources, ties to "roads" (check on two hand-picked corners of `EXAMPLE_BOARD`, one each way).
  - `test_focused_takes_most_plan_pips`: the returned corner has the most pips in the plan's resources among open corners; ties broken by total pips.
  - `test_unknown_plan_raises`: `pytest.raises(ValueError)`.
  - `test_plan_bot_keeps_the_bots_first_pick`: for seeds 1 to 5 on `EXAMPLE_BOARD`, red's first setup corner with `plan_bot("F", p, board)` equals red's first corner with plain F; its second equals `pick_second(board, first, open_corners_at_that_moment, p)` (reuse `forced_picks`-style helper with `settlement_order`).
  - `test_plan_bot_works_for_traders`: one game with `plan_bot("T(table=human)", "focused", board)` runs to a winner.

- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/test_forced.py -q`. Expected: the new tests FAIL on import.

- [ ] **Step 3: Implement** `pick_second` and `plan_bot` in `src/catan/sim/forced.py`. In `plan_bot`'s `decide`: during the initial build phase with only settlement actions, if red has no settlement yet, call the bot's own `decide` and remember the corner it chose; otherwise apply `pick_second` to the remembered first corner. Update the module docstring (T2 use).

- [ ] **Step 4: Run** the same command. Expected: all pass, old tests included.

- [ ] **Step 5: Commit** `src/catan/sim/forced.py tests/test_forced.py`: "T2: second-pick plans, fill in and focused".

### Task 2: The run script, resumable

**Files:**
- Create: `scripts/t2_openings.py`
- Test: `tests/test_scripts.py`

**Interfaces:**
- Consumes: `PLANS`, `plan_bot` (Task 1); `generate_board`, `play_game`, `save_rows`, `ensure_hash_seed`, `parse_bot`.
- Produces: CLI `t2_openings.py OUTDIR [FIRST COUNT] [--chunk 500] [--workers N] [--summary]`. Files `OUTDIR/chunk_<first>_<last>.parquet`, one row per player per game, with `version` (plan), `condition` (`"none"` or `"trading"`), `forced` (color is RED), plus all `play_game` columns.

- [ ] **Step 1: Write the failing test** `test_t2_openings_runs_and_resumes(tmp_path)`: run `scripts/t2_openings.py tmp/t2 0 3 --chunk 2 --workers 2`. Assert return code 0; two chunk files (`chunk_0_1`, `chunk_2_2`); 48 rows total (3 boards x 4 versions x 4 players); conditions `{"none", "trading"}` and versions `{"fill", "focused"}`; per board and version, red's `start_corner_1` is the same in both conditions. Then delete `chunk_2_2`, rerun the same command, assert it prints `skipping chunk_0_1` and the file reappears.

- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/test_scripts.py -k t2 -q`. Expected FAIL (script missing).

- [ ] **Step 3: Implement** the script: a docstring like `gate1.py`'s stating the design and the fixed rules; one task per board playing the 4 versions (`[plan_bot(spec, plan, board), bot, bot, bot]`, spec `F` or `T(table=human)`); chunks written to a temp name then `os.replace`d; progress lines with boards done and seconds.

- [ ] **Step 4: Run** the test. Expected PASS.

- [ ] **Step 5: Commit**: "T2: run script, four versions per board, resumable chunks".

### Task 3: The report

**Files:**
- Modify: `scripts/t2_openings.py` (`summarize(outdir)`)
- Test: `tests/test_scripts.py`

**Interfaces:**
- Consumes: chunk files (Task 2); `resource_pips`, `generate_board`; `paired_diff` or the `mean_range` pattern from `trading_openings.py`.

- [ ] **Step 1: Write the failing test** `test_t2_summary(tmp_path)`: after a 4-board run, `--summary` exits 0 and prints the lines `boards:`, `CHECK same setup corners in both conditions: OK`, `H1`, `H2`, `H3`, and `bot games`.

- [ ] **Step 2: Run** it. Expected FAIL.

- [ ] **Step 3: Implement** `summarize`: one row per board with red's result in each of the 4 versions. Print:
  - Boards, by seat. Checks: identical red setup corners across conditions (stop with a clear message if not); share of boards where fill in covers at least as many types as focused; count of roads vs cities plans.
  - Average starting pips and types per plan.
  - Win rate per version with Wilson ranges.
  - D without trading, D with trading (paired means with 95% ranges), and I = mean of per-board (D_trading - D_none) with its range; the H1 verdict by the fixed rule; H2 verdict.
  - Boards where both plans picked the same corner: count; I on the other boards.
  - H3: split boards by whether the focused plan's skipped resources have above-average board pips (`resource_pips(generate_board(n))`, average over the 5 resources); I per group with group sizes; labelled exploratory.
  - A closing line that these are bot games.

- [ ] **Step 4: Run** the test and the full suite: `.venv/bin/python -m pytest -q`. Expected: all pass.

- [ ] **Step 5: Commit**: "T2: report with checks and the fixed pass rules".

### Task 4: Pilot and hand-off

**Files:**
- Modify: `ROADMAP.md`, `docs/LEARNING_LOG.md`

- [ ] **Step 1: Pilot** here: `.venv/bin/python scripts/t2_openings.py data/sim/t2_pilot 3000 40 --chunk 20`, then `--summary`. Expected: checks OK; seconds per board measured, to confirm the time estimate for Eyal's PC.
- [ ] **Step 2: Update** ROADMAP (T2 built, the run command for Eyal's PC: `.venv\Scripts\python scripts/t2_openings.py data/sim/t2 3000 6000`, then `--summary`) and the learning log (paired design, interaction effect).
- [ ] **Step 3: Commit and push** to `main-mqs2s0`.
- [ ] **Step 4: Review**: one fresh reviewer reads the whole branch before the long run.
