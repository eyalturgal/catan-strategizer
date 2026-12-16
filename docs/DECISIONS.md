# Decisions

Key decisions and why. Newest at the bottom. If a decision changes, add a new entry instead of editing the old one.

---

### 2026-11-25: Stack
**Decision:** Python 3.12, pandas and numpy, Parquet files, pytest, Streamlit for the interface, Catanatron for simulation when needed.
**Why:** Python is the standard for data analysis, simulation and machine learning, so one language covers every phase. Streamlit turns a Python script into a browser page with no web development. Proposed in CLAUDE.md, confirmed by Eyal.

### 2026-11-25: Environment: venv + pip
**Decision:** Python's built-in `venv` and `pip`, with libraries listed in `requirements.txt`. Commands call `.venv\Scripts\python` directly instead of "activating" the environment.
**Options considered:** venv + pip (built in, nothing new to install), uv (faster, one more tool), conda (heavy, made for scientific setups).
**Why:** simplest option that works. Calling the environment's Python directly avoids a Windows PowerShell setting that blocks the activation script.

### 2026-11-25: Code layout: one `catan` package
**Decision:** the project's code lives in `src/catan/` (board, data, analysis, strategizer) and is installed into the environment in "editable" mode (the `-e .` line in `requirements.txt`).
**Why:** the tests and the Streamlit app can both write `from catan.board import ...` without path tricks, and edits take effect without reinstalling. A small change from CLAUDE.md's suggested `src/board/` layout: plain names like `data` and `analysis` could clash with other libraries.

### 2026-11-25: Where things are stored
**Decision:** code and docs in git, pushed to GitHub. Game data only on Eyal's computer (`data/raw/`, `data/processed/`), never committed. Processed tables are rebuilt by scripts that are in git.
**Why:** GitHub refuses files over 100 MB, the dataset is research and educational use only and isn't ours to republish, and keeping the scripts means the tables can always be rebuilt.

### 2026-11-25: GitHub repo is public
**Decision:** public repo, `catan-strategizer`.
**Why:** a portfolio piece, and it holds no secrets or data. Commits use Eyal's GitHub "noreply" address (same as the stock project), so his email isn't published.

### 2026-11-25: Board model before data
**Decision:** Phase 1 is the board model and probability math. Getting the dataset, documenting it, and the seat question move to Phase 2.
**Why:** the dataset download is offline. The board model needs no data, and everything later depends on it.

### 2026-11-25: Data: find everything real, simulate the rest
**Decision:** hunt for the 43,947-game dataset and any other real game data first. If there isn't enough, use simulated games (Catanatron) and probability math, and say clearly in every result what bots can't tell us about human play. Don't download data from unofficial mirrors without checking with Eyal.
**Why:** Eyal's call: "whatever we can find is good, whatever not, then we'll have to use bots." Unknown mirrors could serve altered or harmful files.

### 2026-11-25: Other tools are a benchmark, not a reason to stop
**Decision:** compare our results with existing tools (Catan Trainer, Catanatron's bots) instead of avoiding the overlap.
**Why:** the project is for learning. Existing tools give a standard to reach and a way to check our numbers.

### 2026-11-25: Game settings
**Decision:** classic base game, 4 players, random board setup the way Colonist.io does it. Exact settings (points to win, robber rules) are read from the data, and only matching games are used.
**Why:** that's what Eyal plays.

### 2026-11-25: Study mode first, live use later
**Decision:** v1 is for studying a board before or after a game. Live use during a game (fast manual entry or reading a screenshot) comes after v1.
**Why:** Eyal's priority is learning to read boards himself. Fast board entry is a separate, harder problem.

### 2026-11-25: Using the tool in ranked games
**What Colonist's rules say** (Community Guidelines, colonist.io/community-guidelines, updated 2026-09-01, read 2026-11-25): under "Don't cheat": *"Don't use extensions or any third-party tool that plays for you or shows hidden information."* The penalty for cheating can be an immediate ban. The rules don't treat ranked, casual and private games differently, and they don't mention a separate app that only uses what's visible on the board.
**Separately, the Terms of Use** (colonist.io/terms, updated 2026-10-06) ban scraping the site, including game replays and statistics, and using its internal data or APIs outside the normal interface.
**Decision:**
- Study mode (before or after games) is clearly fine: the tool doesn't play and only uses the visible board.
- Live opening advice during a game: start with casual and private games. Before using it in ranked, Eyal asks Colonist support. Not breaking rules matters more to him than using it in ranked.
- Later modules that read game data from Colonist itself (live tracker, importing games for post-game review) must be checked against the Terms' scraping and API rules before they're built.
**Why:** the rule as written targets tools that play for you or reveal hidden information, which this isn't. But the rules don't address it directly, so we don't assume.

### 2026-11-25: Board model: our own, built from the shape
**Decision:** we build the board ourselves from its geometry (`src/catan/board/grid.py`) and number everything our way: hexes 0 to 18 row by row, corners 0 to 53 and edges 0 to 71 top to bottom, left to right. The dataset's numbering and Catanatron's get small translators later, checked on real games.
**Options considered:** our own model (chosen), reusing Catanatron's board, copying the dataset's (x, y, z) corner format.
**Why:** easiest to understand and test, and it doesn't depend on a simulator's internals or on a data format we can't see yet. Eyal's choice, 2026-11-25.

### 2026-11-29: Random boards follow the official setup (provisional)
**Decision:** the board generator (Phase 1, step 4) will build boards the official way, as documented in `docs/BOARD_SETUP.md`: terrain shuffled freely; harbors on 9 fixed spots with their types shuffled; number tokens placed by the official spiral (A to R), from a random starting corner in a random direction. Fully random tokens (red numbers not touching) stay available as a setting.
**Changes the approved Phase 1 plan:** step 4 planned "shuffle tokens, redeal until reds don't touch" as the default. Research showed the official method is the spiral, Catanatron uses it too, and Eyal's "3 reds on the coast, 1 inside" pattern matches it exactly (see `docs/FINDINGS.md`).
**Provisional until:** Eyal's Colonist screenshots pass the checks in `docs/BOARD_SETUP.md`. If they fail, we switch the default.

### 2026-11-29: An example board lives in the code
**Decision:** a fixed example board is in `src/catan/board/examples.py`, used by the tests (production worked out by hand) and available to the app.
**Why:** one shared, hand-checked board instead of copies in several files.

### 2026-11-29: Colonist's setup confirmed; the generator rules are final
**Decision:** the "provisional" setup decision above is confirmed. All 4 of Eyal's Colonist screenshots match the official spiral exactly, and their harbors sit on the 9 standard spots with shuffled types (`docs/BOARD_SETUP.md`, `docs/FINDINGS.md`). The generator will start the spiral at any of the 6 corners, in either direction, at random.
**Why:** evidence from real boards, and Eyal's note that Colonist follows Catan's rules.

### 2026-11-29: Data strategy: simulation-first with Catanatron
**Decision:** simulated games are the main source of data, generated with Catanatron (a complete Catan engine with bots). Real games (the 50-game set, Catan Trainer's stats, any human data found later) are used to check the simulation, not as the main source. The probability math stays the foundation.
**Options considered:** A. Simulation-first with Catanatron (chosen). B. Write our own full game engine (weeks before the first answer, many bugs). C. Wait for a big human dataset (none available; it would block the project).
**Why:** no large human dataset can be had (`docs/DATA_SOURCES.md`). Catanatron already has the full rules, several bots, the official spiral and data export. Eyal's call, 2026-11-29, matching his own idea: "make data by simulating tons of games".
**Guardrails, to keep it honest:**
- Every result from simulation says it comes from bot games
- Use the strongest bots available, and check whether a recommendation holds against different opponent styles
- Compare the bots' basic numbers (seat win rates, game length, starting pips vs winning) with real games before trusting them
- Find out what Catanatron's bots do and don't do (for example, trading between players) before relying on them
**Still open:** Catanatron's license is GPL-3.0. How that affects our project's own license gets decided with Eyal before we install it.

### 2026-11-29: A board includes its harbors
**Decision:** a `Board` holds three things: terrains, numbers, and the harbor type on each of the 9 fixed spots ("3:1", or a resource name for a 2:1 harbor). The spots themselves live with the board's shape (`src/catan/board/harbors.py`). Each spot's production summary also says which harbor it can use.
**Why:** harbors are part of what makes a spot good, and every real board has them. Keeping fixed spots apart from shuffled types matches how the game works.

### 2026-11-30: How the generator picks a spiral, and what "random" means
**Decision:** each generated board starts the spiral at one of the 6 corners, in either direction, all equally likely (Colonist was seen using 2 corners and both directions; equal odds is the simplest assumption until more screenshots say otherwise). The "random" option matches Colonist's paid "Base Random" map: numbers dealt at random, redealt until red numbers don't touch. A helper, `find_spiral`, tells whether any board follows the spiral, so a typo in a typed-in board can be caught.
**Why:** match Colonist as closely as the evidence allows, and keep the alternative available for comparisons.

### 2026-11-30: How the app shows a board
**Decision:** the board is drawn by our own code (`app/board_svg.py`, no drawing library), shown with Streamlit's `st.iframe`. Each spot is a dot whose *area* grows with its pips, the best 5 spots (plus ties) get a gold ring, and hovering or tabbing to a dot shows its details. Hexes carry their terrain name, so color is never the only clue. Every number on the board is also in a table, so nothing depends on hovering.
**Why:** dot area reads as "how much" at a glance without a number on every spot; tables keep it checkable by hand and readable without a mouse.

### 2026-11-30: Project license: MIT
**Decision:** the project's own code is under the MIT license (`LICENSE`, copyright eyalturgal).
**Options considered:** MIT (chosen), GPL-3.0 (matching Catanatron exactly), no license (like the stock project: others may look but not reuse).
**Why:** simplest, the most common choice for a public portfolio project, and compatible with Catanatron's GPL-3.0. Our repo holds only our own code; Catanatron is installed separately and none of its code is copied in. GPL-3.0 only applies when someone hands out a program built on it, not when it runs on a computer or a website. Eyal's choice, 2026-11-30. (General reading of the licenses, not legal advice.)

### 2026-11-30: How the Strategizer judges a board: adaptive simulation, not fixed rules
**Decision (Eyal's direction):** the tool never judges a board by a fixed rule like "take the highest pips" or "play OWS". For a specific board and seat it:
1. Lists the openings actually available at each of your picks, given what the other players will realistically take before you.
2. For each opening, simulates the rest of the draft and the whole game many times (Monte Carlo), with bots that adapt like good players: they pick and play what's best *for them on this board*, not a fixed script.
3. Ranks the openings by how often they win, with sample sizes and ranges.
4. Reads the early, mid and late game plan from the winning games: what was built first, when the first city came, Longest Road or Largest Army, which resources had to come from trades or harbors.

Fixed-strategy bots (an "OWS bot", a "road bot") are still useful, but only for Lab experiments that answer one general question on purpose. Named strategies from the research are used to *name* the plans that emerge, and as features the bots consider (scarcity, harbors, diversity), never as rules.
**Trading:** it rarely changes which opening is best, but the plan must say which resources you'll be short of, whether the plan depends on trading for them, and how scarce they are on this board (holding a scarce resource is leverage; needing one means paying more or using a harbor). Simulations check whether the best opening changes when trading is easy vs hard.
**Why:** the right opening depends on everything at once: the board, your seat, what's left when you pick, and what everyone else does. Only simulating the whole thing captures that.
**Consequence:** bot quality matters most. The bots must play well and adapt; Phase 2 measures how strong and how fast Catanatron's bots are, and machine learning later (the win probability model) can make them stronger.

### 2026-12-01: What the strategy and trading research changed
**Decisions:**
- **Our trading assumption becomes an experiment.** The 2026-11-30 note says trading "rarely changes which opening is best". No published work tests that, so it is the first trading experiment (T2 in `docs/TRADING.md`), not a fact. **Result (2026-12-13):** it held for fill in vs a narrow second settlement among bots (fill in best at both settings), with a real 3 to 4 point shift toward narrow openings when trading is on, so the Strategizer still simulates with trading on.
- **Two gates before any board verdict.** Gate 1: the bots must visibly react to board quality (better starts win more); a study found weak bots showed no board effect at all. Gate 2: the trading layer must pass calibration (a never-trading bot among traders falls well below 25%, as in published bot studies).
- **Trading model:** start at levels 1 and 2 of the ladder in `docs/TRADING.md` (rule-based offers and acceptance, with a generosity knob calibrated to the one human lab study). Report every result with trading off and at two or more generosity levels.
- **Ties are ties.** The only outcome data shows best and second-best openings win equally often, so the tool reports statistically tied openings as tied instead of ranking them.
- **Research files:** the report (`reports/`) and the two docs are committed. The raw research notes (`research_notes/`) stay on Eyal's computer only (gitignored), because they quote many sources at length.
**Why:** the research found that Catanatron's bots never offer player trades (so default simulations are bank-and-harbor-only), that bots trading badly cost about half a fair share of wins, and that most famous Catan statistics are mechanical or reverse-causal.

### 2026-11-29: Research scripts go in `scripts/`
**Decision:** one-off analysis scripts that back a finding live in `scripts/` and are committed, so every result in `docs/FINDINGS.md` can be rerun.
**Why:** the evidence rule. A finding nobody can reproduce isn't evidence.

### 2026-12-08: Trading moves to Phase 4; main bot; code for simulation
**Decisions:**
- **The trading layer and Gate 2 move to the start of Phase 4** (Eyal's call), right before the first trading experiment (T2). Phase 2 builds what doesn't need trading. Gate 2 still has to pass before any board verdict.
- **Main bot: F for volume, AlphaBeta to check** (Claude's call in the approved plan; Eyal can override). F plays all 4 seats in big batches; key results (Gate 1, the seat answer, later the top openings of each board verdict) are rechecked with AlphaBeta opponents on fewer games.
- **Simulation code lives in `src/catan/sim/`** (translator, runner, special bots), next to `board/`.
**Options considered for the main bot:** F for volume with AlphaBeta checks (chosen); AlphaBeta everywhere; AlphaBeta for the studied player only, F for the rest.
**Why:** in 4-player tests (`FINDINGS.md`, 2026-12-07) AlphaBeta won 36.9% against three F bots (350 games), so it's clearly stronger, but it thinks about 30 times longer: 1,250 games take about 5 minutes with F and about 2 hours with AlphaBeta on a 4-core computer. Checking key results with AlphaBeta also covers the guardrail "check whether a recommendation holds against different opponent styles". Trading: Catanatron's bots can't trade at all (`TRADING.md` 7a), so the trading layer is all our own code, the biggest remaining piece of Phase 2, and Phase 2's done-when doesn't need it.

### 2026-12-08: Keep the phase order as planned
**Decision (Eyal):** after Phase 2 comes Phase 3 (data tables), then Phase 4 (the trading layer and Gate 2 first, then the Lab), then Phase 5 (the Strategizer). No early bank-only Strategizer.
**Options considered:** the planned order (chosen); a first bank-only Strategizer right after Phase 2, before Phases 3 and 4 (Claude's suggestion, because v1 is due in late December).
**Why:** Eyal's call. It keeps the 2026-12-01 rule that both gates pass before any board verdict, and the Strategizer gets built on the data tables and Lab results rather than ahead of them.

### 2026-12-08: Pin Catanatron's own libraries
**Decision:** `requirements.txt` also pins networkx 3.7, click 8.5.1 and rich 15.0.0, the versions every 2026-12-07 and 2026-12-08 result ran on.
**Why:** the bots' tie-breaking can depend on library internals, so a different networkx version could replay a seed as a different game. Pinned, the same seed gives the same game on any computer (5 logged games rechecked after pinning).

### 2026-12-09: Random dice only; the search for the 43,947 games ends
**Decisions (Eyal):**
- **Random dice only.** Eyal plays Colonist with random dice and only random, so the simulations use random dice only. Colonist's balanced dice (`RULES.md` section 2) won't be modeled.
- **The search for the 43,947-game dataset is closed:** it no longer exists. Real games for checking the simulation: the 50 Kaggle games, Catan Trainer's stats, Eyal's screenshots, and later his own games.
**Why:** match how Eyal plays, and stop spending effort on data that can't be found.

### 2026-12-10: Phase 2 closed; Phase 3 records every move
**Decisions:**
- **Phase 2 is closed** (Eyal): his hand check of the translator matched on all 8 starting spots, on top of the code's corner-by-corner check on 1,006 boards (`tests/test_translate.py`).
- **Approach B for the game tables** (Eyal's choice): every simulated game is recorded move by move, with every change to every hand and a snapshot of each player at the end of every turn, and the summary tables are built from that record.
- **Players are named by seat** (1 to 4, the placement order) in every table, not by color (Claude's call).
- **Cards are tracked by reading every hand before and after each move** (Claude's call): exact, and the same for every source (dice, robber, harbors, Monopoly, discards).
- **Files:** the record under `data/raw/sim/<batch>/`, the summaries under `data/processed/<batch>/`, as `CLAUDE.md` says for raw and processed data (Claude's call).
- **The 50 Kaggle games stay in their own table:** they have no board, corners or moves to fill the new tables with. Every table has a `source` column, so real games with full move histories can join later.
**Options considered:** A. a bigger summary per player (small, but every new question means replaying every game: minutes with F, hours with AlphaBeta); B. every move plus summaries (chosen); C. a snapshot per turn only (loses who traded what and the order within a turn).
**Why:** we don't know all of Phase 4's and Phase 5's questions yet, and AlphaBeta games are too slow to replay for each new one. With the record saved, a new question is a lookup. Design: `docs/superpowers/specs/2026-12-10-phase3-game-tables-design.md`.

### 2026-12-11: The trading layer: judgment, a card tracker, tuned dials
**Decisions:**
- **Trades are judged, not priced by formula** (Eyal's direction): by their effect on the current position, with no look-ahead. Rules of thumb (don't trade with the leader, team up against a clear leader) are weights that can be outweighed, not laws. Details: `TRADING.md` 8a; design: `docs/superpowers/specs/2026-12-11-phase4-trading-design.md` (approved by Eyal).
- **The Trader is F plus trading** (Claude's call in the approved design): every other move is F's, so any difference from F comes from trading alone.
- **Card tracking from public information only** (Eyal confirmed the only hidden cards are those moved by steals between other players). The other player's side of a trade is judged from the tracker's estimate, never their real hand.
- **Six dials are tuned; how easy the table is to trade with is not.** It's a setting (open or human-like), always reported, because it describes the other players, not our skill.
- **Tuned dials: the starting ones** (`caution=1.0, push=0.5, desperation=0.5, min_value=2.0, max_offers=2, team_up=0.5`). The tuning (21,000 paired games, `FINDINGS.md` 2026-12-11) found no change that cleared the keep rule set in advance. Every Trader result from now on uses these unless it says otherwise.
- **Robber deals ("no block for a brick", "no steal for no steal"), Eyal's idea, are part 2**, built after Gate 2 as a switch, so Gate 2 isn't tangled with promise-keeping. Honesty rates will be inputs we vary, never outputs.
**Options considered:** fixed trading rules (TRADING.md level 1); judgment by score with weighted rules of thumb (chosen); a search over accepting and declining (too slow for thousands of games).
**Why:** it matches how strong players trade (by what the trade does for them and for the other player) and keeps every rule of thumb open to being broken when the position says so. Tuning by paired games with a held-out check learns from outcomes without fooling itself with luck.

### 2026-12-12: Robber deals (Phase 4 part 2)
**Decisions:**
- **Deals through a shared table chat** (Eyal chose the route, 2026-12-12): the robber player posts a deal, the others answer, the payment is an ordinary 1-for-1 trade after the robber moves, and every post, answer, promise and grudge is recorded in a `deals` table and checked. Design: `docs/superpowers/specs/2026-12-12-robber-deals-design.md` (approved by Eyal); plan: `docs/superpowers/plans/2026-12-12-robber-deals.md`.
- **Eyal's rules, as he described them:** only the robber player proposes; "no block" means no steal too; "no block for no block" is one-for-one and ends at the other's next robber move; most people keep their word; a cheated player targets the cheater back, usually for one robber move, and in about 1 game in 10 for the whole game (no trades with them either). The cheated player makes no more deals with the cheater that game.
- **One currency for every deal judgment: cards** (Claude's call in the plan). F's own score counts production at 100,000,000 per unit, so a block would outweigh any card a million to one and everyone would agree to everything. A block is counted as the cards it costs: 6 rolls of the hex's production (the average wait for the next 7), plus the stolen card, each valued by F's hand scoring. Where the robber actually goes stays F's own choice among the moves the promises allow.
- **Honesty, grudges and the long-grudge chance are settings, never tuned.** They describe the other players, and no data measures them. Every deal result reports them.
- **Smaller calls Eyal approved (2026-12-12):** a debt across a long grudge lapses rather than counting as broken; an agreer values a card deal as losing its card, not counting the card it gets back (it doesn't know which one), which makes agreeing a little rarer; F's own robber choice still draws the imagined stolen card from the victim's real hand when scoring (an existing F leak, `TRADING.md` 7a), while the deal judgments use only estimates.
- **Thresholds tuned: no change.** 10,000 paired games (`FINDINGS.md` 2026-12-12); post_min and agree_min stay at 2.
**Options considered:** a shared chat with everything recorded (chosen); bots dealing directly with nothing recorded (rejected: only win rates could be measured); fixed habits like "always demand, always agree" (kept only as Lab settings, because Eyal's direction is judgment).
**Why:** extortion is a real layer of play on Colonist (Eyal), and the experiments need every promise and its outcome on record, not just who won.


### 2026-12-16: The Strategizer reads boards instantly, from look-alike openings (replaces per-board simulation)
**Decision (Eyal's direction):** the tool must be instant. The games already simulated are its knowledge base; it never starts new simulations of its own to judge a board. For a board and seat it lists the openings open at each pick (other seats' picks predicted with the bots' own placement, about 0.14 seconds per draft), scores each opening by its 1,000 look-alikes among 32,000 recorded bot players (pips of each resource, total pips weighted extra, harbor kind, which counts only a little), and shows one route per player type (cities first, roads and settlements, development cards) with a plan read from that route's winning look-alikes. Board entry: clicking tiles laid out like the board (Eyal); screenshots later.
**Options considered:** look-alike openings (chosen by Eyal); a trained win-probability model (later upgrade: scores rare openings, harder to explain); a scorecard from the Lab findings (rejected: fixed rules, ruled out on 2026-11-30); the 2026-11-30 plan of simulating every board (rejected: an hour or more per board).
**Trust checks, pass rules fixed before running:** on held-out games, higher-scored openings must win more; in each held-out game the top-scored player must win above 25%; Gate 1's strong openings must score above its weak ones on 80% of boards. If one fails, the page hides win rates and labels. All passed (`FINDINGS.md`, 2026-12-16). The total-pips weight was added after the first Gate 1 run failed (52%), so no check is a fully blind test of the final formula.
**Why:** Eyal uses it at the start of a game, with about 2 minutes per turn. The 2026-11-30 principle stays: no fixed rule decides; the data from many played-out games does, with sample sizes, and named strategies only label the result. Design: `docs/superpowers/specs/2026-12-16-strategizer-v1-design.md`.
