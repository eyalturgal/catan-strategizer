# Strategizer v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a Streamlit page where Eyal clicks in a board, picks his seat and marks the draft, and within seconds sees 3 routes (cities first, roads and settlements, development cards), each with an opening, a plan and its evidence, read from look-alike openings in 8,000 recorded bot games.

**Architecture:** a one-time script builds a reference table (one row per recorded player: opening, archetype group, plan measures) and runs the trust checks. A new package `src/catan/strategizer/` lists the openings open to a seat (predicting other picks with setup-only Catanatron games), scores each opening by its 1,000 nearest look-alikes, picks one opening per route and summarizes the route's winning look-alikes into a plan. A new page `app/pages/strategizer.py` handles click entry and shows the routes.

**Tech Stack:** Python 3.12, pandas, numpy, Streamlit 1.57 (popover, segmented_control, multiselect, `streamlit.testing.v1.AppTest`), Catanatron (installed), pytest. No new library.

**Spec:** `docs/superpowers/specs/2026-12-16-strategizer-v1-design.md`

## Global Constraints

- No em dashes in anything Eyal reads (page text, docs, script output).
- Every number on the page shows its sample size and a 95% range where it is a rate; the label "bot games" appears on every route; thin evidence is flagged.
- Ties are ties: a route whose range overlaps the best route's is labeled "tied with the best", never ranked below it.
- If the reference's trust checks failed (`checks` in `reference.json`), the page shows routes and plans without win rates or best/tied/behind labels, under a banner saying the ranking failed its check.
- Look-alikes: K = 1,000 nearest reference players; distance = sum of squared pip differences over the 5 resources + 9 when the harbor kind (none, 3:1, 2:1) differs.
- A round is one turn per player: round = ceil(turn / 4) (turns 1 to 4 are round 1, `docs/DATA_SCHEMA.md`).
- Opponents' picks are predicted with `"F"` in a setup-only game with fixed seed 0, so the same board and marks always give the same prediction.
- Data never committed; run commands with `.venv\Scripts\python`; never copy Catanatron code.
- Game rules come from `docs/RULES.md` and the board model, never from memory.

## Review Focus

1. **Marks that break the rules** (a repeated spot, a spot next to another settlement, more than 8): the page lists the problem and shows no routes; nothing crashes. Test in Task 3 (`check_placed`).
2. **Seat 4 and seat 1:** seat 4 picks 4th and 5th with nothing between; seat 1 picks 1st and 8th with 6 picks between. Test in Task 3.
3. **Both of Eyal's picks already marked:** the only opening is his own pair; routes still show (all three plans for that one opening). Test in Task 4.
4. **A route whose look-alikes include no winner of its group:** the plan says "no winners went this way" and the page doesn't crash on empty medians. Test in Task 4.
5. **An incomplete or illegal board** (missing hexes, 5 wood, a number on the desert, wrong harbors): plain-word problems, no Board, no routes. Test in Task 4 (`board_from_inputs`).

---

### Task 1: Look-alike scoring

**Files:**
- Create: `src/catan/strategizer/__init__.py` (empty), `src/catan/strategizer/lookalike.py`
- Test: `tests/test_lookalike.py`

**Interfaces:**
- Produces:
  - `K = 1000`, `HARBOR_PENALTY = 9`, `HARBOR_KINDS = ("none", "3:1", "2:1")`, `PIP_COLS = [f"pips_{r}" for r in RESOURCES]`
  - `harbor_kind(harbors: Iterable[str | None]) -> str`: "2:1" if any is a resource, else "3:1" if any is "3:1", else "none"
  - `opening_features(board: Board, corners: Sequence[int]) -> dict`: `PIP_COLS` summed over the corners' `spot(...).pips_by_resource`, plus `"harbor"` from `board.harbor_at`
  - `nearest(ref: pd.DataFrame, openings: pd.DataFrame, k: int = K) -> tuple[np.ndarray, np.ndarray]`: for each opening row, the positions in `ref` of its k nearest rows and their distances, each shape (len(openings), min(k, len(ref))); ties broken by lower position
  - `win_stats(won: np.ndarray, idx: np.ndarray, dist: np.ndarray) -> pd.DataFrame`: columns `n, wins, rate, lo, hi, mean_dist` (Wilson range from `catan.stats.wilson`)

- [ ] **Step 1: Write the failing tests**

```python
def test_harbor_kind_prefers_two_to_one():
    assert harbor_kind([None, "3:1"]) == "3:1"
    assert harbor_kind(["3:1", "ore"]) == "2:1"
    assert harbor_kind([None, None]) == "none"

def test_opening_features_add_both_corners():
    b = EXAMPLE_BOARD
    f = opening_features(b, [c1, c2])  # pick two corners of EXAMPLE_BOARD by hand
    assert sum(f[c] for c in PIP_COLS) == spot(b, c1).pips + spot(b, c2).pips
    assert f["harbor"] == harbor_kind([b.harbor_at(c1), b.harbor_at(c2)])

def test_nearest_uses_pips_and_harbor_penalty():
    ref = pd.DataFrame({**{c: [0, 0, 0] for c in PIP_COLS}, "harbor": ["none", "2:1", "none"]})
    ref.loc[2, "pips_ore"] = 2          # distance 4 from an all-zero opening
    q = pd.DataFrame({**{c: [0] for c in PIP_COLS}, "harbor": ["none"]})
    idx, dist = nearest(ref, q, k=2)
    assert idx.tolist() == [[0, 2]] and dist.tolist() == [[0, 4]]   # row 1 is 9 away (harbor)

def test_win_stats_counts_and_range():
    s = win_stats(np.array([1, 0, 1, 0]), np.array([[0, 1, 2]]), np.array([[0.0, 1.0, 2.0]]))
    assert s.loc[0, "n"] == 3 and s.loc[0, "wins"] == 2 and s.loc[0, "mean_dist"] == 1.0
    assert s.loc[0, "lo"] < 2 / 3 < s.loc[0, "hi"]
```

- [ ] **Step 2: Run to see them fail.** `.venv\Scripts\python -m pytest tests/test_lookalike.py -q`. Expected: FAIL, module not found.
- [ ] **Step 3: Implement** `lookalike.py`. Vectorized numpy distances (openings x reference); `np.argsort(kind="stable")` on each row (or `argpartition` then a stable sort of the k) so ties go to the lower position.
- [ ] **Step 4: Run the tests.** Expected: 4 passed.
- [ ] **Step 5: Commit** `git add src/catan/strategizer tests/test_lookalike.py` then `git commit -m "Strategizer: look-alike scoring"`.

---

### Task 2: The reference table and the trust checks

**Files:**
- Create: `src/catan/strategizer/reference.py`, `scripts/build_reference.py`
- Test: `tests/test_reference.py`, `tests/test_scripts.py` (one new test)

**Interfaces:**
- Consumes: Task 1; `catan.analysis.archetypes.player_features, usable_features, fit_groups, FEATURES`; `catan.data.load`
- Produces:
  - `GROUPS = ("cities first", "roads and settlements", "development cards")`
  - `PLAN_COLS = ["turn_third_settlement", "turn_first_city", "turn_first_dev", "turn_7_points", "turn_10_points", "settlements", "cities", "dev_bought", "longest_road", "largest_army", "vp_cards"]` plus `net_<resource>` for each resource (player got minus gave, plus bank got minus gave)
  - `name_groups(features: pd.DataFrame, labels: pd.Series) -> pd.Series`: the label with the highest mean `dev_bought` is "development cards"; of the other two, the higher mean `cities` is "cities first"; the last is "roads and settlements"
  - `build_reference(batches: list[str], root: Path | None = None) -> pd.DataFrame`: one row per player: `batch, game_seed, seat, won`, `PIP_COLS`, `harbor`, `group` (None for players who never reached the early read), `PLAN_COLS`, `net_*`. Groups fitted with k = 3 on the reached players' usable `FEATURES`, as `scripts/archetypes.py` does
  - `thin_cutoff(ref: pd.DataFrame, k: int = K, sample: int = 2000) -> float`: the 95th percentile of mean look-alike distance over up to `sample` reference openings (random_state 0)
  - `save_reference(ref, meta: dict, root=None)`, `load_reference(root=None) -> tuple[pd.DataFrame, dict]`: `data/processed/reference/players.parquet` and `reference.json` (`cutoff`, `batches`, `built`, `checks`). `root` defaults to the environment variable `CATAN_DATA_ROOT`, else `catan.data.store.DATA_ROOT`
  - `seat_rates(ref) -> dict[int, tuple[float, float, float, int]]`: rate, lo, hi, n per seat
  - `scripts/build_reference.py [batches...] [--root DIR] [--gate1 FILE]`: builds and saves; prints group shares, cutoff; runs the checks and stores each pass/fail in `meta["checks"]`:
    - held-out: reference from the first batch, score the second batch's players; win rate by fifths of score; **pass** if the top fifth's range lies entirely above the bottom fifth's
    - within-game: in each second-batch game the top-scored player; **pass** if their win rate's range lies entirely above 25%
    - Gate 1 (Task 6 adds it)

- [ ] **Step 1: Write the failing tests** (`tests/test_reference.py`)

```python
def test_name_groups_by_profile():
    f = pd.DataFrame({"dev_bought": [3, 0, 0, 0], "cities": [0, 2, 0, 0]})
    names = name_groups(f, pd.Series([2, 0, 1, 1]))
    assert names.tolist() == ["development cards", "cities first", "roads and settlements", "roads and settlements"]

def test_reference_round_trip(tmp_path):
    ref = pd.DataFrame({**{c: [1] for c in PIP_COLS}, "harbor": ["none"], "won": [True], "seat": [1], "group": ["cities first"]})
    save_reference(ref, {"cutoff": 5.0, "checks": {"held_out": True}}, root=tmp_path)
    back, meta = load_reference(root=tmp_path)
    assert meta["cutoff"] == 5.0 and back.equals(ref)
```

and in `tests/test_scripts.py`, following `test_archetypes_script`: two small batches with `scripts/sim_batch.py` (4 games each, 4 `T`), then `scripts/build_reference.py a b --root tmp`; assert exit 0, `reference.json` exists, and the output contains "held-out", "within-game", "cutoff" and each of `GROUPS`.

- [ ] **Step 2: Run to see them fail.** Expected: FAIL, module or script not found.
- [ ] **Step 3: Implement** `reference.py` and the script. The script prints "PASS" or "FAIL" per check and "bot games".
- [ ] **Step 4: Run the tests.** Expected: pass.
- [ ] **Step 5: Build the real reference on Eyal's PC.** `.venv\Scripts\python scripts/build_reference.py T_0_4000 T_4000_8000`. Expected: group shares near 54% / 36% / 10% of reached players (`FINDINGS.md`, archetypes); both checks printed with their numbers. If a check fails, keep going (the page handles it) and say so to Eyal.
- [ ] **Step 6: Commit** `git commit -m "Strategizer: reference table and trust checks"` (code and tests only).

---

### Task 3: The draft: picks, predictions, candidates

**Files:**
- Create: `src/catan/strategizer/draft.py`
- Test: `tests/test_draft.py`

**Interfaces:**
- Consumes: `run_game(..., setup_only=True)`, `_make`, `parse_bot`, `CORNER_TO_NODE`, `NODE_TO_CORNER` (as `src/catan/sim/forced.py` uses them); `open_spots`, `is_legal`; `spot`; `CORNER_HARBOR_SPOT`; `CORNER_NEIGHBORS`
- Produces:
  - `DRAFT_SEATS = (1, 2, 3, 4, 4, 3, 2, 1)`; `pick_numbers(seat: int) -> tuple[int, int]` = `(seat, 9 - seat)`
  - `draft_bot(base: str, fixed: dict[int, int])`: a runner bot factory; at setup settlement number k (settlements already on the board + 1) it plays `fixed[k]` if given, else its own choice; raises `ValueError` if `fixed[k]` isn't open. Seat-independent, so every seat uses the same factory
  - `predict_draft(board: Board, fixed: dict[int, int], seed: int = 0) -> list[int]`: the 8 setup settlements in pick order
  - `check_placed(placed: Sequence[int]) -> list[str]`: plain-word problems: more than 8, a repeated spot, a spot next to an earlier one
  - `first_candidates(board: Board, taken: Sequence[int], n_top: int = 15, n_harbor: int = 3) -> list[int]`: the n_top open spots by pips (ties: lower corner), then up to n_harbor best open harbor corners by pips not already listed
  - `@dataclass(frozen=True) Options: before: tuple[int, ...]; pairs: tuple[tuple[int, int], ...]; between: dict[int, tuple[int, ...]]; marked: int` (`before`: picks ahead of Eyal's first; `between[first]`: picks between his two; `marked`: how many picks came from Eyal's marks, the rest are predicted)
  - `draft_options(board: Board, seat: int, placed: Sequence[int]) -> Options` (algorithm below)
  - `spots_to_head_for(board: Board, own: Sequence[int], taken: Sequence[int], n: int = 3) -> dict[int, list[Spot]]`: for each own corner, the open corners exactly 2 roads away (neighbors of neighbors, not neighbors, not own), not blocked by any taken settlement, top n by pips

`draft_options` algorithm: `s1, s2 = pick_numbers(seat)`; `fixed = {i + 1: c for i, c in enumerate(placed)}`. If `len(placed) >= s2`: the only pair is `(placed[s1-1], placed[s2-1])`. Otherwise `base = predict_draft(board, fixed)`; `before = base[:s1-1]`; firsts = `[placed[s1-1]]` if marked, else `first_candidates(board, before)`. For each first: `picks = predict_draft(board, {**{i + 1: base[i] for i in range(s1 - 1)}, **fixed, s1: first})`; `between[first] = picks[s1:s2-1]`; pairs `(first, s)` for every `s` in `open_spots(picks[:s2-1])`.

- [ ] **Step 1: Write the failing tests**

```python
def test_pick_numbers():
    assert pick_numbers(1) == (1, 8) and pick_numbers(4) == (4, 5)

def test_predict_draft_keeps_fixed_picks_and_obeys_the_distance_rule():
    picks = predict_draft(generate_board(5), {1: 36, 3: 8})
    assert picks[0] == 36 and picks[2] == 8 and len(set(picks)) == 8
    assert all(is_legal(c, picks[:i]) for i, c in enumerate(picks))

def test_predict_draft_is_repeatable():
    b = generate_board(5)
    assert predict_draft(b, {}) == predict_draft(b, {})

def test_fixed_pick_that_is_not_open_raises():
    with pytest.raises(ValueError):
        predict_draft(generate_board(5), {1: 36, 2: 36})

def test_check_placed_finds_repeats_and_neighbors():
    c = 10; n = next(iter(CORNER_NEIGHBORS[c]))
    assert check_placed([c, c]) and check_placed([c, n]) and check_placed(list(range(0, 54, 6))[:9])
    assert check_placed([]) == []

def test_seat_4_has_nothing_between_and_seat_1_has_six():
    b = generate_board(5)
    o4 = draft_options(b, 4, [])
    assert len(o4.before) == 3 and all(len(v) == 0 for v in o4.between.values())
    o1 = draft_options(b, 1, [])
    assert len(o1.before) == 0 and all(len(v) == 6 for v in o1.between.values())

def test_options_never_use_a_taken_spot():
    b = generate_board(5)
    o = draft_options(b, 2, [36])
    for first, second in o.pairs:
        taken = [*o.before, first, *o.between[first]]
        assert first not in o.before and is_legal(second, taken)

def test_both_picks_marked_gives_one_pair():
    b = generate_board(5)
    picks = predict_draft(b, {})
    assert draft_options(b, 2, picks[:7]).pairs == ((picks[1], picks[6]),)

def test_spots_to_head_for_are_two_roads_away_and_open():
    b = generate_board(5)
    out = spots_to_head_for(b, [36], [36])
    for s in out[36]:
        assert s.corner not in CORNER_NEIGHBORS[36] and any(s.corner in CORNER_NEIGHBORS[m] for m in CORNER_NEIGHBORS[36])
```

- [ ] **Step 2: Run to see them fail.** Expected: FAIL, module not found.
- [ ] **Step 3: Implement** `draft.py`.
- [ ] **Step 4: Run the tests.** Expected: pass; `draft_options` for one seat runs in under 5 seconds (print the time once).
- [ ] **Step 5: Commit** `git commit -m "Strategizer: draft predictions and candidate openings"`.

---

### Task 4: Routes, plans and board entry

**Files:**
- Create: `src/catan/strategizer/routes.py`, `src/catan/strategizer/entry.py`
- Test: `tests/test_routes.py`, `tests/test_entry.py`

**Interfaces:**
- Consumes: Tasks 1 to 3; `resource_pips`, `TILE_COUNTS`, `NUMBER_TOKENS`, `HARBOR_COUNTS`, `HARBOR_SPOTS`, `Board`
- Produces (`routes.py`):
  - `round_of(turn) -> int | None`: `ceil(turn / 4)`, None for missing
  - `@dataclass Route: group: str; first: int; second: int; n: int; wins: int; rate: float; lo: float; hi: float; group_wins: int; group_share: float; label: str; thin: bool; plan: dict; between: tuple[int, ...]`; `label` in `("best", "tied with the best", "clearly behind")`
  - `plan_for(winners: pd.DataFrame, board: Board) -> dict`: keys `winners` (count), `third_settlement_round`, `first_city_round`, `settlement_first_share` (share whose third settlement came before their first city, a missing turn counting as never), `first_dev_round`, `seven_points_round`, `ten_points_round`, `settlements`, `cities`, `dev_bought` (medians), `longest_road_share`, `largest_army_share`, `vp_card_share`, `trade_for` (up to 2 resources with the highest positive mean `net_*`, each with its board pips, the typical pips for its hex count, and its 2:1 harbor's corners). With no winners: `{"winners": 0}`
  - `pick_routes(pairs: list[tuple[int, int]], stats: pd.DataFrame, idx: np.ndarray, ref: pd.DataFrame, cutoff: float) -> list[Route]`: one route per group: the pair with the most look-alike winners of that group, ties to the higher rate; then labels against the route with the highest rate (overlapping ranges: tied); `thin` if `mean_dist > cutoff` or `wins < 50` or `group_wins < 50`; routes ordered by rate
  - `routes_for(board: Board, seat: int, placed: Sequence[int], ref: pd.DataFrame, cutoff: float) -> tuple[Options, list[Route]]`: `draft_options`, features for every pair, `nearest`, `win_stats`, `pick_routes`, then each route's plan from its look-alike winners in its group, plus `spots_to_head_for` with the route's full predicted draft (`predict_draft` with both of Eyal's picks fixed) stored in `plan["head_for"]`
- Produces (`entry.py`):
  - `TERRAINS = ("wood", "brick", "sheep", "wheat", "ore", "desert")`, `NUMBERS = (2, 3, 4, 5, 6, 8, 9, 10, 11, 12)`, `HARBOR_TYPES = ("3:1", "wood", "brick", "sheep", "wheat", "ore")`
  - `HEX_ROWS = ((0, 1, 2), (3, 4, 5, 6), (7, 8, 9, 10, 11), (12, 13, 14, 15), (16, 17, 18))`
  - `HARBOR_PLACES: dict[int, tuple[str, int]]`: harbor spot to (side, hex): `{0: ("above", 0), 1: ("above", 1), 2: ("right", 6), 3: ("right", 11), 4: ("right", 15), 5: ("below", 17), 6: ("below", 16), 7: ("left", 12), 8: ("left", 3)}`
  - `board_from_inputs(terrains, numbers, harbors) -> tuple[Board | None, list[str]]`: problems in plain words: hexes still empty, a terrain or number or harbor type over or under its count ("wood: 5 placed, a board has 4"), a number on the desert, a non-desert without a number; `Board(...)` only when there are none (its `ValueError` also caught and reported)
  - `inputs_from_board(board: Board) -> tuple[list, list, list]` for the quick fill

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_entry.py
def test_board_from_inputs_round_trip():
    b = COLONIST_BOARDS["board1"]
    built, problems = board_from_inputs(*inputs_from_board(b))
    assert problems == [] and built == b

def test_board_from_inputs_lists_problems():
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    t[0] = None; h[0] = None
    built, problems = board_from_inputs(t, n, h)
    assert built is None and any("terrain" in p for p in problems) and any("harbor" in p for p in problems)
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    t[t.index("brick")] = "wood"
    assert any("wood: 5 placed" in p for p in board_from_inputs(t, n, h)[1])

def test_harbor_places_match_the_board_model():
    assert {s: hx for s, (_, hx) in HARBOR_PLACES.items()} == {s: hx for s, (hx, _) in enumerate(HARBOR_SPOTS)}

# tests/test_routes.py (a synthetic reference: 4,000 rows from generate_board openings or random pips, seeded, with groups and plan columns filled)
def test_round_of():
    assert round_of(1) == 1 and round_of(4) == 1 and round_of(5) == 2 and round_of(None) is None

def test_three_routes_one_per_group_with_legal_openings(): ...   # routes_for on generate_board(5), seat 2: 3 routes, groups == set(GROUPS), each pair legal, exactly one "best"
def test_labels_tied_and_behind(): ...                           # pick_routes on hand-made stats: overlapping range is tied, a range entirely below is clearly behind
def test_route_with_no_group_winners_has_empty_plan(): ...      # a reference with no development-card winners: that route's plan == {"winners": 0}, thin is True
def test_both_picks_marked_still_gives_three_routes(): ...      # placed = first 7 predicted picks, seat 2: every route uses that one pair
def test_plan_for_medians_and_trade_for(): ...                  # 3 hand-made winners: rounds, settlement_first_share, trade_for picks the top positive net resource
```

(The `...` tests carry the assertions named in their comments; write each out in full.)

- [ ] **Step 2: Run to see them fail.** Expected: FAIL, modules not found.
- [ ] **Step 3: Implement** `entry.py` and `routes.py`.
- [ ] **Step 4: Run the tests.** Expected: pass.
- [ ] **Step 5: Commit** `git commit -m "Strategizer: routes, plans and board entry"`.

---

### Task 5: The page

**Files:**
- Create: `app/pages/strategizer.py`
- Modify: `app/board_svg.py` (`board_html(..., marks: dict[int, str] | None = None)`: rings on marked corners, `"you"`, `"taken"` and `"predicted"` in three distinct colors, with a small legend)
- Test: `tests/test_app.py` (new, `streamlit.testing.v1.AppTest`)

**Interfaces:**
- Consumes: Tasks 2 to 4
- Produces: the page, top to bottom:
  1. Title "Strategizer" and one line: what it does, "from 8,000 bot games, not people".
  2. **Board entry:** quick fill (select: random board by seed, the 5 Colonist screenshot boards; button "Load"). Tiles: one row of `st.columns` per `HEX_ROWS` row, offset to look like the board (spacer columns of `5 - len(row)` half-hex units on each side), each tile an `st.popover` labeled with its terrain and number (or "?") holding a terrain `st.segmented_control` and a number `st.segmented_control` (number labels show their dots); harbor popovers labeled with an anchor and their type, placed per `HARBOR_PLACES` (rows above and below for "above" and "below", at the row's ends for "left" and "right"). Session-state keys `t{h}`, `n{h}`, `h{s}`. The live drawing (`board_html` with spot numbers and marks) beside the tiles. Problems from `board_from_inputs` listed until the board is legal.
  3. **Seat** (radio 1 to 4) and **the draft so far** (`st.multiselect` of spot numbers, in the order placed, Eyal's own included; help text says so). Problems from `check_placed` listed.
  4. **Routes** (only for a legal board and draft): a line "likely taken before you" with `Options.before`; then 3 columns, one per route, in rate order: name, label, thin flag, the opening ("spots 12 and 30", what each produces), "won 29% (27 to 31%), 1,000 look-alikes, 290 winners", "62% of those winners went this way", the seat's overall rate for context; early, mid and late game lines from the plan in rounds; trade for; spots to head for; and under every route "Bot games. A pattern among winners with similar openings, not a promise: an early city partly means lucky dice." Without passed checks: no rates or labels, and the banner.
  5. Cached: the reference with `st.cache_resource`; `routes_for` with `st.cache_data` keyed by the board text, seat and marks.
- [ ] **Step 1: Write the failing test** (`tests/test_app.py`): build a small synthetic reference in `tmp_path`, set `CATAN_DATA_ROOT`, run `AppTest.from_file("app/pages/strategizer.py", default_timeout=60)`; choose "Colonist screenshot 1", click "Load", run; assert no exception and the page text contains "cities first", "roads and settlements", "development cards" and "bot games". A second test: with `t0` cleared, assert the problems list shows and no route text appears.
- [ ] **Step 2: Run to see it fail.** Expected: FAIL, file not found.
- [ ] **Step 3: Implement** the page and the `marks` option.
- [ ] **Step 4: Run the tests**, then the full suite: `.venv\Scripts\python -m pytest -q`. Expected: all pass.
- [ ] **Step 5: Look at it.** `.venv\Scripts\python -m streamlit run app/main.py`, open the Strategizer page in the browser pane, load screenshot board 1, seat 2; screenshot the routes; enter a board by clicks for timing (aim: under 2 minutes).
- [ ] **Step 6: Commit** `git commit -m "Strategizer page: click entry and routes"`.

---

### Task 6: Gate 1 agreement (cut first if short of time, after Task 8)

**Files:**
- Modify: `scripts/build_reference.py` (`--gate1 FILE`), `tests/test_scripts.py`

**Interfaces:**
- Consumes: Task 1; a Gate 1 file (`data/sim/gate1_Thuman_0_3000.parquet`: rows with `board_id`, `forced`, `version` strong or weak, pips and `start_harbors`)
- Produces: per board, the forced player's look-alike rate in the strong version vs the weak one; **pass** if strong scores higher on at least 80% of boards; stored in `meta["checks"]["gate1"]`.

- [ ] **Step 1:** failing script test on a tiny hand-made Gate 1 parquet (2 boards, strong clearly stronger): output contains "Gate 1" and "PASS".
- [ ] **Step 2:** run, see it fail. **Step 3:** implement. **Step 4:** pass. **Step 5:** run on the real file. **Step 6: Commit** `git commit -m "Strategizer: Gate 1 agreement check"`.

---

### Task 7: Docs

**Files:** `docs/DECISIONS.md` (new entry 2026-12-16: instant look-alike routes replace per-board simulation; why; options considered), `CLAUDE.md` ("How the tool judges a board": the new direction), `ROADMAP.md` (Phase 5 items and next action), `docs/FINDINGS.md` (the trust checks: held-out, within-game, Gate 1, with numbers and sample sizes), `docs/LEARNING_LOG.md` (nearest neighbors; why a held-out check), `README.md` (how to build the reference and open the page).

- [ ] **Step 1:** write them (no em dashes; check with `grep -c "—"`). **Step 2: Commit** `git commit -m "Strategizer v1: docs"`.

---

### Task 8 (stretch, only if time allows): spiral auto-fill

On the page, after 2 or more numbers are entered on a board whose terrains are complete, if exactly one of the 12 spiral layouts (`spiral_numbers(desert, corner, clockwise)` for 6 corners x 2 directions) agrees with every entered number, offer a button "Fill the rest from the spiral". Test: on screenshot board 1 with its desert and 2 of its numbers, the helper `spiral_fill(desert, known: dict[int, int]) -> tuple[int | None, ...] | None` returns that board's numbers; with conflicting numbers it returns None. Commit `git commit -m "Strategizer: fill numbers from the spiral"`.
