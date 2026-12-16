# Roadmap and Progress

This file is the source of truth for where the project stands. Update it at the end of every work session.

---

## Current status

- **Current phase:** Phase 5 (Board Analyzer and Opening Strategizer), started 2026-12-16. **Strategizer v1 built, reviewed and on GitHub the same day:** click a board in, pick a seat, mark the draft, get 3 routes in about 3 seconds; trust checks passed; 353 tests. Phase 4 (Strategy Library and Lab) closed 2026-12-16 (Eyal): part 1 done (2026-12-11): the Trader bot trades with judgment and tracks cards from public information; its dials were tuned on 21,000 paired games (the starting dials stayed); **Gate 2 passed** at both table settings (a never-trader won 14.5% at the open table, 15.7% at the human-like one). Lab runs 2026-12-12 (Eyal out for the day): a good opening matters as much with trading on; no dial setting clearly beat the tuned ones; 4 trading bots give games closer to real length, and among them seat 1 wins about 27% (16,000 games). The second round's dial test (Run D) was cut off by a power outage. Part 2 done 2026-12-13: robber deals built, reviewed and tested (T9: agreeing to a fair deal pays; T10: demanding every time changes nothing among bots). S9 on harbors done 2026-12-16 (6,000 boards, 48,000 games on Eyal's PC). Phase 3 (data layer) done 2026-12-10
- **Next action:** Eyal is away 2026-12-19 to 2027-01-10; nothing is needed before then (he can try the page on this PC if he likes). When he's back: (1) the v1 test, using it in at least 3 real casual or private games and noting what helped and what didn't; (2) work through his v1 feedback and choose the next improvements (both in the Phase 5 list below)
- **Research done (2026-12-01):** strategies and trading, 5 parts. Report: `reports/Catan strategies and trading.md`. Project docs: `docs/STRATEGY_LIBRARY.md`, `docs/TRADING.md`
- **How the tool judges a board** (Eyal, 2026-11-30, made instant 2026-12-16): from look-alike openings in recorded bot games, not fixed rules and not a new simulation per board. See `docs/DECISIONS.md`
- **Blocked on:** nothing. No big human dataset exists that we can get (see `docs/DATA_SOURCES.md`); a 50-game set is analyzed
- **Last updated:** 2026-12-16, end of day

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
- [x] Catanatron installed and its bots measured in 4-player games; trade and rule checks (2026-12-07)
- [x] Translator and game runner; 4,000 bot games vs real games; seat question; Gate 1 passed with F (2026-12-08)
- [x] **Phase 2 complete:** Eyal's hand check of the translator matched, all 8 spots (2026-12-10)
- [x] Phase 3: game tables, every move recorded; Phase 2's games replayed with identical results (2026-12-10)
- [x] Phase 4 part 1: the Trader, the card tracker, tuned dials, Gate 2 passed (2026-12-11)
- [x] Lab runs: openings with trading on, dial re-test, 4,000 games of 4 Traders (2026-12-12, `FINDINGS.md`)
- [x] T2: does trading change which opening is best? Trading helps narrow openings 3 to 4 points; filling in stays best (2026-12-13)
- [x] Archetypes: 3 stable groups of players from 8,000 bot games; cities first wins most (2026-12-15)
- [x] Archetypes checked against the 50 real games on Eyal's PC: same order, not provable from 50 games alone (2026-12-15)
- [x] Compared with Catan Trainer's stats: boards close, bots less pip-greedy than strong humans, the 3 opening mistakes cost both (2026-12-15)
- [x] S9 harbors: a matching 2:1 is worth about 7 points, a 3:1 about 3, less with trading; a harbor corner still loses to the normal pick (2026-12-16)
- [x] **Phase 4 complete** (closed by Eyal, 2026-12-16)
- [x] Strategizer v1: instant routes from look-alike openings, click entry, trust checks passed (2026-12-16)

---

## Phases

Each phase ends with something working and visible. Don't start the next phase until the current one's "done when" is true. (The background search for human game data was closed on 2026-12-09: the dataset no longer exists.)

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
- [x] Install Catanatron from GitHub, run a first batch of bot games, and measure each bot's speed and strength (2026-12-07): F about 1 second per game; AlphaBeta about 30 times slower and clearly stronger (36.9% against three F); MCTS and Greedy Playouts too slow (`docs/FINDINGS.md`)
- [x] Find out what its bots can and can't do from its code and docs: the engine supports player trades but no bot ever offers one; bank and harbor trades only by default (`docs/TRADING.md`, 2026-12-01)
- [x] Test the open questions (2026-12-07): F rejected all 2,148 offers; the search bots crash on offers; an engine bug asks the offerer about its own offer; AlphaBeta assumes perfect card counting (`docs/TRADING.md` 7a). Rule differences in `docs/RULES.md` section 6
- [x] **Gate 1:** show the bots react to board quality (better starts must win more) before trusting any board verdict. **Passed with F (2026-12-08):** on 1,000 boards played both ways, a strong opening won 20.3% vs 4.7% for a weak one (gap 15.6 points, range 12.8 to 18.4). **Rechecked with AlphaBeta** on 200 of the boards: 18.0% vs 6.0%, gap 12.0 points (range 5.7 to 18.3): passed
- [x] Translator between our board and Catanatron's map (`src/catan/sim/translate.py`), checked corner by corner on the example board, the 5 Colonist boards and 1,000 random boards; game runner with our own dice and one row per player (`src/catan/sim/runner.py`) (2026-12-08)
- [x] Generate a first set of bot games on Colonist-style boards (saved under `data/`, never committed): 4,000 games, 4 F bots (2026-12-08)
- [x] Check the bots against reality: seat win rates, game length, dice, starting pips vs winning, compared with the 50 real games (2026-12-08): bot games run 30% longer (84 vs 64 rolls), dice fair, a good start helps bots less than it seemed to help people (`docs/FINDINGS.md`)
- [x] First Lab question from simulation: win rate by seat (2026-12-08): 26.2 / 25.5 / 24.7 / 23.6% over 4,000 F games, a small tilt toward early seats; not yet rechecked with AlphaBeta (a tilt this small needs thousands of games)
- [x] What bots can't tell us, written down: `docs/SIMULATION.md` (2026-12-08)
- [x] **Eyal's hand check of the translator** (2026-12-10): `scripts/show_sim_game.py board1 7` against Colonist board 1 in the app: all 8 starting spots touch the same hexes in both. His table was also identical to the cloud run's, so games replay exactly on his Windows computer too
- [x] ~~In the background: keep looking for human game data~~ Closed (Eyal, 2026-12-09): the 43,947-game dataset no longer exists. Real-game checks use the 50 Kaggle games, Catan Trainer's stats, Eyal's screenshots, and later his own games

**Phase 2 done: 2026-12-10.**

**Done when:** we can simulate thousands of games on any board, the translator is verified, what bots can't tell us is written down, and the seat question is answered from simulation.

### Phase 3: Data layer
Approach chosen by Eyal (2026-12-10): keep every move, build the summaries from it. Design: `docs/superpowers/specs/2026-12-10-phase3-game-tables-design.md`. Tables: `docs/DATA_SCHEMA.md`.
- [x] Store every simulated game once as Parquet tables (2026-12-10): every move, card change and turn (`src/catan/sim/recorder.py`, `src/catan/data/`), plus summaries per player (opening, what they built and when, where their cards came from), per board and per game. A `source` column lets real games with full move histories join later
- [x] Sanity checks (2026-12-10): one winner per game, 4 players per game, card records that add up and follow the rules, the bank's 19 cards, pieces, points, buildings (`src/catan/data/checks.py`)
- [x] One command plays and builds (`scripts/sim_batch.py`), one rebuilds the summaries (`scripts/build_tables.py`, about 11 seconds for 4,000 games); loading takes under a second
- [x] Phase 2's 4,000 games replayed into the tables: identical results (`FINDINGS.md`, 2026-12-10). 100 games with one AlphaBeta bot recorded too

**Phase 3 done: 2026-12-10.**

**Done when:** one command builds the tables, and loading them takes seconds, not minutes.

### Phase 4: Strategy Library and Lab
- [x] Strategy writing collected with sources (`docs/STRATEGY_LIBRARY.md`, `docs/TRADING.md`, 2026-12-01): used to name patterns and pick features, never as rules
- [x] Trading layer (2026-12-11): the Trader judges trades by their effect on the position, weighs rules of thumb (caution toward a leader, teaming up against one), prices like a market, tracks cards from public information, and has an open and a human-like table setting (`docs/TRADING.md` 8a). Its card tracker is right 100% of the time when it says it's certain (50 games). Moved here from Phase 2 (Eyal, 2026-12-08)
- [x] Dials tuned from game outcomes (2026-12-11): 21,000 paired games and a 2,000-game held-out check; no change cleared the keep rule, so the starting dials stay (`docs/FINDINGS.md`)
- [x] **Gate 2 passed** (2026-12-11, 2,000 games per batch): the never-trader won 14.5% (13.0% to 16.1%) at the open table and 15.7% (14.1% to 17.3%) at the human-like table; the accept-only bot landed between, at 19.3% and 20.4%
- [x] Robber deals as a switch (part 2, Eyal's idea, 2026-12-13): the four deals through a table chat, promises kept or broken at a set honesty, short and long grudges, every deal recorded and checked. T9: agreeing to a fair deal pays at every honesty tested (50% to 100%). T10: demanding every time made no clear difference (`docs/FINDINGS.md`)
- [x] First trading experiment (T2, 2026-12-13, 6,000 boards): trading helps a narrow (focused) second settlement by +3.4 points, but filling in the missing resources stays clearly best (24.7% vs 16.7% with trading). Caveat: the bot plays a narrow opening with a variety-minded formula
- [ ] Lab experiments from the hypothesis lists: S1 to S15 (`docs/STRATEGY_LIBRARY.md`) and T1 to T14 (`docs/TRADING.md`), about 1,250 games per option for a 5-point difference, 7,500 for 2 points
- [x] Archetypes defined from what players actually did (2026-12-15, `scripts/archetypes.py`, 8,000 games of 4 Traders): players described at 4 visible points, grouped by k-means; 3 groups, stability 0.95. Cities first 54% of players, wins 29.7%; roads and settlements 36%, 22.3%; development cards 10%, 18.1%; cities first wins most within every band of opening pips. Bot games. **Real check done on Eyal's PC (2026-12-15):** by opening only, real players won 32.9% / 22.4% / 18.5% (70 / 76 / 54 players), the bots' order, no sign of a gap from the bots, but too few games to prove the groups differ alone; real players open on a harbor 3 times as often as bots. Follow-up: a mid-game second read for players who switch plans
- [x] Lab experiments with fixed-strategy bots, one general question at a time: T2 (narrow vs fill in), T9, T10, S9 (is a 2:1 port worth it?). More can follow (does OWS win more when ore is scarce?)
- [x] First 5 Lab questions answered, each with sample size and uncertainty (Runs A to E, T2, T9, T10, archetypes, Catan Trainer, S9 in `docs/FINDINGS.md`)
- [x] Compare our numbers with Catan Trainer's published stats (2026-12-15, `scripts/trainer_compare.py`, their live file of 2026-12-09, 761 games): boards close except wood is scarcest on more of theirs (12.0% vs at most 9.9%); bots take about the same pips but give up 2+ pips on 25% of first picks vs 15% for their users, and skip the scarcest resource less (10% vs 27%); under 10 pips, no wheat and no scarce resource cost wins in both (ratios 0.79 / 0.80 / 0.66 for bots, 0.54 / 0.58 / 0.71 for their users, not clearly different). Their engine's rank gradient can't be checked
- [x] S9 and T4, what a harbor is worth (2026-12-16, `scripts/s9_harbors.py`, 6,000 boards x 8 games): red's second settlement forced onto the best open harbor corner, the harbor's type swapped. Same spot: a matching 2:1 adds +7.1 points of win rate with trading, a 3:1 +3.4; the 2:1 pays more with every pip of its resource (no 8-pip cliff); a 3:1 is worth more with more production (Eyal's view); trading cuts a harbor's worth by a third to a half (T4 supported). But the bot's normal second pick beat every harbor version (25.9% vs 19.8% with the matching 2:1), mostly because a harbor corner touches 2 hexes at most. Follow-up: S9b, a bot that builds toward a harbor later

**Phase 4 done: 2026-12-16.** Open Lab hypotheses (S1 to S15, T3 and others, S9b) stay available for later questions.

**Done when:** the Strategy Library has archetypes with evidence, and 5 Lab results are logged in `docs/FINDINGS.md`.

### Phase 5: Board Analyzer and Opening Strategizer (v1)
- [x] Board entry in the app: tiles laid out like the board, click a hex, pick its terrain and number; click each harbor for its type (2026-12-16, `app/pages/strategizer.py`). Fill numbers from the spiral after 2 entered (built); faster entry later: clicking the drawing, screenshots
- [ ] Board Analyzer: what's scarce, what's strong, which ports matter, similar boards in the data
- [x] For your seat, list the openings actually available at each pick, given what the other seats take before you in the 1-2-3-4-4-3-2-1 draft (predicted with the bots' placement, replaced by the picks Eyal marks; best harbor corners always included)
- [x] ~~Judge each opening by simulating it on each board~~ Changed by Eyal (2026-12-16): judge each opening instantly by its 1,000 look-alikes in 32,000 recorded bot players, with ranges; trust checks passed (`FINDINGS.md`, `DECISIONS.md`)
- [x] Read the plan from the winning games: early, mid and late goals, the win condition (cities, Longest Road, Largest Army), which resources must come from trades or harbors and how scarce they are on this board (v1: from each route's winning look-alikes, in rounds)
- [ ] Check the recommendation holds when trading is easy vs hard, and against different opponent styles (opponent drafting checked against the 50 real games and Catan Trainer's stats)
- [x] v1: 3 routes (cities first, roads and settlements, development cards), each a settlement pair with its plan and evidence, ties shown as ties
- [ ] Improvements, to choose from after the v1 test: harbors matched more closely (today a harbor opening is judged mostly by its pips) and S9's harbor games added to the look-alikes; opponents' likely picks drafted like humans (more pip-greedy, taking harbors); clicking on the drawing itself; reading a screenshot; a trained model for rare openings (weak openings still score too high); a fresh batch of games for a blind re-check
- [ ] Small fixes left from the review: routes stay in best-first order even when a trust check fails; an entered board may be lost when switching to the main page and back

**Eyal's feedback on v1 (2026-12-16, after running it on his laptop): "But it works."** To do, close to his words:
- [ ] **Look:** the interface has to look a lot better and cleaner
- [ ] **Entry:** reading a screenshot; and a better pick-and-choose: drag and drop terrains, numbers and harbors; more autofill (numbers already fill from the spiral; also fill the remaining hexes when only one terrain is left, for example everything but sheep entered)
- [ ] **Strategies:** more than cities first, roads and settlements, development cards. A clear description of the main strategy and 2 backups depending on how the game goes, not 3 fixed groups (named strategies from `docs/STRATEGY_LIBRARY.md` can label what the data shows, per `CLAUDE.md`)
- [ ] **Starting roads:** say clearly where to put each starting road
- [ ] **Spot reference:** a clear reference board with the numbered spots, so it's quick to say where others placed
- [ ] **Explanations:** more human, an understandable strategy and explanation first, with the stats behind a "show more"
- [ ] **Bot warnings:** drop the repeated "bot games" warnings ("it's obvious"). To settle with Eyal when building: `CLAUDE.md` says every simulated result must say it comes from bot games, so the likely middle ground is one quiet line on the page, or inside "show more", instead of one per route

**Done when:** Eyal enters a board and seat and gets a ranked settlement pair and a plan, each part explained with evidence and its sample size. **Met by v1 (2026-12-16);** the unchecked items above remain.

### v1 test: real use
- [ ] Used in at least 3 real games (at the start of a casual or private game, or to study a board)
- [ ] Eyal understood why it recommended what it did

**Target:** after Eyal's trip, from 2027-01-10. Before using it in ranked games, Eyal checks Colonist's rules with their support (`docs/DECISIONS.md`).

---

## Open questions
- ~~**Board entry during a live game:** fast manual entry or reading a screenshot?~~ Answered (Eyal, 2026-12-16): clicking tiles for v1 (about 3 clicks a hex, spiral fill for numbers); screenshot reading later, if needed.
- **Eyal's Colonist settings:** dice answered: **random dice only** (Eyal, 2026-12-09), which is what the simulations use. Friendly robber: still to check (assumed off, as in Colonist's 4-player ranked rules).
- ~~**Catanatron's GPL license:**~~ Answered (2026-11-30): our code is MIT, compatible with Catanatron's GPL-3.0.

## Later (not v1)
Live board entry, web version for the personal site, win probability model (machine learning), re-planner, post-game review, live tracker (casual and private games only), 3-player.
