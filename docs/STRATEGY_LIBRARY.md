# Strategy Library

What strong players and published numbers say about Catan strategy, and how this project uses it. **Every entry is someone else's claim, not our finding**, labeled by how much it can be trusted. Our own results go in `FINDINGS.md`.

**Last updated:** 2026-12-01. Built from the research report `reports/Catan strategies and trading.md`, which has the full sources (links for every number below are there).

**How the tool uses this file** (see `DECISIONS.md`, 2026-11-30): strategy names are *captions* for plans that win in simulation, and the ideas below are *features* the bots weigh. Nothing here is a rule the tool follows.

---

## 1. Bottom line

- **No human data ranks the named strategies against each other.** Every "OWS beats wood-brick" claim is opinion, a cost model, or one championship game.
- **Expert opinion converges on a hybrid:** an ore-wheat core plus some wood or brick. Catan Trainer's placement engine picks that kind of first spot on 58% of 1,667 generated boards (the engine's opinion, not game results).
- **The only outcome data says: avoid clear mistakes; don't split hairs.** Bad openings lose 10 to 20 points of win rate, but the best and second-best openings win equally often. That's a threshold, not "more is always better".
- **Harbors, development cards and the robber are add-ons, not plans.** Apart from Largest Army and VP cards, none scores on its own; each pays only through a production core.
- **Most famous statistics are traps.** Win rates tied to VP cards, knights or late Monopoly are mechanical (those cards are points) or reverse-causal (the winner's last move).

## 2. The plans

| Plan | Needs from board and opening | Route to 10 points | Boards that favor it | Weaknesses, and how opponents counter |
|---|---|---|---|---|
| **Ore-wheat-sheep (OWS)**: cities and development cards | High-pip ore and wheat, ideally on one corner; a safe second spot; starting roads that can't be cut | 4 cities + Largest Army, or 2 early cities + knights + VP cards. The 2025 world final: 4 cities, 1 settlement, 1 VP card, finished on the 2:1 ore harbor | Open boards; ore scarce and you own the best of it | Boxed in, robber magnet, cuttable roads, still needs 4 to 6 wood and 4 to 6 brick over a game. Countered by robbing its ore or wheat, refusing it trades, cutting its roads |
| **Wood-brick**: expansion and Longest Road | Strong wood and brick, some wheat; room to expand; open ore and wheat within reach | 5 settlements + Longest Road is only **7 points**; the cheapest finish is 3 city upgrades (9 ore, 6 wheat) | Crowded boards; brick scarce and you hold it | Stalls at 7, lacks ore, Longest Road can flip in one turn. Countered by settling on its road, hoarding ore, blocking brick |
| **Hybrid** | One plan's core plus one hex of the other; five-resource spots only at very high pips | Flexible. The fastest modeled route: Longest Road + 3 cities + 2 card points | Average boards | Thin if pips are low |
| **Harbor** (add-on) | About 8+ pips of one resource for its 2:1 (10+ for sheep), harbor on an opening spot; or a 3:1 that costs at most 1 pip | Indirect: turns surplus into what's missing | One resource on high numbers beside its own harbor; tables that won't trade; 1v1 | Robber on the feeding hex; a stockpile invites Monopoly |
| **Development cards / Largest Army** (add-on) | Ore, wheat, sheep (one of each per card) | Largest Army (2 points, can be lost) + VP cards + cities | OWS-rich openings with few expansion spots | One card per turn, no production, the army can be overtaken |
| **Robber and blocking** (add-on) | Knights for extra robber moves; wood and brick to race for spots | Indirect: slows the leader; knights count toward Largest Army | Opponents relying on one wheat hex; crowded boards | Retaliation; becoming the target |

**Useful arithmetic** (from official costs and the deck; models, not game data):
- Wheat and ore sit inside every late-game purchase (city 3 ore + 2 wheat; development card ore + wheat + sheep; settlement includes wheat). A cost model rates them the most valuable cards (wheat 1.35, ore 1.33, wood and brick 0.78, sheep 0.76 per card), assuming no robber and no trading.
- A city on your best settlement is worth about your 3rd and 4th settlements combined, for about 5 cards instead of 12.
- Drawing a 3rd knight takes about **5.2 development cards (about 15.6 resources)** on average. Chance of at least 3 knights: 16% in 3 cards, 40% in 4, 62% in 5, 79% in 6, 90% in 7. With Largest Army that's about 5.2 resources per point, close to a city's 5.
- Harbor math: 8 surplus pips of one resource are 8 cards per 36 rolls, buying 2 cards at 4:1, about 2.7 at 3:1, 4 at 2:1.
- Scarcity: on 1,667 generated boards, brick was the scarcest resource on 40.1% and ore on 35.2% (the base game has only 3 of each).

**Where sources disagree:** OWS's first buys (development cards first, or two cities first); 6s and 8s (worth it, or diversity beats them); five-resource spots (a trap in 4-player, the ideal in 1v1); harbors (essential at top level, or no measured penalty without one); blocking (context-dependent, or mainly good for seat 1).

## 3. The opening checklist coaches teach

1. **Pips:** a first settlement of 10 to 13 pips, never under 10. Boards rarely offer more: the best first-pick spot has a median of 12 pips, the best spot left at the second pick about 10.
2. **Numbers:** 5 or 6 distinct numbers across both settlements is healthy, 3 is weak. One sanctioned duplicate: wheat and ore on the same number. Never both settlements on one red number.
3. **Resources:** a coherent pair (wood with brick, wheat with ore), and almost always wheat.
4. **Scarcity:** add up each resource's pips on the board. Take the scarce one if it costs about 1 pip of production; skip it if it costs about 3, and name a fallback.
5. **Exits:** before the first roll, know your next settlement spot, the two roads to it, and a fallback. A harbor two roads away is a future project, not something you own.
6. **Second settlement:** judge it by the starting hand: wood and brick give a road on turn one, ore-wheat-sheep a development card.
7. **Seat:** seat 4 places twice in a row, so it should pick a *pair*. Seats 1 and 2 should leave several acceptable second spots, because their second pick averages about 9 pips against 11 for the first.

The engine behind this checklist picks something other than the highest-pip spot on 40% of first picks: it's more than pip counting.

## 4. What the numbers actually show

**Catan Trainer's users** (Colonist 4-player games imported by a coaching tool's users; snapshot 2026-11-05: 431 games, 387 decided; the users win 42.1%, far above average, so they are stronger than typical players):

| Opening flag | Share of games | Win rate when flagged | Decided games | Approx. 95% range |
|---|---|---|---|---|
| None of the board's scarcest resource | 27.4% | 32.4% | 105 | 24 to 42% |
| No good harbor access | 9.1% | 45.2% | 31 | 29 to 62% |
| First settlement under 10 pips | 7.2% | 22.2% | 27 | 11 to 41% |
| No wheat | 6.3% | 28.6% | 21 | 14 to 50% |

- **The gradient:** first settlements the engine ranked best or 2nd to 3rd best won 46 to 48%; 4th or 5th best 38%; outside the top five 32%. A later snapshot (507 decided games) repeated it. So: good vs bad is a real gap of 13 to 15 points, best vs second-best is zero.
- **Caveats:** correlational (players who place well probably also play well), self-selected users, and the mistake labels come from the same engine being judged. Figures update weekly; always quote the snapshot date.
- **Newer snapshot and our check (2026-12-15):** the live file of 2026-12-09 has 761 games (691 decided, users win 38.4%). We rebuilt three of its mistakes in 8,000 bot games: a first settlement under 10 pips, no wheat and none of the scarcest resource all cost bots wins too (win rate with it divided by without: 0.79, 0.80, 0.66, against their users' 0.54, 0.58, 0.71; not clearly different given their small samples). Their users skip the scarce resource in 27% of openings, the bots in 10%. Full entry: "Catan Trainer comparison" in `FINDINGS.md`.

**The 41,310-game summary** (anonymous, unreviewed, no counts per group): seats won 24.91%, 24.95%, 25.18%, 24.95%, so seat order looks balanced. Its knight, VP card and Monopoly tables are traps (see section 1), and its "winners make losing trades" claim is mostly a statistical artifact (see `TRADING.md`).

**Luck caps what any game shows:** the median player in Colonist's top 100 wins only 35.3% of 4-player games, and strong league players report 35 to 41%. One game proves nothing.

### Archetypes in our bot games (2026-12-15)

**Our own result, not someone else's claim** (the one exception in this file, here because Phase 4 asks the library to hold archetypes with evidence; the full entry is in `FINDINGS.md`). The data grouped 30,869 players from 8,000 games of 4 Traders by what they had done by 4 visible points (k-means, stability 0.95 between the two batches; full entry in `FINDINGS.md`). Three groups, which line up with the plans above:

| Archetype | Closest plan above | Share | Win rate | Within the same opening pips |
|---|---|---|---|---|
| Cities first | Ore-wheat-sheep | 54% | 29.7% | best in every band (23% to 38%) |
| Roads and settlements | Wood-brick | 36% | 22.3% | below a fair 25% in every band |
| Development cards | Development cards / Largest Army | 10% | 18.1% | lowest, except at 22+ pips where it ties roads |

Evidence quality: large samples and stable groups, but **bot games** (the groups reflect the Trader's formula), the read at 4 visible points favors fast city starts (partly dice luck) and hides VP cards, and it is a correlation, not a test of choosing a plan. Used to caption results, as section 6 says, never to decide them.

**Checked against the 50 real games (2026-12-15):** placed by opening only, real players with an ore-heavy opening won 32.9% (70 players), wood-brick 22.4% (76), wheat-sheep 18.5% (54). Same order as bots placed the same way (28.8 / 22.3 / 22.5%), with no sign of a gap between the two; but 50 games are too few to show the groups differ on their own, and the one strong recorder in every game leans ore-heavy. The development card group can't be checked: an opening doesn't show it.

## 5. 1v1 is a different game

Colonist's ranked 1v1: 15 points, 9-card discard limit, balanced dice, Friendly Robber, almost no player trading. Buildings cap at 13 points (4 cities and 5 settlements, since an upgraded settlement's piece returns to your supply), so every win needs Longest Road, Largest Army or VP cards. Advice flips toward coverage (all five resources, or wood-brick-wheat-ore), harbors (a 3:1 stands in for a trading partner), and the robber on the opponent's only wheat. Don't import 1v1 advice into 4-player games.

## 6. How the tool uses this

- **Features for the bots and the Board Analyzer:** pips, number diversity, wheat, the scarce resource, harbor surplus, exits (open spots within 2 roads), starting hand.
- **Warnings with evidence:** the tool can flag the measured mistakes (under 10 pips, no wheat, missing the scarce resource), saying the evidence is correlational and from a small, strong sample, until our simulations measure them properly.
- **Ties are ties:** when openings are statistically tied, say so instead of ranking them.
- **Names last:** after simulation picks the plan, caption it with the closest name above.

## 7. Hypotheses to test in simulation

Full designs and sources are in the report, section "Twenty-nine hypotheses to simulate". Trading hypotheses (T1 to T14) are in `TRADING.md`.

| # | Hypothesis |
|---|---|
| S1 | A first settlement under 10 pips lowers win rate, and gains flatten above about 11 to 12 pips |
| S2 | No wheat costs wins at equal pips, unless a wheat harbor covers it |
| S3 | Missing the scarcest resource costs wins at equal pips, differently for brick and ore |
| S4 | At equal pips, 5 to 6 distinct numbers beat 3 to 4, and holding both a 6 and an 8 adds nothing |
| S5 | Hybrid OWS beats pure OWS and pure wood-brick on average boards; wood-brick wins on crowded or brick-scarce boards |
| S6 | Wood-brick reaches 7 points as fast as OWS but is slower from 7 to 10; early Longest Road or a 5th settlement lowers win rate |
| S7 | For OWS, two cities first vs development cards first: one is better |
| S8 | Expand early, balance mid, upgrade late beats always-expand and always-city |
| S9 | A 2:1 harbor pays only with 8+ pips of its resource (10+ for sheep); a 3:1 isn't worth 2 pips; an opening harbor beats reaching it later. **Tested 2026-12-16 (6,000 boards, bots):** a matching 2:1 pays from 8+ pips (+8.4 points) but also below (+4.9 at 5 to 7 pips), growing with every pip, so "only from 8+" fails. "A 3:1 isn't worth 2 pips" holds, more strongly: the bot's normal pick beat the 3:1 harbor corner by 13.3 points at 2 to 3 pips given up, mostly because a harbor corner touches 2 hexes at most. Reaching a harbor later is untested (needs a harbor-seeking bot, S9b) (`FINDINGS.md`, "What is a harbor worth") |
| S10 | Seats win within about 1 point of 25%, seat 4 varies most, and seat 4 gains from choosing a pair |
| S11 | The 1-to-2-knight dip is selection, and Largest Army is worth less than a flat 2 points because it can be lost |
| S12 | Monopoly right after your own roll, on what opponents hold, beats holding it |
| S13 | Robbing the leader's best hex beats most-pips and random targeting; switching from rivals to the leader at 5 points beats always-leader |
| S14 | Open spots within 2 roads after the draft predict how fast you reach your 4th settlement, and your win rate |
| S15 | (1v1) Five-resource or wood-brick-wheat-ore openings beat pure OWS without a harbor; wheat-first blocking beats highest-pip blocking |

**How big the tests must be:** telling a 30% win rate from 25% takes about **1,250 games per option**; 27% from 25% takes about **7,500**. Rotate seats, give each compared option the same boards and dice (so differences come from the decision, not luck), and drop options early once they're clearly behind.

**Before trusting any board verdict:** the bots must visibly react to board quality (better starts should win more). A study found weak bots showed no board effect at all.
