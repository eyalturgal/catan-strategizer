# Roadmap and Progress

This file is the source of truth for where the project stands. Update it at the end of every work session.

---

## Current status

- **Current phase:** Phase 2 (Simulation engine, checked against real games). Phase 1 is done (2026-11-30): 75 tests, and Eyal's hand check matched the app
- **Next action:** Claude: finish the strategy and trading research (paused 2026-11-30 for Eyal's usage limit: 1 of 5 parts saved in `research_notes/Catan strategies and trading/openings_and_data.md`; the other 4 parts, core strategies, ports/dev cards/robber, human trading, AI and ML trading, finished researching but were stopped before writing their notes. In the same conversation, ask them to write their notes; in a new one, rerun those 4 parts). Then write the combined report and the two knowledge docs; then install Catanatron, measure its bots (speed and strength), and show Eyal the plan for the rest of Phase 2. Eyal, whenever he plays: check his dice setting (random or balanced); keep saving board screenshots
- **How the tool judges a board** (Eyal, 2026-11-30): adaptive simulation, not fixed rules. See `docs/DECISIONS.md`
- **Blocked on:** nothing. No big human dataset exists that we can get (see `docs/DATA_SOURCES.md`); a 50-game set is analyzed
- **Last updated:** 2026-11-30

### Done so far
- [x] Project idea written up in PROJECT_BRIEF.md and CLAUDE.md
- [x] Brief reviewed. Found: the dataset link is dead, Catanatron should come from GitHub, a similar tool exists (Catan Trainer)
- [x] Decisions made: study mode first, classic Colonist settings, board model before data (see `docs/DECISIONS.md`)
- [x] Project folder, docs, Python environment, first test, first commit
- [x] Project on GitHub: https://github.com/eyalturgal/catan-strategizer (public). Eyal created the repo and signed this computer in to GitHub
- [x] Phase 1 steps 1 and 2: the board's shape, and what each spot produces (46 tests)
- [x] Board setup researched; first finding logged: the official spiral explains Eyal's red-number pattern (2026-11-29)
- [x] Confirmed on Eyal's 4 Colonist screenshots; first real-data findings from 50 games (2026-11-29)
- [x] Data strategy decided: simulation-first with Catanatron, real games for checking (2026-11-29)
- [x] Phase 1 step 3: harbors and the distance rule (58 tests)
- [x] Rules researched with sources (`docs/RULES.md`); Phase 1 step 4: random Colonist boards (69 tests) (2026-11-30)
- [x] Phase 1 step 5: the board view in the app; 5th screenshot board confirmed (74 tests) (2026-11-30)
- [x] **Phase 1 complete:** Eyal's hand check matched the app (2026-11-30)

---

## Phases

Each phase ends with something working and visible. Don't start the next phase until the current one's "done when" is true. Exception: the background search for human game data can run anytime, because it's mostly waiting on other people.

### Phase 0: Setup and foundations
- [x] Project folder next to the stock project: `AI Journey\Claude Code\catan-strategizer`
- [x] CLAUDE.md, PROJECT_BRIEF.md, ROADMAP.md, README.md
- [x] Docs: DATA_SCHEMA, FINDINGS, LEARNING_LOG, DECISIONS
- [x] Stack confirmed: Python 3.12, venv + pip, pandas, Parquet, pytest, Streamlit
- [x] Python environment set up, first test passes (dice odds)
- [x] Hello page opens in the browser (command in the README)
- [x] Git set up with a first commit
- [x] GitHub repo created by Eyal, first push done (2026-11-25)
- [x] Check Colonist's rules on outside tools in ranked games (result in `docs/DECISIONS.md`)

**Eyal's steps to create the GitHub repo:**
1. On github.com, click the **+** at the top right, then **New repository**.
2. Name it `catan-strategizer`. Choose **Public**.
3. Leave everything else empty: no README, no .gitignore, no license (the project already has its own files, and GitHub's would clash).
4. Click **Create repository** and tell Claude it's done.

**Done when:** the project is on GitHub, `pytest` passes, and the hello page opens in the browser.

### Phase 1: Board model and probability (no data needed)
- [x] Dice odds by counting all 36 rolls (started in Phase 0 as the first test)
- [x] Hex grid in code: 19 hexes, 54 corners, 72 edges, and which ones touch (`src/catan/board/grid.py`)
- [x] Tests: counts, each corner touches 1 to 3 hexes, adjacency works both ways (15 tests in `tests/test_grid.py`)
- [x] Distance rule: which corners are still open after settlements are placed (`src/catan/board/placement.py`)
- [x] Harbors: the 9 fixed spots, the 18 corners that use them, harbor types per board (`src/catan/board/harbors.py`; spacing 3, 3, 4 checked in tests)
- [x] What's on the board: a terrain and number on each hex, with checks that it's a real classic board (`src/catan/board/board.py`)
- [x] Production per corner: pips and resources, total 58 pips on a standard board (`src/catan/board/production.py`, checked by hand on an example board)
- [x] Board scarcity: pips per resource on a given board
- [x] Research the official setup rules (`docs/BOARD_SETUP.md`): terrain random, harbors on fixed spots with shuffled types, numbers by the A to R spiral
- [x] Check Colonist against the research: 4 of 4 screenshots match the official spiral exactly; harbors on the 9 standard spots (`docs/FINDINGS.md`)
- [x] Random board generator, the official way (`src/catan/board/generate.py`): terrain shuffled, harbor types shuffled, numbers by the spiral from a random corner and direction. Fully random numbers (reds not touching) as a setting. Repeatable by seed. Reproduces Eyal's 4 screenshot boards; can tell whether a typed-in board is a real Colonist board
- [x] Rules reference with sources (`docs/RULES.md`): official rules for the simulation, Colonist's settings, random vs balanced dice
- [x] Board view in the app (`app/main.py`, `app/board_svg.py`): random Colonist boards by seed, the example board and Eyal's screenshot boards; production dots sized by pips, best spots ringed, hover details; best spots, scarcity and all-54-spots tables; the dice odds
- [x] Eyal's hand check: 3 spots added up by hand match the app (2026-11-30)

**Phase 1 done: 2026-11-30.**

**Done when:** tests confirm 54 corners, 72 edges and correct adjacency; Eyal can open a random board in the app and the production numbers match what he counts himself.

### Phase 2: Simulation engine, checked against real games
Strategy decided 2026-11-29: simulation-first with Catanatron, real games for checking (`docs/DECISIONS.md`).
- [x] Decide the data strategy (Eyal, 2026-11-29)
- [x] List every data source (`docs/DATA_SOURCES.md`) and analyze the 50 real games (`docs/FINDINGS.md`)
- [x] Decide our project's license: MIT, compatible with Catanatron's GPL-3.0 (Eyal, 2026-11-30)
- [ ] Install Catanatron from GitHub, run a first batch of bot games, and measure each bot's speed and strength (the strongest bots may be too slow for thousands of games)
- [ ] Find out what its bots can and can't do (for example, trading between players) and write it down
- [ ] Translator between our board and Catanatron's map, checked hex by hex on the example board and the 4 Colonist boards
- [ ] Generate a first set of bot games on Colonist-style boards (saved under `data/`, never committed)
- [ ] Check the bots against reality: seat win rates, game length, dice, starting pips vs winning, compared with the 50 real games
- [ ] First Lab question from simulation: win rate by seat, with sample size and range (compare with the 50 games and the 24.9% to 25.2% claim)
- [ ] In the background: keep looking for human game data. Claude drafts the question about the missing 43,947 games; Eyal posts it. The ~50K-game site link is still pending

**Done when:** we can simulate thousands of games on any board, the translator is verified, what bots can't tell us is written down, and the seat question is answered from simulation.

### Phase 3: Data layer
- [ ] Store every simulated game once as Parquet tables: board features, seat, opening spots, what each player built, who won. Same tables for any real data found later
- [ ] Sanity checks: one winner per game, 4 players per game, totals that add up

**Done when:** one command builds the tables, and loading them takes seconds, not minutes.

### Phase 4: Strategy Library and Lab
- [ ] Strategy writing collected with sources (research started 2026-11-30): used to name patterns and pick features, never as rules
- [ ] Archetypes defined from what players actually did (bot games first, checked against the 50 real games)
- [ ] Lab experiments with fixed-strategy bots, one general question at a time (is a 2:1 port worth it? does OWS win more when ore is scarce?)
- [ ] First 5 Lab questions answered, each with sample size and uncertainty
- [ ] Compare our numbers with Catan Trainer's published stats

**Done when:** the Strategy Library has archetypes with evidence, and 5 Lab results are logged in `docs/FINDINGS.md`.

### Phase 5: Board Analyzer and Opening Strategizer (v1)
- [ ] Board entry in the app for study mode: click a hex, pick its resource and number
- [ ] Board Analyzer: what's scarce, what's strong, which ports matter, similar boards in the data
- [ ] For your seat, list the openings actually available at each pick, given what adaptive opponents take before you in the 1-2-3-4-4-3-2-1 draft
- [ ] Judge each opening by simulating the rest of the draft and the whole game many times with adaptive bots (Monte Carlo), with sample sizes and ranges
- [ ] Read the plan from the winning games: early, mid and late goals, the win condition (cities, Longest Road, Largest Army), which resources must come from trades or harbors and how scarce they are on this board
- [ ] Check the recommendation holds when trading is easy vs hard, and against different opponent styles (opponent drafting checked against the 50 real games and Catan Trainer's stats)
- [ ] Ranked settlement pairs with their plan, each part explained with evidence, named after the closest known strategy

**Done when:** Eyal enters a board and seat and gets a ranked settlement pair and a plan, each part explained with evidence and its sample size.

### v1 test: real use
- [ ] Used in at least 3 real games (study mode: before or after the game)
- [ ] Eyal understood why it recommended what it did

**Target:** late December 2026.

---

## Open questions
- **Board entry during a live game:** fast manual entry or reading a screenshot? Decide after v1 study mode works.
- **Eyal's Colonist settings:** random or balanced dice? Friendly robber? Simulations should match how he plays.
- **Catanatron's GPL license:** what it means for our project's license (decide before installing, Phase 2).

## Later (not v1)
Live board entry, web version for the personal site, win probability model (machine learning), re-planner, post-game review, live tracker (casual and private games only), 3-player.
