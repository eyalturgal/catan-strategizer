# Phase 3: Game Tables Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record every simulated game move by move into Parquet tables, build per-player, per-board and per-game summaries from them, and check the tables agree with the games.

**Architecture:** A `Recorder` hooks into the runner's existing game loop and only reads `game.state`. After each move it writes one move row and the hand changes it caused (card rows); at each turn end it writes 4 snapshot rows. `src/catan/data/` stores those raw tables in parts, builds the summaries from them, and runs the checks. Two scripts drive it: `sim_batch.py` (play, store, build) and `build_tables.py` (rebuild the summaries only).

**Tech Stack:** Python 3.12, Catanatron (pinned commit), pandas 3.1.1, pyarrow 26.0.1, pytest 9.2.0. No new libraries.

**Spec:** `docs/superpowers/specs/2026-12-10-phase3-game-tables-design.md` (approved by Eyal 2026-12-10)

## Global Constraints

- Recording only *reads* `game.state`. It never draws a random number or changes the game.
- Game n: board `generate_board(n)`, game seed `1_000_000 + n`, board id `gen:{n}` (unchanged from Phase 2).
- Every table has `batch`, `game_seed` and `source` (always "sim" here).
- Players are named by seat 1 to 4: seat = position in `game.state.colors` + 1. Catanatron's player-state keys are `P{seat-1}_...`.
- Corners, roads and hexes use our numbering, via `NODE_TO_CORNER`, `EDGE_TO_ROAD` and `hex_of` from `src/catan/sim/translate.py`.
- Card names: `wood, brick, sheep, wheat, ore, knight, victory_point, monopoly, year_of_plenty, road_building`. Move types: Catanatron's `ActionType` name in lowercase (`roll`, `build_city`, `maritime_trade`, `discard_resource` ...).
- Raw tables: `data/raw/sim/<batch>/<table>/part-00000.parquet`. Summaries: `data/processed/<batch>/<table>.parquet`. Never committed.
- Batch names: letters, digits, `_` and `-` only.
- Every simulation script calls `ensure_hash_seed()` before anything else.
- Tests: `.venv\Scripts\python -m pytest`. Commit messages have no double quotes and end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; confirm with `git log -1`.
- Anything Eyal reads (docs, script output): plain English, no em dashes.

## Review Focus

1. **A game that hits Catanatron's 1,000-turn limit** has no winner. The tables must still build, `finished` is false, nobody has `won`, and the checks don't flag it. Test in Task 3 and Task 4.
2. **Reusing a batch name** must refuse to overwrite unless told to, and say how. Test in Task 2.
3. **"Never happened" must be empty, not 0.** A player who never built a city gets an empty `turn_first_city`; a 0 would read as "turn 0". Test in Task 3.
4. **Boards not from the generator** (Eyal's Colonist boards) must round-trip through the games table and summarize correctly. Tests in Task 1 and Task 3.
5. **A part file where a column happens to be all empty** (for example no 2:1 trades in 4 games) must still load together with the other parts. Test in Task 2.

---

### Task 1: Record one game

**Files:**
- Modify: `src/catan/board/board.py` (add `board_to_text`, `board_from_text`)
- Modify: `src/catan/sim/translate.py` (rename `_hex_of` to public `hex_of`; 3 uses, lines 54, 67, 89)
- Modify: `src/catan/sim/runner.py` (`run_game` gets a `recorder` parameter)
- Create: `src/catan/sim/recorder.py`
- Test: `tests/test_board.py` (round trip), `tests/test_recorder.py`

**Interfaces:**
- Produces, in `catan.board.board`:
  - `board_to_text(board: Board) -> dict[str, str]` with keys `terrains`, `numbers`, `harbors`, each comma-joined in hex or spot order. Desert number: empty string.
  - `board_from_text(terrains: str, numbers: str, harbors: str) -> Board`
- Produces, in `catan.sim.translate`: `hex_of(coordinate) -> int`
- Produces, in `catan.sim.runner`: `run_game(board, bots, seed, recorder=None) -> Game`. Before each `execute` it notes `setup = game.state.is_initial_build_phase`; after it calls `recorder.after_move(game, setup)` if a recorder was given. Nothing else in the loop changes.
- Produces, in `catan.sim.recorder`:
  - `CARDS: tuple[str, ...]`, the 5 resources then the 5 development cards, in the order above
  - `class Recorder(batch: str, seed: int)` with `after_move(game: Game, setup: bool) -> None` and `finish(game: Game, board: Board, bots: Sequence[Bot], board_id: str) -> dict[str, list[dict]]`
  - `@dataclass GameRecord: game: Game; tables: dict[str, list[dict]]` with keys `games`, `moves`, `cards`, `turns`
  - `record_game(board: Board, bots: Sequence[Bot], seed: int, board_id: str, batch: str) -> GameRecord`

**Row columns** (missing values are `None`):
- `moves`: batch, game_seed, source, move, turn, phase, seat, type, corner, road, hex, victim_seat, card, die_1, die_2, give, give_count, get
- `cards`: batch, game_seed, source, move, seat, card, change
- `turns`: batch, game_seed, source, turn, final, seat, points, visible_points, settlements, cities, roads, road_length, longest_road, largest_army, knights_played, cards_in_hand, dev_cards_in_hand
- `games`: batch, game_seed, source, board_id, terrains, numbers, harbors, bot_1..bot_4, color_1..color_4 (by seat), winner_seat, finished, turns, rolls, catanatron_version, code_version, vps_to_win, discard_limit, friendly_robber

**Rules the recorder follows:**
- **Turn numbers:** 0 during setup. The first move with `setup` false is turn 1. After recording an `end_turn` move, the turn goes up by 1. `phase` is "setup" or "play", from the `setup` flag.
- **The move:** read from `game.state.action_records[-1]` (its `action` and `result`):
  - `build_settlement`, `build_city`: `corner = NODE_TO_CORNER[value]`
  - `build_road`: `road = EDGE_TO_ROAD[value]`
  - `roll`: `die_1, die_2 = result`
  - `move_robber`: value is `(coordinate, victim color or None)`; `hex = hex_of(coordinate)`, `victim_seat`, `card` = result (the stolen resource) or None
  - `discard_resource`, `play_monopoly`: `card` = value
  - `buy_development_card`: `card` = result
  - `play_year_of_plenty`: `card` = the value's resources joined with commas
  - `maritime_trade`: value is 5 slots; the first 4 are the cards given (unused slots are None, so 2:1 has 2 Nones), the last is the card received. `give` = first slot, `give_count` = filled slots among the first 4, `get` = the last slot
- **Cards:** the recorder keeps each seat's last known counts of all 10 `CARDS` (from `P{i}_{CARD}_IN_HAND`, starting at 0). After every move it writes one row per (seat, card) whose count changed.
- **Turns:** after an `end_turn` move, 4 rows (the turn that just ended, `final` false). `finish` adds 4 rows for the current turn with `final` true. Columns from state: settlements = 5 − `SETTLEMENTS_AVAILABLE`, cities = 4 − `CITIES_AVAILABLE`, roads = 15 − `ROADS_AVAILABLE`, points = `ACTUAL_VICTORY_POINTS`, visible_points = `VICTORY_POINTS`, road_length = `LONGEST_ROAD_LENGTH`, longest_road = `HAS_ROAD`, largest_army = `HAS_ARMY`, knights_played = `PLAYED_KNIGHT`, cards_in_hand = the 5 resources, dev_cards_in_hand = the 5 development cards.
- **Versions:** `catanatron_version` = the first 7 characters of `vcs_info.commit_id` in `importlib.metadata.distribution("catanatron").read_text("direct_url.json")`, falling back to the package version. `code_version` = `git rev-parse --short HEAD`, or "unknown". Look both up once per process (`functools.cache`). Rules columns: 10, 7, False.

- [ ] **Step 1: Write the failing tests**

In `tests/test_board.py`:
```python
def test_board_text_round_trip():
    for board in [EXAMPLE_BOARD, *COLONIST_BOARDS.values()]:
        assert board_from_text(**board_to_text(board)) == board
```

`tests/test_recorder.py` uses module fixtures `rec = record_game(EXAMPLE_BOARD, ["F"]*4, seed=1, board_id="example", batch="test")` and `plain = run_game(EXAMPLE_BOARD, ["F"]*4, seed=1)`, plus a helper `of_type(rec, t)` that returns the move rows of type t. If seed 1 has no city or development card purchase, use the first seed that has both, and say so in the fixture.
```python
def test_recording_does_not_change_the_game(rec, plain):
    key = lambda g: [(r.action.color, r.action.action_type, r.action.value, r.result) for r in g.state.action_records]
    assert key(rec.game) == key(plain)
    assert rec.game.winning_color() == plain.winning_color()

def test_one_move_row_per_action(rec):
    moves = rec.tables["moves"]
    assert [m["move"] for m in moves] == list(range(len(rec.game.state.action_records)))
    assert [m["type"] for m in moves] == [r.action.action_type.name.lower() for r in rec.game.state.action_records]

def test_setup_is_the_first_16_moves(rec):
    moves = rec.tables["moves"]
    assert all(m["phase"] == "setup" and m["turn"] == 0 for m in moves[:16])
    assert Counter(m["type"] for m in moves[:16]) == {"build_settlement": 8, "build_road": 8}
    assert [m["seat"] for m in moves[:16] if m["type"] == "build_settlement"] == [1, 2, 3, 4, 4, 3, 2, 1]
    assert (moves[16]["type"], moves[16]["phase"], moves[16]["turn"]) == ("roll", "play", 1)

def test_turn_goes_up_by_one_after_each_end_turn(rec):
    play = [m for m in rec.tables["moves"] if m["phase"] == "play"]
    for a, b in zip(play, play[1:]):
        assert b["turn"] == a["turn"] + (a["type"] == "end_turn")

def test_dice_are_our_dice(rec):
    rolls = [(m["die_1"], m["die_2"]) for m in of_type(rec, "roll")]
    dice = dice_stream(1)
    assert rolls == [next(dice) for _ in rolls]

def test_positions_use_our_numbering(rec):
    moves = rec.tables["moves"]
    assert all(0 <= m["corner"] < 54 for m in moves if m["type"] in ("build_settlement", "build_city"))
    assert all(0 <= m["road"] < 72 for m in moves if m["type"] == "build_road")
    for settle, road in zip(moves[0:16:2], moves[1:16:2]):  # each setup road touches the settlement just placed
        assert settle["corner"] in EDGES[road["road"]]
    assert all(0 <= m["hex"] < 19 and m["victim_seat"] in (1, 2, 3, 4, None) for m in of_type(rec, "move_robber"))

def test_cards_add_up_to_the_final_hands(rec):
    totals = Counter()
    for c in rec.tables["cards"]:
        totals[c["seat"], c["card"]] += c["change"]
    ps = rec.game.state.player_state
    for seat in range(1, 5):
        for card in CARDS:
            assert totals[seat, card] == ps[f"P{seat - 1}_{card.upper()}_IN_HAND"]

def test_a_city_costs_3_ore_and_2_wheat(rec):
    cities = of_type(rec, "build_city")
    assert cities
    for m in cities:
        changes = sorted((c["seat"], c["card"], c["change"]) for c in rec.tables["cards"] if c["move"] == m["move"])
        assert changes == [(m["seat"], "ore", -3), (m["seat"], "wheat", -2)]

def test_a_development_card_costs_sheep_wheat_and_ore(rec):
    buys = of_type(rec, "buy_development_card")
    assert buys
    for m in buys:
        changes = {(c["card"], c["change"]) for c in rec.tables["cards"] if c["move"] == m["move"]}
        assert changes == {("sheep", -1), ("wheat", -1), ("ore", -1), (m["card"], 1)}

def test_four_turn_rows_per_turn_and_a_final_four(rec):
    turns = rec.tables["turns"]
    assert set(Counter((t["turn"], t["final"]) for t in turns).values()) == {4}
    final = [t for t in turns if t["final"]]
    ps = rec.game.state.player_state
    assert len(final) == 4
    assert all(t["points"] == ps[f"P{t['seat'] - 1}_ACTUAL_VICTORY_POINTS"] for t in final)
    assert max(t["points"] for t in final) >= 10

def test_games_row(rec):
    (g,) = rec.tables["games"]
    assert g["winner_seat"] == rec.game.state.colors.index(rec.game.winning_color()) + 1
    assert g["finished"] and g["rolls"] == len(of_type(rec, "roll"))
    assert board_from_text(g["terrains"], g["numbers"], g["harbors"]) == EXAMPLE_BOARD
    assert [g[f"bot_{s}"] for s in range(1, 5)] == ["F"] * 4
    assert (g["vps_to_win"], g["discard_limit"], g["friendly_robber"]) == (10, 7, False)
```

- [ ] **Step 2: Run the tests and see them fail**

Run: `.venv\Scripts\python -m pytest tests/test_board.py tests/test_recorder.py -v`
Expected: FAIL (ImportError: `board_to_text`, `catan.sim.recorder`)

- [ ] **Step 3: Implement the board text helpers, `hex_of`, the runner hook and `recorder.py`** following the interfaces and rules above.

- [ ] **Step 4: Run the whole test suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass, including the existing `tests/test_runner.py` and `tests/test_translate.py`

- [ ] **Step 5: Commit**

```
git add src/catan/board/board.py src/catan/sim/translate.py src/catan/sim/runner.py src/catan/sim/recorder.py tests/test_board.py tests/test_recorder.py
git commit -m "Phase 3: record every move, card change and turn of a game"
```

---

### Task 2: Store and load batches

**Files:**
- Create: `src/catan/data/__init__.py` (re-exports `load`)
- Create: `src/catan/data/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: the row dicts of Task 1 (`GameRecord.tables`)
- Produces, in `catan.data.store`:
  - `DATA_ROOT = Path(__file__).resolve().parents[3] / "data"`; every function below takes `root: Path | None = None`, defaulting to `DATA_ROOT`
  - `RAW_TABLES = ("games", "moves", "cards", "turns")`, `SUMMARY_TABLES = ("players", "boards", "games")`
  - `DTYPES: dict[str, dict[str, str]]`: the pandas type of every raw column (`"Int64"` for whole numbers that can be missing, `"string"`, `"boolean"`), so every part has the same columns and types
  - `raw_dir(batch, root=None) -> Path`, `processed_dir(batch, root=None) -> Path`
  - `start_batch(batch: str, overwrite: bool = False, root=None) -> None`: refuses a bad name (`ValueError`); if the batch exists, raises `FileExistsError` ("batch X already exists; add --overwrite to replace it") or, with `overwrite`, deletes its raw and processed folders
  - `to_frames(records: list[dict[str, list[dict]]]) -> dict[str, pd.DataFrame]`: joins many games' tables, applying `DTYPES`
  - `save_part(batch: str, part: int, frames: dict[str, pd.DataFrame], root=None) -> None`: writes `raw_dir/<table>/part-{part:05d}.parquet`
  - `load_raw(batch: str, root=None) -> dict[str, pd.DataFrame]`
  - `save_summaries(batch: str, summaries: dict[str, pd.DataFrame], root=None) -> None`
  - `load(batches: str | list[str], table: str, root=None) -> pd.DataFrame`: a summary table if it exists, else the raw table; several batches are stacked in the order given. A missing batch raises `FileNotFoundError` naming the batch and `scripts/sim_batch.py`

- [ ] **Step 1: Write the failing tests** (hand-written rows for 2 tiny games in `tmp_path`; no simulation needed)

```python
def test_parts_load_back_as_one_table_in_order(tmp_path): ...
    # save_part part 0 (game 1) and part 1 (game 2); load(..., "moves") has game 1's rows, then game 2's
def test_summary_tables_win_over_raw_tables_of_the_same_name(tmp_path): ...
    # after save_summaries with a "games" table that has an extra column, load(b, "games") has that column
def test_several_batches_load_together(tmp_path): ...
    # load(["a", "b"], "moves")["batch"].unique().tolist() == ["a", "b"]
def test_a_missing_batch_says_how_to_make_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="sim_batch.py"):
        load("nope", "players", root=tmp_path)
def test_an_existing_batch_is_refused_without_overwrite(tmp_path):
    start_batch("a", root=tmp_path)
    with pytest.raises(FileExistsError, match="--overwrite"):
        start_batch("a", root=tmp_path)
def test_overwrite_removes_the_old_parts(tmp_path): ...
    # start_batch("a", overwrite=True) after saving a part: raw_dir has no part files left
def test_bad_batch_names_are_refused(tmp_path):
    for name in ["../x", "a b", ""]:
        with pytest.raises(ValueError):
            start_batch(name, root=tmp_path)
def test_parts_with_an_all_empty_column_still_load_together(tmp_path): ...
    # part 0: every move has give=None; part 1: one maritime_trade with give="wood"
    # load works and load(...)["give"].dtype == "string"
```

- [ ] **Step 2: Run them and see them fail**

Run: `.venv\Scripts\python -m pytest tests/test_store.py -v`
Expected: FAIL (ModuleNotFoundError: `catan.data`)

- [ ] **Step 3: Implement `store.py` and `__init__.py`** following the interfaces.

- [ ] **Step 4: Run the tests and see them pass**

Run: `.venv\Scripts\python -m pytest tests/test_store.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```
git add src/catan/data tests/test_store.py
git commit -m "Phase 3: save game tables in parts and load them by batch name"
```

---

### Task 3: Summary tables

**Files:**
- Create: `src/catan/data/summaries.py`
- Create: `tests/conftest.py` (the 3-game fixtures, shared with Task 4)
- Test: `tests/test_summaries.py`

**Interfaces:**
- Consumes: `load_raw`/`to_frames` output (Task 2), `board_from_text` (Task 1), `spot` and `resource_pips` from `catan.board.production`
- Produces, in `catan.data.summaries`:
  - `build_summaries(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]` with keys `players`, `boards`, `games`
  - `OLD_PLAYER_COLUMNS`: the column names `player_rows` in `runner.py` produces today

**`players` columns** (one row per player per game; built with pandas group-bys, not a Python loop over moves):

| Column | How |
|---|---|
| batch, game_seed, source, board_id, seat, color, bot | games table; color and bot by seat |
| won | `seat == winner_seat` (false when `winner_seat` is missing) |
| points | final turn row |
| rolls, sevens | per game: roll moves, and roll moves with `die_1 + die_2 == 7` |
| start_corner_1, start_corner_2 | the seat's first two `build_settlement` corners |
| start_pips, pips_wood..pips_ore, start_harbors | from `spot()` of the two corners, exactly as `player_rows` does |
| start_numbers | distinct numbers on the hexes around both corners |
| start_resources | distinct resources across both corners |
| start_hand | the seat's card gains on its 2nd `build_settlement` move, one name per card, in `RESOURCES` order, comma-joined |
| settlements, cities, roads, road_length, longest_road, largest_army, knights_played | final turn row |
| dev_bought, monopoly_played, year_of_plenty_played, road_building_played | count of the seat's moves of that type |
| vp_cards | sum of the seat's `victory_point` card changes |
| turn_third_settlement, turn_first_city, turn_first_dev | turn of the seat's 3rd `build_settlement`, 1st `build_city`, 1st `buy_development_card`; empty if none |
| turn_5_points, turn_7_points, turn_10_points | first turn row (in turn order, the final row included) with points at least that; empty if never |
| dice_\<r\> | sum of the seat's positive changes of resource r on `roll` moves |
| bank_got_\<r\>, bank_gave_\<r\> | the seat's positive / negative (as a positive number) changes of r on `maritime_trade` moves |
| stolen, robbed | cards gained by the mover / lost by the victim on `move_robber` moves |
| discarded | cards lost on `discard_resource` moves |
| monopoly_got | resource cards gained on the seat's `play_monopoly` moves |
| trades_4to1, trades_3to1, trades_2to1 | the seat's `maritime_trade` moves by `give_count` |

**`boards`:** one row per `board_id`: board_id, terrains, numbers, harbors, `pips_<r>` (from `resource_pips`), `scarcest` (resources with the fewest pips, comma-joined in `RESOURCES` order), `desert` (hex number).
**`games`:** the raw games table plus `sevens` and `winner_bot` (empty if no winner).

- [ ] **Step 1: Write the failing tests.** `tests/conftest.py` has 3 session-scope fixtures:
  - `records`: a list of `(rec, board, seed, board_id)` for 3 games with `["F"]*4`: `EXAMPLE_BOARD` seed 1 ("example"), `COLONIST_BOARDS["board1"]` seed 2 ("colonist:board1"), `generate_board(5)` seed 1_000_005 ("gen:5")
  - `raw = to_frames([rec.tables for rec, *_ in records])`
  - `s = build_summaries(raw)`

```python
def test_old_columns_match_the_phase_2_player_rows(records, s):
    for rec, board, seed, board_id in records:
        old = pd.DataFrame(player_rows(rec.game, board, ["F"]*4, seed, board_id)).sort_values("seat")
        new = s["players"].query("game_seed == @seed").sort_values("seat")[OLD_PLAYER_COLUMNS]
        pd.testing.assert_frame_equal(old.reset_index(drop=True), new.reset_index(drop=True), check_dtype=False)

def test_one_row_per_player_per_game(s):
    assert s["players"].groupby("game_seed")["seat"].apply(sorted).tolist() == [[1, 2, 3, 4]] * 3

def test_end_of_game_columns_match_the_game_state(records, s):
    # for every seat: settlements == 5 - SETTLEMENTS_AVAILABLE, cities == 4 - CITIES_AVAILABLE,
    # roads == 15 - ROADS_AVAILABLE, knights_played == PLAYED_KNIGHT, longest_road == HAS_ROAD

def test_start_hand_is_one_card_per_hex_around_the_second_settlement(records, s):
    # sorted(start_hand.split(",")) == sorted(t for t, _ in spot(board, start_corner_2).tiles if t != "desert")

def test_timing_columns(raw, s):
    # turn_first_city == the seat's first build_city turn in raw["moves"]
    # the winner's turn_10_points == its final turn; everyone else's is empty
    # turn_5_points <= turn_7_points <= turn_10_points wherever present

def test_never_happened_is_empty_not_zero(s):
    no_city = s["players"][s["players"]["cities"] == 0]
    assert len(no_city) > 0 and no_city["turn_first_city"].isna().all()

def test_bank_trade_columns_add_up(raw, s):
    # per seat: bank_gave_r == sum(give_count where give == r); bank_got_r == count(get == r);
    # trades_4to1 + trades_3to1 + trades_2to1 == number of maritime_trade moves

def test_boards(s):
    b = s["boards"]
    assert len(b) == 3
    assert (b[[f"pips_{r}" for r in RESOURCES]].sum(axis=1) == 58).all()
    row = b.query("board_id == 'example'").iloc[0]
    pips = resource_pips(EXAMPLE_BOARD)
    assert row["scarcest"].split(",") == [r for r in RESOURCES if pips[r] == min(pips.values())]

def test_games_summary(raw, s):
    # sevens == roll moves with die_1 + die_2 == 7; winner_bot == "F"

def test_an_unfinished_game_has_no_winner(raw):
    raw2 = {k: v.copy() for k, v in raw.items()}
    raw2["games"]["finished"] = False
    raw2["games"]["winner_seat"] = pd.NA
    s2 = build_summaries(raw2)
    assert not s2["players"]["won"].any() and s2["games"]["winner_bot"].isna().all()
```

- [ ] **Step 2: Run them and see them fail**

Run: `.venv\Scripts\python -m pytest tests/test_summaries.py -v`
Expected: FAIL (ModuleNotFoundError: `catan.data.summaries`)

- [ ] **Step 3: Implement `summaries.py`.**

- [ ] **Step 4: Run the tests and see them pass**

Run: `.venv\Scripts\python -m pytest tests/test_summaries.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```
git add src/catan/data/summaries.py tests/conftest.py tests/test_summaries.py
git commit -m "Phase 3: build player, board and game summaries from the move records"
```

---

### Task 4: Checks that the tables agree with the games

**Files:**
- Create: `src/catan/data/checks.py`
- Test: `tests/test_checks.py`

**Interfaces:**
- Consumes: raw frames (Task 2) and summaries (Task 3)
- Produces, in `catan.data.checks`:
  - `find_problems(raw: dict[str, pd.DataFrame], summaries: dict[str, pd.DataFrame]) -> list[str]`. Each problem starts with `"{batch} game {game_seed}: "` and contains the check's keyword (in bold below).
  - `check_or_raise(raw, summaries) -> None`: raises `ValueError` listing the first 20 problems and the total count

**The checks** (vectorized with pandas; all of them together must run in under a minute on 4,000 games):
1. **players**: 4 rows per game, seats 1 to 4
2. **winner**: a finished game has exactly one `won` row with at least 10 points, and everyone else has under 10; an unfinished game has no `won` row
3. **hand**: per player, the summed resource changes equal the final turn row's `cards_in_hand`, and the summed development card changes equal `dev_cards_in_hand`
4. **negative**: no player's running count of any card ever drops below 0
5. **bank**: the running total of a resource across the 4 players never goes above 19
6. **pieces**: final settlements at most 5, cities at most 4, roads at most 15
7. **points**: settlements + 2 × cities + 2 × longest_road + 2 × largest_army + vp_cards == points (final turn row)
8. **buildings**: per seat, final settlements == `build_settlement` moves − `build_city` moves, cities == `build_city` moves, roads == `build_road` moves
9. **move**: the card changes match what the move does:
   - `roll` totaling 7, `end_turn`: no changes. Other `roll`: gains only, resources only
   - `build_settlement`: in setup, gains only (none on a seat's first); in play, the mover −1 each of wood, brick, sheep, wheat, nothing else
   - `build_city`: the mover −3 ore, −2 wheat, nothing else
   - `build_road`: nothing (setup, Road Building) or the mover −1 wood, −1 brick
   - `buy_development_card`: the mover −1 sheep, −1 wheat, −1 ore, +1 of `card`
   - `maritime_trade`: the mover −`give_count` of `give`, +1 of `get`
   - `discard_resource`: the mover −1 of `card`
   - `move_robber`: if `card` is set, the victim −1 and the mover +1 of it; otherwise nothing
   - `play_knight_card`, `play_road_building`: the mover −1 of that card
   - `play_year_of_plenty`: the mover −1 year_of_plenty, + the cards in `card`
   - `play_monopoly`: the mover −1 monopoly and +k of `card`; the others lose exactly k of `card` between them

- [ ] **Step 1: Write the failing tests.** Use the `raw` and `s` fixtures from `tests/conftest.py` (Task 3). Each corruption test copies the frames, makes one change, and expects a problem containing the keyword.

```python
def test_clean_games_have_no_problems(raw, s):
    assert find_problems(raw, s) == []

@pytest.mark.parametrize("keyword, corrupt", CORRUPTIONS)
def test_each_check_catches_its_problem(raw, s, keyword, corrupt):
    raw2, s2 = {k: v.copy() for k, v in raw.items()}, {k: v.copy() for k, v in s.items()}
    corrupt(raw2, s2)
    assert any(keyword in p for p in find_problems(raw2, s2))
```
`CORRUPTIONS` is a list of `(keyword, function)` pairs, one small named function each:

| Keyword | The change |
|---|---|
| players | drop one row from `players` |
| winner | set `won` to true on a second player of the same game |
| hand | drop the last row of `cards` |
| negative | add a −1 wheat row for a seat that has no wheat, on its first setup move |
| bank | add a +19 ore row for one seat on a late `roll` move |
| pieces | set `settlements` to 6 on a final turn row |
| points | add 1 to `points` on a final turn row |
| buildings | add a `build_city` move row with no card changes for a seat |
| move | add a +1 ore row for the mover on a `build_city` move |

```python
def test_an_unfinished_game_is_not_a_problem(raw):
    # copy raw; in games set finished False and winner_seat NA; set every final turn row's points
    # to min(points, 9); s2 = build_summaries(raw2)
    assert not any("winner" in p for p in find_problems(raw2, s2))
```

- [ ] **Step 2: Run them and see them fail**

Run: `.venv\Scripts\python -m pytest tests/test_checks.py -v`
Expected: FAIL (ModuleNotFoundError: `catan.data.checks`)

- [ ] **Step 3: Implement `checks.py`.**

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

- [ ] **Step 5: Commit**

```
git add src/catan/data/checks.py tests/test_checks.py
git commit -m "Phase 3: checks that the card counts, points and pieces add up"
```

---

### Task 5: The two commands

**Files:**
- Create: `src/catan/data/build.py`
- Modify: `scripts/sim_batch.py` (rewrite `main` and `one_game`; keep `GAME_SEED_OFFSET`)
- Create: `scripts/build_tables.py`
- Modify: `scripts/sim_vs_real.py` (accepts a batch name)
- Test: `tests/test_scripts.py`

**Interfaces:**
- Consumes: `record_game` (Task 1), `start_batch`, `to_frames`, `save_part`, `load_raw`, `save_summaries` (Task 2), `build_summaries` (Task 3), `check_or_raise` (Task 4)
- Produces, in `catan.data.build`: `build_batch(batch: str, root: Path | None = None) -> dict[str, pd.DataFrame]`: load_raw → build_summaries → check_or_raise → save_summaries; returns the summaries
- `scripts/sim_batch.py batch first count bot bot bot bot [--workers N] [--part-size 250] [--overwrite] [--root PATH]`. Defaults: workers = all cores, root = `DATA_ROOT`. Game n: `record_game(generate_board(n), bots, GAME_SEED_OFFSET + n, f"gen:{n}", batch).tables`. Uses `Pool.imap` (in order, chunksize 4); saves a part every `part_size` games and at the end; prints progress every 500 games; then `build_batch`; prints the row counts and the total time
- `scripts/build_tables.py batch [--root PATH]`: `build_batch`, then prints the row counts and the time
- `scripts/sim_vs_real.py`: an argument ending in `.parquet` is read as before; anything else is `load(arg, "players")`. Update its docstring example to `scripts/sim_vs_real.py F_0_4000`

- [ ] **Step 1: Write the failing test** (runs the real scripts in a subprocess with `PYTHONHASHSEED=0` and `sys.executable`)

```python
def test_sim_batch_then_build_tables(tmp_path):
    run = lambda *args: subprocess.run([sys.executable, *args], capture_output=True, text=True,
                                       env={**os.environ, "PYTHONHASHSEED": "0"})
    r = run("scripts/sim_batch.py", "t", "0", "6", "F", "F", "F", "F",
            "--workers", "2", "--part-size", "4", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert len(list((tmp_path / "raw" / "sim" / "t" / "moves").glob("part-*.parquet"))) == 2
    assert len(load("t", "players", root=tmp_path)) == 24
    again = run("scripts/sim_batch.py", "t", "0", "6", "F", "F", "F", "F", "--root", str(tmp_path))
    assert again.returncode != 0 and "already exists" in again.stderr
    rebuilt = run("scripts/build_tables.py", "t", "--root", str(tmp_path))
    assert rebuilt.returncode == 0, rebuilt.stderr
```

- [ ] **Step 2: Run it and see it fail**

Run: `.venv\Scripts\python -m pytest tests/test_scripts.py -v`
Expected: FAIL (the old `sim_batch.py` takes an output file, not a batch name)

- [ ] **Step 3: Implement `build.py` and the three scripts.** Keep each script's docstring in the existing style: what it backs, how to run it, what game n means.

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

- [ ] **Step 5: Commit**

```
git add src/catan/data/build.py scripts/sim_batch.py scripts/build_tables.py scripts/sim_vs_real.py tests/test_scripts.py
git commit -m "Phase 3: one command plays a batch and builds its tables; one rebuilds them"
```

---

### Task 6: Make the two batches and prove nothing changed

No new code unless a check fails. If one does, stop and debug it (superpowers:systematic-debugging) before going on.

- [ ] **Step 1: Play Phase 2's 4,000 games again** (run in the background; about 5 to 10 minutes)

Run: `.venv\Scripts\python scripts/sim_batch.py F_0_4000 0 4000 F F F F`
Expected: finishes with the row counts, no check problems

- [ ] **Step 2: Compare with Phase 2's numbers**

Run: `.venv\Scripts\python scripts/sim_vs_real.py F_0_4000`
Expected, exactly as in `docs/FINDINGS.md` (2026-12-08): seats 26.2%, 25.5%, 24.7%, 23.6%; rolls mean 84.3, median 83; 7s 16.7% of 337193 rolls; winners 20.2 starting pips vs 20.0. The total of 337,193 rolls is the sharpest test: any changed game would almost surely change it.

- [ ] **Step 3: Measure speed and size**

Run: `.venv\Scripts\python -c "import time; from catan.data import load; t=time.perf_counter(); p=load('F_0_4000','players'); m=load('F_0_4000','moves'); print(len(p), len(m), round(time.perf_counter()-t,2))"`
Expected: 16000 players, about 1.6 million moves, well under 2 seconds.
Run: `.venv\Scripts\python scripts/build_tables.py F_0_4000`
Expected: under a minute. Also note the batch's size on disk.

- [ ] **Step 4: Play 100 games with one AlphaBeta bot** (background; a few minutes)

Run: `.venv\Scripts\python scripts/sim_batch.py AB_F_0_100 0 100 AB F F F`
Expected: finishes with no check problems; `load("AB_F_0_100", "players")["bot"].value_counts()` shows 100 AB and 300 F

- [ ] **Step 5: Write down the numbers** (load times, build time, size, the reproduction result) for Task 7. Nothing to commit: data is never committed.

---

### Task 7: Docs, roadmap and learning log

**Files:**
- Modify: `docs/DATA_SCHEMA.md` (new section "Simulated games: the Phase 3 tables": every raw and summary table and column, the turn-number rule, where files live, how to load)
- Modify: `docs/SIMULATION.md` (section 1 "Saved games"; section 3 adds `build_tables.py` and the new `sim_batch.py` arguments)
- Modify: `docs/DECISIONS.md` (2026-12-10: approach B (Eyal), raw and processed folders, seats not colors, card bookkeeping by hand changes, Phase 2 closed by Eyal with the translator hand check optional because the code checked it corner by corner on 1,006 boards)
- Modify: `docs/FINDINGS.md` (the reproduction check in the template format: question, data, method, answer, sample size)
- Modify: `ROADMAP.md` (Phase 2 done; Phase 3 boxes ticked with dates; current status; next action: Phase 4, the trading layer and Gate 2)
- Modify: `docs/LEARNING_LOG.md` (newest first: a log of events vs a summary; bookkeeping that must balance as a check; replaying old results as a test; Parquet parts)
- Modify: `README.md` (the two commands under "Everyday commands")

- [ ] **Step 1: Update the docs above** with Task 6's measured numbers. Plain English, no em dashes.

- [ ] **Step 2: Run the whole suite one last time**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

- [ ] **Step 3: Commit**

```
git add docs ROADMAP.md README.md
git commit -m "Phase 3 done: game tables built and checked; docs, roadmap and learning log"
```
