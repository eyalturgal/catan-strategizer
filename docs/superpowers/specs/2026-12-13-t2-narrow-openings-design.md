# T2: does trading change which opening is best? Design

**Date:** 2026-12-13. **Approved by Eyal:** 2026-12-13 ("Yeah, it does ... this sounds good").

## Intent and why

The project assumed trading "rarely changes which opening is best" (`DECISIONS.md`, 2026-11-30). Nothing has tested it (T2 in `TRADING.md`).

Eyal's hypothesis, in his words: without trading "you're probably going to look for a type of all five every game, or a port, because you're not getting cards from other people. The moment you're introducing trading ... you don't need to have all the resources ... you can have 4 or 3 that you need, and understand you might trade for others", especially when a skipped resource is common on the board.

Why it matters: the Phase 5 Strategizer judges openings by simulation. If trading favors narrow, high-production openings, the Strategizer must (a) simulate with trading on and (b) include narrow openings among its candidates. Our bots can't find these on their own: the Trader picks its setup spots with F's formula, which rewards resource variety and doesn't know trading is on.

## Goals, non-goals, anti-goals

- **Goal:** a paired, controlled answer to whether trading shifts the value of a "fill in" second settlement against a "focused" one, with a 95% range and sample sizes.
- **Non-goals:** a verdict for any single board (needs about 1,000 games per option per board); the full draft with backup spots (Phase 5); changing the bots' opening formula (a follow-up if the answer is yes).
- **Anti-goals:** forcing a style the board doesn't support (the first pick stays the bot's own); reading one game or one board as evidence; presenting bot results as what wins against people.

## Approaches considered

1. **The bot's own top 5 first spots, with and without trading.** Realistic close calls. Rejected after recon: the bot's formula prefers variety, so the 5 tend to be alike and Eyal's idea (narrow openings) would barely be tested.
2. **5 fixed styles** (most pips, most balanced, port, narrow, bot's pick). Shows which styles gain, but styles are often far apart in quality, and forcing a style the board doesn't support is what Eyal said not to do.
3. **Chosen: first settlement by the bot, second by one of two plans** (fill in vs focused). Tests Eyal's hypothesis directly, keeps the board-dependent first pick, and the second pick reacts to what the draft left open.

## The design

**Who is forced, and how.** One player per game (red, as in Gate 1 and Run A). Red's **first** settlement is the bot's own choice. At red's **second** pick, from the corners still open at that moment:
- **Fill in:** the corner adding the most resource types red's first settlement lacks; ties by pips, then the lower corner number.
- **Focused** (revised with Eyal, 2026-12-13: the second settlement serves a plan): two plans, **roads** (wood, brick, wheat, sheep; ore skipped) and **cities** (ore, wheat, sheep; wood and brick skipped). The plan is the one whose resources red's first settlement produces more pips of (tie: roads). The second corner is the one with the most pips in the plan's resources; ties by total pips, then the lower corner number. The skipped resources are expected to come from trades or the bank. (First version: "double down", most pips adding at most one new type. Dropped because it could pick incoherent pairs, like wood and sheep without brick.)

Both plans ignore harbors (my call: keeps the test to one question; harbor value is a separate Lab question). Roads and everything after setup are the bot's own play. The other three players draft normally.

**Conditions.** Each board is played 4 times with the same seed (seat, dice, steals, deck): {fill in, focused} x {no trading: 4 F bots; trading: 4 Traders at the human-like table}. Trader = F's moves plus trading, so the only differences are the plan and trading.

**Boards.** Fresh boards `generate_board(n)` for n = 3,000 to 8,999 (6,000 boards; Run A used 0 to 2,999). Game seed 2,000,000 + n, as in Gate 1. The seat comes from the seed, so it varies across boards.

**Size and time.** 24,000 games, 12,000 with Traders. Traders cost about 11 core-seconds a game: about 3 hours on Eyal's 12-core PC (about 9 hours on the 4-core cloud machine). F games add about 15 minutes. The size is set by the main question: the paired interaction has a standard error of about 1 point at 6,000 boards, so a 95% range of about plus or minus 2 points.

**Measures (rules fixed before running).**
- Per board: the plan difference D = win(focused) - win(fill in), without trading and with it.
- **Main question (H1):** does trading favor focused more? The interaction I = mean(D with trading) - mean(D without). **Supported** if I's whole 95% range is above zero. **Rejected** (trading doesn't favor narrow openings by more than a small amount) if the whole range is below +2 points. Otherwise inconclusive.
- **H2:** without trading, fill in wins more than focused (mean D without trading below zero, whole range below zero). This checks the premise.
- **H3 (exploratory, not a pass/fail):** I is larger on boards where the resources focused skips are common (the plan's skipped resources have more board pips, added up, than those same resources average across the run's boards. Changed after the 40-board pilot and before the main run: comparing with the board's average per resource called ore and brick scarce on almost every board, because they have 3 hexes each instead of 4). Reported with both group sizes.
- Boards where both plans picked the same corner give D = 0 exactly; they're kept in the main average (the question is about the plans as rules) and also reported separately: how many, and I on the remaining boards only.
- 95% ranges for paired means: normal approximation on per-board differences (the same method as Run A).

**Checks before trusting the result.**
- Red's two setup corners are identical between the no-trading and trading games on every board, for each plan (as in Run A). If not, stop and find out why.
- Fill in's pair covers at least as many types as focused's on most boards (report the share); report which plan (roads or cities) focused chose, by count.
- Report average starting pips and types for each plan, so a gain can be told apart from simply having more pips.
- Every game has 4 players and exactly one winner. (The full checks in `src/catan/data/checks.py` need the move record, which this run doesn't save; the reviewer noted the gap, 2026-12-13.)

**Caveats to carry into FINDINGS.** Bots, not people. The trading model's acceptance rates are the project's settings. Opponents still open with F's variety formula, which may make the skipped resources easier or harder to buy than at a real table. The first pick is F's choice, which may itself lean toward variety.

## What's left to the builder

- Add the two plans as forced modes (second pick only) next to the existing ones in `src/catan/sim/forced.py`, with tests on known boards.
- A script like `scripts/gate1.py` that plays the 4 versions per board and writes one row per player per game with the version, the plan, red's corners, types and pips; resumable in chunks so it can run overnight.
- A report script for H1 to H3 and the checks.
- Where to run: Eyal's PC (faster; same results, shown 2026-12-10).
