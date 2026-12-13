# Phase 3: game tables (design)

**Date:** 2026-12-10. **Status:** draft for Eyal's approval.
**Approach chosen by Eyal (2026-12-10):** B, keep every move, and build the summaries from it.

---

## 1. Why

Phase 4 (the Lab) and Phase 5 (the Strategizer) will ask many questions of simulated games. Some examples:
- Do wood-brick openings reach 7 points as fast as ore-wheat ones?
- When did the winners build their first city?
- Which resources did winners get from harbors and the bank instead of the dice?

Today a saved game keeps one row per player: seat, starting spots, starting pips, final points and who won. It keeps nothing about what happened during the game, so none of those questions can be answered without playing the games again.

Phase 3 records each game once, in full, as plain tables on disk. After that, a question is a lookup, never a replay. That matters most for AlphaBeta games, which take about 30 times longer to play than F games.

**Done when (from `ROADMAP.md`):** one command builds the tables, and loading them takes seconds, not minutes.

## 2. Goals, non-goals, anti-goals

**Goals**
- Every simulated game is recorded move by move, together with where every card came from and went, and a snapshot of each player at the end of every turn.
- Summary tables (one row per player, per game, per board) are built from that record by one function. They can be rebuilt in seconds whenever a new column is needed.
- One command plays a batch and builds everything. A second command rebuilds only the summaries.
- Checks prove the tables agree with the games: the card count balances, there is one winner per finished game, and the points add up.
- Recording changes nothing about the games: the same seeds still give Phase 2's results exactly.

**Non-goals (not in Phase 3)**
- No new Lab answers. Phase 3 only makes the tables; Phase 4 asks the questions.
- No trading layer (Phase 4).
- No app page for browsing games.
- No database: Parquet files only.
- No resuming a batch that was interrupted: rerun it.
- The 50 Kaggle games are not loaded into the new tables (see section 7).

**Anti-goals (failures even if it "works")**
- Recording that changes the games. If Phase 2's numbers no longer reproduce, every earlier finding is in doubt.
- Tables that quietly disagree with the game, for example cards that appear from nowhere.
- A format only Claude can read. Column names are plain English, and every column is described in `docs/DATA_SCHEMA.md`.

## 3. Constraints

- Python 3.12, pandas, pyarrow, Parquet (the project's stack).
- Game data is never committed. It lives under `data/`, which is in `.gitignore`.
- Games must replay exactly from their seed (`PYTHONHASHSEED=0`, our own dice). Recording may only *read* the game's state; it must never draw a random number or change anything.
- Catanatron is imported, never copied.
- Rules come from `docs/RULES.md`; the settings stay the same as in Phase 2.
- Corners, roads and hexes use our own numbering (`src/catan/board/grid.py`), translated from Catanatron's with the existing maps in `src/catan/sim/translate.py`.

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| A | A bigger summary per player (about 40 numbers each) | Small and simple, but every new question needs a new column and a replay of every game: minutes with F, hours with AlphaBeta |
| **B** | **Every move, plus summaries built from it (chosen)** | A new question is a new lookup, never a replay. A little more code up front; about 4 million move rows per 10,000 games, a few tens of MB |
| C | A snapshot of each player at the end of every turn | Good for "how fast" questions, but loses who traded what and the order of moves inside a turn |

**Eyal picked B** (2026-12-10). B also keeps C's turn snapshots as one of its tables. Some things can't be worked out from the moves alone without re-implementing the rules, for example who holds Longest Road after a road is cut. The snapshot captures those exactly.

## 5. The design

### 5.1 Recording during the game

The runner (`src/catan/sim/runner.py`) already plays each game with its own loop. Recording is added to that loop:
- **Before and after every move**, it reads each player's 5 resource counts and 5 development card counts. Every change becomes one row in the card table.
- **After every move**, the move itself becomes one row in the move table.
- **At the end of every turn, and once when the game ends**, each of the 4 players gets one row in the turn table.

Recording only reads `game.state`. It never touches a random stream, so the game is the same move for move.

One game is about 400 moves and about 100 turns. With F bots it takes about 0.9 seconds; recording should add little to that.

### 5.2 Raw tables (one batch, `data/raw/sim/<batch>/`)

A batch is one run of `sim_batch.py`: the same bots and a range of game numbers. Every table carries `batch` and `game_seed` (together they name one game) and `source` ("sim"). Players are named by **seat** (1 to 4, in placement order), not color.

**`games`**: one row per game
- `board_id`; the board itself as text (19 terrains, 19 numbers, 9 harbor types), so any board can be rebuilt, even one that didn't come from the generator
- the 4 bots by seat, and the colors by seat
- `winner_seat` (empty if nobody won), `finished` (false if Catanatron's 1,000-turn limit hit first), `turns`, `rolls`
- versions: Catanatron's commit, our own git commit, and the rules settings (10 points, discard above 7, no friendly robber)

**`moves`**: one row per move, in order
- `move` (0, 1, 2 ...), `turn` (counts each player's turn, as Catanatron does), `phase` ("setup" or "play"), `seat` (who moved, which on a 7 can be someone discarding out of turn), `type` (e.g. "roll", "build_city", "maritime_trade")
- details, filled in when they apply: `corner` and `road` (our numbering), `hex` (where the robber went), `victim_seat`, `card` (the card stolen, discarded, bought, or named for Monopoly), `die_1`, `die_2`, and for bank and harbor trades `give`, `give_count` and `get`

**`cards`**: one row per change to one player's hand
- `move` (which move caused it; join with `moves` to see why), `seat`, `card` (wood, brick, sheep, wheat, ore, or a development card: knight, victory_point, monopoly, year_of_plenty, road_building), `change` (+2, -1 ...)
- This is the game's bookkeeping. Cards from the dice are the changes on "roll" moves. A city shows -3 ore and -2 wheat on its "build_city" move. Buying a development card shows -1 ore, -1 wheat, -1 sheep and +1 of the card.

**`turns`**: one row per player at the end of each turn, plus a final row when the game ends
- `turn`, `seat`, `points` (including hidden victory point cards), `visible_points`, `settlements`, `cities`, `roads`, `road_length`, `longest_road` and `largest_army` (true if this player holds it), `knights_played`, `cards_in_hand`, `dev_cards_in_hand`

### 5.3 Summary tables (`data/processed/<batch>/`)

These are built only from the raw tables, by one function in `src/catan/data/`.

**`players`**: one row per player per game
- Every column the runner's player rows have today, with the same names, so `scripts/sim_vs_real.py` and anything else that reads them keeps working: seat, color, bot, won, points, rolls, sevens, the starting corners, starting pips by resource, and starting harbors
- **Opening:** `start_numbers` (how many different numbers the two settlements touch), `start_resources` (how many different resources), `start_hand` (the cards from the second settlement)
- **End of game:** `settlements`, `cities`, `roads`, `road_length`, `longest_road`, `largest_army`, `dev_bought`, `knights_played`, `vp_cards`, `monopoly_played`, `year_of_plenty_played`, `road_building_played`
- **Timing** (a turn number, empty if it never happened): `turn_third_settlement`, `turn_first_city`, `turn_first_dev` (the turn of that move), and `turn_5_points`, `turn_7_points`, `turn_10_points` (the first turn that ends with at least that many points, counting hidden victory point cards)
- **Where cards came from and went** (one column per resource): `dice_<resource>` (from the dice), `bank_got_<resource>` and `bank_gave_<resource>` (bank and harbor trades), plus totals `stolen` (cards you stole), `robbed` (cards stolen from you), `discarded`, `monopoly_got`, and the trade counts `trades_4to1`, `trades_3to1`, `trades_2to1`

**`boards`**: one row per board
- `board_id`, pips per resource, the scarcest resource (fewest pips; all of them if tied), the desert hex, and the harbor types

**`games`**: the raw games table, plus `sevens` and the winner's bot

### 5.4 Commands

- **Play and build:** `scripts/sim_batch.py <batch> <first game> <count> <4 bots>`. It plays the games in parallel, saves the raw tables in parts (so a large batch never has to fit in memory), then builds the summaries and runs the checks. Game n stays fixed by n, exactly as in Phase 2: board `generate_board(n)`, game seed 1,000,000 + n.
- **Rebuild the summaries only:** `scripts/build_tables.py <batch>`, which takes seconds. Used whenever a summary column is added.
- **In code:** `from catan.data import load`, then `load("F_0_4000", "players")` returns the table. It can also load several batches at once.

### 5.5 Checks

**Recording changes nothing.**
- A test plays a few seeds and compares the old player rows with the new `players` table: they must be identical.
- Then games 0 to 3,999 with 4 F bots (Phase 2's batch) are played again and must reproduce Phase 2's numbers exactly: seats won 26.2, 25.5, 24.7 and 23.6%; 84.3 rolls per game on average; 7s on 16.7% of 337,193 rolls.

**Sanity checks** (run at the end of every build; a failure stops it and names the game):
- 4 players per game, in seats 1 to 4
- exactly one winner per finished game, with 10 or more points; no winner in an unfinished game
- **the card count balances:** for each player, all their card changes added up equal the cards in their hand at the end
- no resource ever goes past the bank's 19 cards in total across players
- buildings stay within the pieces: at most 5 settlements, 4 cities and 15 roads
- points add up: settlements + 2 × cities + 2 for Longest Road + 2 for Largest Army + victory point cards = final points
- settlements on the board = settlements built − cities built

**Speed:** loading the `players` table of a 10,000-game batch takes under 2 seconds, and rebuilding all the summaries takes under a minute.

### 5.6 What gets generated in Phase 3

- **`F_0_4000`:** Phase 2's 4,000 games again (4 F bots). This is also the check that recording changes nothing. About 5 to 10 minutes on this computer (12 cores).
- **`AB_F_0_100`:** 100 games with one AlphaBeta bot and three F bots, to show the tables work for any bot. A few minutes.

Bigger batches come in Phase 4, sized to each experiment's needs (about 1,250 games per option to see a 5-point difference).

### 5.7 Docs to update

- `docs/DATA_SCHEMA.md`: a new section listing every table and column
- `docs/SIMULATION.md`: where games are saved
- `docs/DECISIONS.md`: approach B, and where the files go
- `docs/FINDINGS.md`: the reproduction check
- `ROADMAP.md`: Phase 2 closed (the hand check noted as optional), Phase 3 progress
- `docs/LEARNING_LOG.md`

## 6. Calls Claude made (for Eyal to check)

1. **Four raw tables:** games, moves, cards, turns. The turn snapshots are included because some facts can't be worked out from the moves alone without re-implementing the rules, for example who holds Longest Road.
2. **Track every card through hand changes:** read every hand before and after each move. This is exact, covers every source (dice, robber, harbors, Monopoly, discards) the same way, and makes the "card count balances" check possible.
3. **Seats, not colors,** name the players in every table.
4. **Files:** move records under `data/raw/sim/`, summaries under `data/processed/`, as `CLAUDE.md` says for raw and processed data. Phase 2 used `data/sim/`; that folder isn't on this computer anyway.
5. **Existing column names are kept** in `players`, so the Phase 2 scripts keep working.
6. **Phase 3 generates only two batches:** Phase 2's 4,000 games and 100 AlphaBeta games.
7. **The 50 Kaggle games stay in their own table** (section 7).
8. **Gate 1's script is not changed.** It already answered its question, and it can move onto the recorder later if a rerun is ever needed.

## 7. Real games

Every table has a `source` column. The 50 Kaggle games don't fit these tables: they have no board, no corner positions and no moves, only totals per player. They stay in their own small table (`scripts/catanstats50.py`). If real games with full move histories become available later (for example Eyal's own Colonist games), they get loaded into the same raw tables with `source` set to "real".

## 8. Left to the builder

- Column types, how many games go in each part file, and function names
- How Catanatron counts setup turns (to check, then document)
- Exposing the translator's hex map publicly (today only the private `_hex_of` exists)
- What happens if a batch name already exists (suggestion: refuse unless told to overwrite)
