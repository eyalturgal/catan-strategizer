# Archetypes: group players by what they did early, then measure who wins. Design

**Date:** 2026-12-15. Phase 4's last real piece (`ROADMAP.md`: "Archetypes defined from what players actually did").

## Intent and why

The Phase 5 Strategizer will say "play this board as X". X needs evidence: which kinds of play exist, and how often each wins. Eyal chose (2026-12-15) to **let the data group players**, then name the groups after the closest known strategy (`STRATEGY_LIBRARY.md` section 2). This follows the project rule: named strategies label results, they never decide them.

How Eyal reads a strategy at a real table (2026-12-15, his words, shortened): "by their placements ... if I start on ore and wheat ... I know he's gonna play development cards ... 2 cities, maybe 1 more settlement ... If I see someone going heavy on one resource, maybe he's trying to go for the port." Then the early game confirms or changes it: knights toward Largest Army, a switch to roads when the chance opens, holding development cards early. "From placements until first objective ... until people are on like 3 to 4 points ... you should be able to tell by then what someone's probably gonna do." Strategies can also change later in the game.

## Goals, non-goals, anti-goals

- **Goals:** groups found by the data from each player's opening and early game; each group's size, profile, closest library name, and win rate with a 95% range, by seat, and within the same opening quality; a check that the groups are stable; the opening side checked against the 50 real games.
- **Non-goals (this round):** how players switch strategy later in the game (a second read at mid game is a follow-up); player skill (all bots play at one level); recommending a strategy for a board (Phase 5).
- **Anti-goals:**
  - **"Winners won":** describing players by how they ended. Only what they did up to the early read counts.
  - **Groups that are just "good opening vs bad opening":** win rates are also shown within the same opening quality.
  - **Treating bot habits as human strategy:** every result says it comes from bot games.

## Approaches considered

1. **Chosen: the data groups players** (clustering), named afterwards. Finds types we didn't expect; first machine-learning method in the project. Risk: some groups may be bot habits.
2. **Fixed rules** (for example "OWS" = mostly ore and wheat at the start and a city first). Easy to read, but finds only what we expected, and the rule decides the strategy, which the project's rule forbids.

## The design

**Data.** The recorded games with 4 Traders on Eyal's PC: `T_0_4000` and `T_4000_8000` (8,000 games, 32,000 player-games, trading at the open table). No new games: the analysis reads the saved tables (`turns`, `moves`, `cards`, `players`). If either batch is missing, the script says so and works with what is there.

**The early read (Eyal's "until 3 to 4 points").** For each player, the end of the first turn on which their **visible points reach 4** (their first objective done: two more settlements, a city, or a settlement plus Longest Road and so on). Visible points, because that's what the table sees. Players who never reach 4 visible points are counted and reported separately, not grouped (they almost all lose; grouping them would just mark "losers").

**What describes each player (all up to the early read only):**
- **Opening:** production of each of the 5 resources from the two setup settlements (pips), the harbor they touch (none, 3:1, or 2:1), how many resource types.
- **Early game:** settlements built, cities built, roads built, development cards bought, knights played, whether they hold Longest Road or Largest Army at that moment.
- **Early trading:** cards got and given per resource, from players and from the bank and harbors.
- **Not used to group:** how fast they reached 4 points, the seat, and anything after the early read. Speed and seat are reported alongside, since speed is close to "winning".

**Grouping.** Each description is scaled so no single measure dominates, then k-means sorts the players into k groups. k is chosen by the data from 3 to 8: the k whose groups come out the same when the method runs separately on the two batches (games 0 to 3,999 and 4,000 to 7,999). Measure: group the second batch's players twice, once with the groups found on the first batch (nearest group) and once with groups found on the second batch itself, and compare the two groupings with the adjusted Rand index (1 = identical, 0 = no better than chance). **Rule fixed before running:** pick the k with the highest index; the groups count as stable if that index is at least 0.8. If no k reaches 0.8, that is the finding, and the groups are reported as tentative.

**Naming.** Each group is described in plain words (its average opening and early game against the overall average), then given the closest library name (OWS / cities and development cards, wood-brick expansion, hybrid, harbor, development cards / Largest Army) or "unnamed" if none fits. The name is a label written after looking at the profile, and the profile is printed next to it.

**Evidence for each group:**
- size (players, share of all)
- win rate with its 95% range (a fair share is 25%)
- win rate by seat
- win rate within opening-quality bands (opening pips split into thirds), so a group's edge isn't just better spots
- how often each group reached 4 visible points, and on which turn on average (reported, not used to group)

**Real-game check (opening only).** The 50 Kaggle games record starting spots, not buildings. Each real player's opening is placed in the group whose opening is closest (using only the opening measures), and the real win rate per group is shown next to the bots'. Flagged: one recorder's games, 200 player-games, wide ranges.

**Output.** A script (`scripts/archetypes.py`) that prints all of the above. A FINDINGS entry, and an archetypes section in `STRATEGY_LIBRARY.md` with the evidence.

## Where it runs

Eyal's PC holds the 8,000 recorded games; regenerating them in the cloud takes about 3 hours. So: the code and its tests are built here (tests use a few freshly simulated games), pushed to GitHub, and the analysis itself runs on Eyal's PC from a local session (it takes seconds to minutes, no new games). Adds one library: scikit-learn, already planned in the stack (`CLAUDE.md`).

## What's left to the builder

- Reading the early read from the `turns` table and the matching rows of `cards` and `moves`.
- Feature scaling details (standard scores) and how to handle measures that are almost always zero (for example knights before 4 points).
- Seeds for k-means so the result repeats exactly.
