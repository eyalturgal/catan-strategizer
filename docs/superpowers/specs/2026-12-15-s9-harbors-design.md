# S9: what is a harbor worth, and when? Design

**Date:** 2026-12-15. **Approved by Eyal:** 2026-12-15 ("Approve the design").

## Intent and why

S9 (`STRATEGY_LIBRARY.md`) claims: a 2:1 harbor pays only with 8+ pips of its resource (10+ for sheep); a 3:1 isn't worth giving up 2 pips; an opening harbor beats reaching one later. T4 (`TRADING.md`) claims harbors are worth less when players trade. Nothing in the project has measured any of it, and the bots can't show it on their own: Catanatron's scoring formula has no harbor term, so only 5.9% of bot players start on a harbor, against 17.5% of the 50 real games' players (`FINDINGS.md`, archetypes entry).

Eyal's view (2026-12-15, his points in short): a harbor "does not replace" production, and he would "never go port if I'm sacrificing so much"; it's "nice to have" and depends on the pips. With a lot of production, a 3:1 keeps it from being "wasted on 4-to-1 trades", and a big hand with only 4:1 is exposed to 7s. "Nothing replaces wheat": a harbor can't cover a missing resource you need all the time. Often you settle near a harbor and build a road to it rather than settle on it. He agreed to test it the way proposed below.

Why it matters: the Strategizer will judge openings by simulation with these bots. If harbors are worth real wins, bots that ignore them undervalue harbor openings, and the tool needs to know by how much.

## Goals, non-goals, anti-goals

- **Goals:** paired, controlled answers, with 95% ranges and sample sizes, to:
  - **Q1 (S9 claim 1):** what is a matching 2:1 worth, and does it pay only from 8+ pips of its resource?
  - **Q2 (S9 claim 2, Eyal's "it doesn't replace production"):** is sitting on a harbor worth the pips given up against the second settlement the bot would have picked?
  - **Q3 (Eyal):** is a 3:1 worth more the more the player produces?
  - **Q4 (T4):** are harbors worth less when players trade?
  - **Q5 (exploratory, Eyal's "nothing replaces wheat"):** does a harbor help less when the player has no wheat?
  - **How (exploratory):** do harbors cut cards lost to 7s and 4:1 trades?
- **Non-goals:** S9's third claim and Eyal's "build a road to the harbor": the bots never head for a harbor on purpose, so reaching one later can't be tested without a new harbor-seeking bot (a follow-up, S9b). A verdict for any single board.
- **Anti-goals:** reading one board or one game as evidence; presenting bot results as what wins against people; treating a harbor's worth to these bots as its full worth to a player who plans around it.

## Approaches considered

1. **Chosen (Eyal, 2026-12-15): same spot, different harbor, plus the bot's own pick.** Red's second settlement goes on a harbor spot; the game is replayed with that harbor's type swapped. Since nobody drafts by harbor, every settlement stays put and only the harbor differs, so the type's effect is measured at equal production. A fourth version lets red pick its second settlement as usual, which answers the table decision (harbor spot vs your normal pick).
2. **Harbor spot vs the best non-harbor spot only.** Closest to the table decision, but the two spots differ in pips, resources and room to expand, so a harbor's own worth can't be separated. Kept as the fourth version inside approach 1.
3. **Compare players who happened to start on harbors.** Rejected: only 5.9% of bot players do, and they differ in other ways.

## The design

**Who is forced, and how.** One player per game, red (as in Gate 1, Run A and T2). Red's **first** settlement is the bot's own choice. At red's **second** pick, from the corners still open:
- **Harbor versions:** the open harbor corner with the most pips (ties: more resource types, then the lower corner number). Roads and everything after setup are the bot's own play.
- **Own version:** the bot's own second pick, on the board as dealt.

**The harbor at red's spot, per version** (red's resources counted over both settlements):
- **Match:** the 2:1 for the resource red produces most (ties: the usual order wood, brick, sheep, wheat, ore)
- **3:1:** a generic harbor
- **Off:** the 2:1 for the resource red produces least, 0 pips where red lacks one (ties: same order). Close to having no harbor: red can only feed it from trades and steals

Each version is a legal board: red's spot trades types with the spot that holds the wanted type (for a 3:1, the lowest-numbered generic spot), so the board keeps its 4 generic harbors and one of each 2:1. No swap if red's spot already has the wanted type. **Skipped and counted:** boards where red's first settlement touches a harbor (a swap could change it), and boards with no harbor corner open at red's second pick.

**Finding red's spot before the swaps.** The harbor spot is only known once the draft reaches red's second pick. So for each board and condition, only the setup (the 8 placements) is first played on the board as dealt with the harbor-forcing red, which is fast; red's two corners and resources are read from it; then the three swapped boards are built and the full games played. Because the bots ignore harbors when drafting, the draft up to red's second pick is the same in every version; this is checked, not assumed. Also skipped and counted: boards where the match and off resources come out the same.

**Conditions.** Each version is played without trading (4 F bots) and with it (4 Traders at the human-like table, as in T2). Same game seed in all, so seat, dice, steals and deck are shared. Per board: 4 versions x 2 conditions = 8 games.

**Boards.** Fresh boards `generate_board(n)` for n = 9,000 to 14,999 (6,000 boards; Run A used 0 to 2,999, T2 3,000 to 8,999). Game seed 2,000,000 + n. A 40-board pilot first, for time, checks and how often games diverge.

**Size and time.** 48,000 games, 24,000 with Traders at about 11 core-seconds each: about 6 hours on Eyal's 12-core PC, plus about 30 minutes of F games. Overnight, resumable in chunks. The size is set by the pip bands of Q1 and Q2: a paired difference over 6,000 boards has a 95% range of about plus or minus 1.5 points, about plus or minus 3 within a band holding a quarter of the boards.

## Measures (rules fixed before running)

Per board and condition: D_match = win(match) - win(off); D_3 = win(3:1) - win(off); D_own_3 = win(own) - win(3:1); D_own_match = win(own) - win(match). Main condition: **with trading** (closest to real play); every result is also reported without trading. 95% ranges: normal approximation on per-board differences (as in Run A and T2).

- **H1 (Q1).** D_match where red has 8+ pips of the matched resource (10+ for sheep). **Supported** if its whole range is above zero. "Only from 8+": below the threshold, **holds** if D_match's whole range is below +2 points; **fails** if its whole range is above zero. Also reported in bands of red's pips of that resource: 4 or less, 5 to 7, 8 to 10, 11 or more.
- **H2 (Q2).** Pips given up = the own corner's pips minus the harbor corner's pips. S9's "a 3:1 isn't worth 2 pips" **holds** if D_own_3's whole range is above zero when 2 or 3 pips are given up; **fails** if it is below zero. Also reported for D_own_match, and for bands 1 or less, 2 to 3, 4 or more.
- **H3 (Q3).** D_3 in the top third of red's starting pips minus the bottom third. **Supported** if the whole range is above zero.
- **H4 (Q4).** For D_match and D_3: I = D(with trading) - D(without). **Supported** if I's whole range is below zero.
- **Exploratory, no pass/fail:** Q5 (D_match and D_3 split by whether red has wheat); red's cards discarded on 7s and bank trades at 4:1, 3:1 and 2:1 per version; which resources were matched.
- Several questions are asked at once, so an exploratory result is a lead, not a finding.

## Checks before trusting the result

- Red's two corners are identical in all harbor versions of a board, and red's first corner matches the own version. If not, stop and find out why.
- Red's spot holds the intended type in each version, and every board passes the board model's checks (`src/catan/board/board.py`).
- Report: boards skipped and why; how often red's own pick was itself a harbor corner; the average pips given up; how often match, 3:1 and off were already in place; which resources were matched.
- Every game has 4 players and exactly one winner.

## Caveats to carry into FINDINGS

Bots, not people. **The bots don't plan around harbors:** they use a harbor's rate when a trade helps their hand, but don't steer production or cities toward it, and opponents don't target the hex that feeds it. So this measures a harbor's worth to an opportunistic user; a player who plans around it may get more, and the robber may take more. A swap moves another harbor elsewhere, which can help an opponent. The forced harbor spots are coastal and often weak. The trading model's acceptance rates are the project's settings.

## What's left to the builder

- A harbor-forcing mode for red's second pick in `src/catan/sim/forced.py`, tested on known boards.
- A swap function (a board with red's spot given a wanted harbor type, still legal), tested.
- A script like `scripts/t2_openings.py`: plays the versions per board, writes one row per player per game with the version, condition, red's corners, the matched and off resources, pips given up, and red's discards and bank trades by rate (read from the game's action records); resumable in chunks; `--summary` for H1 to H4, the exploratory parts and the checks.
- Run on Eyal's PC.
