# Archetypes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Group recorded players by their opening and early game (up to 4 visible points), measure each group's win rate with ranges, and check the opening side against the 50 real games.

**Architecture:** A new module `src/catan/analysis/archetypes.py` turns the saved tables (`players`, `turns`, `moves`, `cards`) into one row of features per player, chooses the number of groups by a stability rule, and fits k-means. `scripts/archetypes.py` loads batches with `catan.data.load` and prints the report. No new games.

**Tech Stack:** Python 3.12, pandas, numpy, scikit-learn 1.10.0 (new), pytest.

**Spec:** `docs/superpowers/specs/2026-12-15-archetypes-design.md`

## Global Constraints

- Early read: the end of the first non-final `turns` row where the player's `visible_points >= 4`. Nothing after it is used to group.
- Players who never reach 4 visible points: counted and reported, never grouped.
- Not used to group: read turn (speed), seat, anything after the read.
- k from 3 to 8; pick the k with the highest adjusted Rand index (ARI) between the two halves; stable if that ARI >= 0.8, else "tentative".
- k-means: `random_state=0`, `n_init=10`; features as standard scores (scaler fit on all players).
- Every printed result shows its sample size and says it comes from bot games. No em dashes in printed text.
- Real data file may be missing (cloud): the real check prints a skip line, never fails.

## Review Focus

- A batch saved before Phase 4 (no player trades, no `confirm_trade` rows): trade features are 0, not an error.
- A player whose read turn is the last turn of the game (reached 4 and won quickly): features still come from rows at or before the read turn only.
- A feature with zero spread (for example knights are always 0 at 4 points): scaling must not divide by zero; the column is dropped and the report lists it.
- One batch given instead of two: halves are by game seed parity, and the report says so.
- `--real` file missing: one skip line.

---

### Task 1: Early read and features

**Files:**
- Create: `src/catan/analysis/__init__.py`, `src/catan/analysis/archetypes.py`
- Modify: `requirements.txt` (add `scikit-learn==1.10.0`)
- Test: `tests/test_archetypes.py`

**Interfaces:**
- Produces: `READ_POINTS = 4`; `OPENING = [pips_wood, pips_brick, pips_sheep, pips_wheat, pips_ore, harbor_3to1, harbor_2to1, start_resources]`; `EARLY = [settlements_built, cities, roads_built, dev_bought, knights_played, longest_road, largest_army]`; `TRADING = [player_net_<r>, bank_net_<r> for r in RESOURCES]`; `FEATURES = OPENING + EARLY + TRADING`.
- `early_read(turns: pd.DataFrame, points: int = READ_POINTS) -> pd.DataFrame`: one row per (batch, game_seed, seat) with `read_turn` (NaN if never reached).
- `player_features(players, turns, moves, cards) -> pd.DataFrame`: keys (batch, game_seed, seat), `FEATURES`, plus `won`, `start_pips`, `read_turn`, `reached` (bool). Feature values are 0 for players who never reached the read, and `reached` is False.

- [ ] **Step 1: Write the failing tests** in `tests/test_archetypes.py` using small hand-made DataFrames:
  - `test_early_read_first_turn_at_4_visible_points`: seat 1 visible points 2,3,4,5 on turns 4,8,12,16 gives read_turn 12; seat 2 never above 3 gives NaN; a `final` row with 5 points does not count.
  - `test_early_features_stop_at_the_read`: a `buy_development_card` move by seat 1 on turn 12 counts, one on turn 13 does not; settlements_built = settlements + cities - 2 from the read-turn row; roads_built = roads - 2.
  - `test_trade_features_by_source`: cards rows on a `confirm_trade` move (seat 1 +1 ore, -1 brick) give player_net_ore 1, player_net_brick -1; on a `maritime_trade` move (-4 wood, +1 wheat) give bank_net_wood -4, bank_net_wheat 1; rows after the read are ignored.
  - `test_no_trades_in_old_batches`: moves without any trade types give all trade features 0.
  - `test_harbor_flags`: `start_harbors` "3:1" gives harbor_3to1 1, "ore" gives harbor_2to1 1, "" gives both 0.

- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/test_archetypes.py -q`. Expected: FAIL (module missing).

- [ ] **Step 3: Install** scikit-learn (`.venv/bin/python -m pip install scikit-learn==1.10.0`, added to `requirements.txt` with a one-line comment). **Implement** `early_read` and `player_features`. Moves and cards join on (batch, game_seed, move); turn filter `turn <= read_turn`.

- [ ] **Step 4: Run** the tests. Expected PASS.

- [ ] **Step 5: Commit**: "Archetypes: early read at 4 visible points and per-player features".

### Task 2: Choosing k and grouping

**Files:**
- Modify: `src/catan/analysis/archetypes.py`
- Test: `tests/test_archetypes.py`

**Interfaces:**
- `usable_features(df) -> tuple[list[str], list[str]]`: (kept, dropped for zero spread).
- `stability(a: pd.DataFrame, b: pd.DataFrame, cols, ks=range(3, 9)) -> dict[int, float]`: ARI on b between labels from a model fit on a (predict) and a model fit on b; scaler fit on a and b together.
- `choose_k(scores: dict[int, float]) -> tuple[int, bool]`: (best k, stable = best ARI >= 0.8); ties go to the smaller k.
- `fit_groups(df, cols, k) -> pd.Series`: group label per row, groups renumbered by size (0 = largest).

- [ ] **Step 1: Write the failing tests**:
  - `test_stability_finds_three_clear_blobs`: two halves of 300 points each drawn from 3 well-separated blobs in 4 columns (numpy seed 1): `choose_k(stability(...))` returns (3, True).
  - `test_choose_k_tie_and_unstable`: `choose_k({3: 0.5, 4: 0.5})` is (3, False).
  - `test_zero_spread_column_dropped`: a constant column is in `dropped`, not `kept`.
  - `test_fit_groups_repeats_and_sorts_by_size`: two calls give identical labels; label 0 is the most common.

- [ ] **Step 2: Run** them. Expected FAIL.
- [ ] **Step 3: Implement** with `sklearn.preprocessing.StandardScaler`, `sklearn.cluster.KMeans(random_state=0, n_init=10)`, `sklearn.metrics.adjusted_rand_score`.
- [ ] **Step 4: Run** them. Expected PASS.
- [ ] **Step 5: Commit**: "Archetypes: stability rule for the number of groups, k-means groups".

### Task 3: The report and the real check

**Files:**
- Create: `scripts/archetypes.py`
- Modify: `src/catan/analysis/archetypes.py` (`real_openings(csv_path) -> pd.DataFrame` with the `OPENING` columns and `won`; `nearest_group(real, groups_df, cols) -> pd.Series` on opening columns only)
- Test: `tests/test_archetypes.py`, `tests/test_scripts.py`

**Interfaces:**
- CLI: `scripts/archetypes.py BATCH [BATCH] [--root DIR] [--real CSV]` (default `--real data/raw/catanstats50/catanstats.csv`).

- [ ] **Step 1: Write the failing tests**:
  - `test_real_openings_parse`: a two-row CSV string in the Kaggle format (as `scripts/catanstats50.py` reads it) gives the expected pips per resource and harbor flags (`3G` is harbor_3to1, `2L` is harbor_2to1).
  - `test_archetypes_script(tmp_path)` in `tests/test_scripts.py`: make a 12-game batch with `scripts/sim_batch.py a 0 12 T T T T --workers 2 --root tmp`, run `scripts/archetypes.py a --root tmp --real missing.csv`; exit 0 and stdout contains `players:`, `never reached 4 visible points:`, `stability`, `group 0`, `win rate`, `by seat`, `by opening pips`, `real games: skipped`, `bot games`.
- [ ] **Step 2: Run** them. Expected FAIL.
- [ ] **Step 3: Implement** the script. Order of the report:
  1. Batches, players, games; players who never reached 4 visible points (count and win rate); dropped features.
  2. Halves (by batch, or by seed parity with a note), ARI per k, chosen k, stable or tentative.
  3. Per group (largest first): size and share; profile (mean of each feature, and its difference from all players in standard scores, the 6 largest named in words such as "ore +1.4"); win rate with Wilson range; by seat; by opening-pips third (cut points from all reached players); mean read turn.
  4. Real check: each real player's nearest group (opening columns, scaled with the bots' scaler), real players and real win rate per group, flagged "one recorder's 50 games".
  5. Closing line: bot games, not people.
- [ ] **Step 4: Run** the tests and the full suite. Expected all pass.
- [ ] **Step 5: Commit**: "Archetypes: report script with the real-game check".

### Task 4: Hand-off and review

- [ ] **Step 1:** Small run here on a fresh 200-game batch of 4 Traders to see a full report; read it for sense.
- [ ] **Step 2:** ROADMAP: the command for Eyal's PC (`.venv\Scripts\python -m pip install -r requirements.txt`, then `.venv\Scripts\python scripts/archetypes.py T_0_4000 T_4000_8000`), and what to paste back. Learning log: clustering, standard scores, stability.
- [ ] **Step 3:** One fresh reviewer on the branch. Fix what is real.
- [ ] **Step 4:** Commit and push. Naming the groups and the FINDINGS entry happen after the real run, from its output.
