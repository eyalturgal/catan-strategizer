# Strategizer v1: instant routes from look-alike openings. Design

**Date:** 2026-12-16. **Approved by Eyal:** 2026-12-16 ("Yes, currently let's do this").

## Intent and why

Eyal starts a Colonist game, enters the board and his seat, and within seconds gets a few routes for how to play it: the likely opening, what to do in the early, middle and late game, how he is trying to win, and what he will have to trade for. It guides him and teaches him to read boards; it does not play for him.

Eyal's direction (2026-12-16): it must be **instant**. All the games simulated in Phases 2 to 4 are the knowledge base; the tool reads a board through that data and does not start new simulations of its own. This replaces the 2026-11-30 plan to simulate every board from scratch (`docs/DECISIONS.md`), which would take an hour or more per board. Approach chosen by Eyal: **look-alike openings**. Board entry chosen by Eyal: **clicking**, with screenshots later.

Time: Eyal works on it until 2026-12-18 and is away 2026-12-19 to 2027-01-10. v1 must work, end to end, by the 18th. Improvements come after.

## Goals, non-goals, anti-goals

- **Goals:** a Streamlit page where Eyal enters a board by clicking (about a minute or two), picks his seat, marks spots as other players take them, and sees 2 or 3 routes within about 5 seconds of any change. Every number shows its sample size, a 95% range, the label "bot games", and a thin-evidence flag where it applies.
- **Non-goals for v1:** reading screenshots; new simulations per board; a dice-only Monte Carlo; checks against AlphaBeta; human-like (pip-greedy) opponent drafting; harbor openings from the S9 data; the trained win-probability model. All are later improvements.
- **Anti-goals:** presenting a pattern among winners as a cause ("winners built a city by round 7" is not "build a city by round 7 and you'll win"); hiding thin evidence; ranking openings whose ranges overlap as if one were better (ties are ties, `DECISIONS.md` 2026-12-01); fixed rules deciding the answer.

## Approaches considered

1. **Chosen (Eyal, 2026-12-16): look-alike openings.** For each opening open to the seat, the bot players in the data whose openings looked most like it give a win rate, and the winners among them give the plan. Instant, every number has a sample size, checkable by hand. Weak where openings are rare in bot games (harbor openings): the tool says so.
2. **A trained model** (win probability from opening features). Scores rare openings too, but harder to explain and can overfit; the plan would still need look-alikes. A later upgrade.
3. **A scorecard from the Lab findings.** Instant and clear, but it is the fixed-rule approach Eyal ruled out on 2026-11-30.

## The design

### Reference data (built once, loaded instantly)
- The reference players are the 32,000 players of **T_0_4000 and T_4000_8000**: 8,000 games of 4 Traders at the open table, the same batch behind the archetypes and the Catan Trainer comparison. They have full summaries (what was built and when, Longest Road, Largest Army, trades by resource) and archetype groups. Colonist games have trading, so trading-bot games are the right reference.
- A one-time script builds `data/processed/reference/players.parquet`: one row per reference player with the opening (pips of each resource, harbor kind at the start: none, 3:1 or 2:1), seat, won, the plan measures below, and the player's archetype group (cities first, roads and settlements, development cards) from `src/catan/analysis/archetypes.py`, fitted the way `scripts/archetypes.py` does it (k = 3). The app loads this table at start; nothing is recomputed per board.

### Entering the board (the page)
- A new page, **Strategizer**, next to the existing board page.
- **The board (Eyal, 2026-12-16): laid out, click each hex, pick.** The 19 hexes are clickable tiles in the board's shape (rows of 3, 4, 5, 4, 3), each showing its terrain and number so far. Clicking a hex opens a small picker: one row of terrain buttons (wood, brick, sheep, wheat, ore, desert) and one row of number buttons (2 to 12 without 7, each with its dots). The desert takes no number. About 3 clicks a hex.
- **Harbors: only their types.** On Colonist's normal map the 9 harbors always sit on the same 9 spots around the coast (`docs/BOARD_SETUP.md`, confirmed on Eyal's screenshots); only which type is where changes. So the 9 harbor spots are clickable markers in their fixed places around the tiles, each picking its type (3:1 or one resource). Which corners a harbor serves is already known from its spot.
- Built from Streamlit's own controls (a popover with button rows per tile), no new library. A live drawing of the board with spot numbers sits beside the tiles (`app/board_svg.py`). Clicking on the drawing itself, and typing a whole board on the keyboard, are later improvements.
- **Checks while typing:** the right count of each terrain (4 wood, 3 brick, 4 sheep, 4 wheat, 3 ore, 1 desert), of each number token and of each harbor type, and no number on the desert. Until the board is complete and legal the page says what is missing and shows no routes.
- **Quick fill for testing and study:** load a random board by seed or one of Eyal's 5 screenshot boards into the inputs.
- **Seat:** 1 to 4. **The draft so far:** Eyal's own settlements already placed, and the spots other players have taken, chosen by spot number. Routes update on every change.
- **Stretch, only if time allows:** on Colonist's normal map the numbers follow the official spiral, so after 2 or 3 numbers are entered the rest can be filled in (`find_spiral` and `spiral_numbers` in `src/catan/board/generate.py`).

### Listing the openings
- Draft order is 1-2-3-4-4-3-2-1; distance rule from `src/catan/board/placement.py`.
- **Picks before Eyal's first** (seats 2 to 4) that he hasn't marked are predicted with the bots' own placement, the same way as below, so the tool works before the game starts; the page lists them as "likely taken before you". Marked spots replace predictions.
- **First settlement candidates:** if Eyal's first settlement is already placed, just that one. Otherwise the 15 open spots with the most pips, plus the 3 best open harbor corners (by pips), since the bots never take harbors on their own (S9).
- **What opponents take before the second pick:** for each first-settlement candidate, the rest of the draft up to Eyal's second pick is predicted with the bots' own placement (a setup-only Catanatron game, about 0.14 seconds on Eyal's PC, `run_game(..., setup_only=True)` in `src/catan/sim/runner.py`), with Eyal's first settlement and every spot already marked as taken held fixed. Spots Eyal marks replace the prediction.
- **Second settlement candidates:** every spot still open at that point. Every (first, second) pair is scored.

### Look-alikes and the win rate
- An opening's look-alikes are the **1,000 reference players nearest to it**, from all seats. Distance: the sum of squared differences in pips of each of the 5 resources, plus 9 (the same as 3 pips) when the harbor kind differs (none, 3:1, 2:1).
- **Win rate** = the share of look-alikes who won, with a 95% range (Wilson, `src/catan/stats.py`). The seat's overall win rate in the same data is shown beside it as context (seats differ by a couple of points; within one seat's list it doesn't change the order).
- **Thin evidence:** flagged when the look-alikes are far away (average distance above a cutoff the builder sets from the data so that typical openings pass and openings unlike anything in the data are flagged), or when fewer than 50 of them won.
- **Ties:** any opening whose range overlaps the best opening's range is marked "tied with the best".

### Routes
- Each look-alike belongs to one archetype group: cities first, roads and settlements, development cards. A check of the data (builder check, 2026-12-16) found cities first leads among the winners of about 79% of openings, roads of 21%, development cards of none. So a route is not "the group that leads": **there is one route per group, always 3.**
- **The opening for a route** is the candidate whose look-alikes produced the largest share of winners who went that way (look-alikes who won and belong to the group, divided by all look-alikes); ties go to the higher overall win rate.
- Each route shows its opening's overall win rate and range, and **how often winners with that opening went this way** (for example "development cards: 9% of the winners"). Routes are ordered by win rate. A route whose range is entirely below the best route's is marked "clearly behind"; one whose winners are under 50 is flagged thin.

### The plan for a route (from its winning look-alikes in that group)
- **Opening:** the two spots, circled on the board; what they produce; whether they have wheat and the board's scarcest resource; the opponents' predicted or marked spots, shown differently.
- **Early game:** median round of the third settlement and of the first city (a round is one turn for each player: turns 1 to 4 are round 1), and which came first more often; the 3 best open spots within 2 roads of each settlement after the draft (from the board, not the data), with their pips and resources.
- **Mid game (milestones):** median round of the first development card and of reaching 7 points.
- **Late game, how they won (totals at the end of the game):** settlements, cities and development cards bought (medians); share holding Longest Road, share holding Largest Army, share with a victory point card; median round of 10 points.
- All plan figures come from the players summary table (`docs/DATA_SCHEMA.md`); the move tables are only needed once, to fit the archetype groups.
- **What to trade for:** the resources the winners took in most, net, from players and from the bank and harbors; each with its scarcity on this board and whether a harbor on this board trades it.
- Every figure shows how many winners it comes from. A fixed note under every plan: these are patterns among bot winners with similar openings, not proof that doing them wins; for example an early city partly means lucky dice.

### Speed
- Building the candidate list and scoring all pairs takes under 5 seconds on Eyal's PC; the reference table and its nearest-neighbor search are loaded once (cached).

## Checks before trusting the result (pass rules fixed before running)

- **Held-out check:** build the look-alike win rates from T_0_4000 only and score the players of T_4000_8000 (16,000 players, fifths of about 3,200). **Passes** if the top fifth's win rate range lies entirely above the bottom fifth's.
- **Within-game check** (closer to what Eyal acts on: openings on the same board): in each held-out game, the player whose opening scores highest. **Passes** if those players' win rate range lies entirely above 25%.
- **Gate 1 agreement:** on the Gate 1 boards (`data/sim/gate1_*.parquet`), **passes** if the strong opening scores above the weak one on at least 80% of boards.
- **If a check fails,** the page still shows the three routes and their plans, but without win rates or any "best" or "behind" label, and with a banner saying the ranking failed its check. The failure is logged in `docs/FINDINGS.md` like any result.
- **Sanity:** candidates obey the distance rule and never use a taken spot; the predicted draft never takes a spot Eyal marked; the page shows no routes for an illegal board.
- Results of the first two go in `docs/FINDINGS.md`.

## Build order, and what gets cut if time runs short

Built in this order, each step runnable: (1) the reference table and the look-alike scoring, with the held-out and within-game checks; (2) listing candidates from a board, a seat and marked spots; (3) the page: board entry with its checks and the quick fill, seat, marked spots, and the routes with their plans; (4) predicting opponents with setup-only games; (5) the open spots within 2 roads; (6) the trading section; (7) the Gate 1 check; (8) the spiral auto-fill. **If short of time, cut from the end:** 8, then 7, 6, 5, then 4 (without it, only marked spots are removed). Steps 1 to 3 are the product. Doc updates required by `CLAUDE.md` (DECISIONS, CLAUDE.md's board section, ROADMAP, FINDINGS) are done with step 3; LEARNING_LOG and README last.

## Caveats the page carries

Bot games, not people. Look-alikes match the opening only, not the rest of the board (opponents' spots, room to expand). Opponents are predicted with the bots' placement, which is less pip-greedy than strong humans and ignores harbors (`FINDINGS.md`, Catan Trainer and S9). Harbor openings have few look-alikes, and the bots don't plan around harbors, so a harbor's worth is a floor. The plan is a pattern, not a promise.

## Docs to update

`docs/DECISIONS.md` (the new direction: instant look-alike routes instead of per-board simulation, Eyal 2026-12-16), the "How the tool judges a board" section of `CLAUDE.md`, `ROADMAP.md` Phase 5 items, `docs/FINDINGS.md` (the two checks), `docs/LEARNING_LOG.md` (nearest neighbors; held-out checks), `README.md` (how to open the page).

## What's left to the builder

The page's layout and wording within the above; how the reference table is cached; how setup-only games are seeded (fixed seeds, so the same board always gives the same prediction); the exact thin-evidence distance cutoff, set from the data and stated in the page; code organization (a new `src/catan/strategizer/` package, per `CLAUDE.md`'s structure).
