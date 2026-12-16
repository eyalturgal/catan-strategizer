# Findings

Every Lab result goes here: the question, the method, the answer, and the sample size. If the evidence is thin, say so.

## Template

```
### [Question]
- Date:
- Data: which games or simulations, how many, any filters
- Method: what was counted or simulated, in plain words
- Answer: the number(s), with an uncertainty range
- Sample size:
- Caveats: small slices, correlation vs causation, luck, player skill, bots vs humans
- What it means for play:
```

## Our results

### 50 real games: seat, skill, dice luck, and starting spots
- **Date:** 2026-11-29
- **Data:** "My Settlers of Catan Games" by Lumin (Kaggle, CC BY-NC-SA 4.0): 50 four-player games played on playcatan.com in 2014, all including the same person (the recorder). 200 player rows. Local copy in `data/raw/catanstats50/`
- **Method:** `scripts/catanstats50.py`. 95% ranges with the Wilson method. Chi-square tests for "is this spread bigger than chance?". A shuffle test within games: pretend a random player in each game was the winner, 20,000 times, and see how often the fake winners look as different as the real ones
- **Answers:**
  1. **Seat order:** seats 1 to 4 won 16%, 36%, 28% and 20%. That looks uneven, but equal seats would produce a spread this big 19% of the time. **No evidence that seat matters.** With 50 games each range is about ±12 points wide, so a small seat effect would be invisible
  2. **Skill:** the recorder won 25 of 50 (50%, range 37% to 63%), double the 25% an average player wins. **Skill matters**, or the opponents were weak
  3. **Dice:** 3,214 rolls match fair dice (a gap this big happens 50% of the time with fair dice). **But single games swing hard:** the share of 7s ranged from 5% to 27% of a game's rolls (expected 17%)
  4. **Starting spots, decision vs luck:**
     - Winners started with **20.8 pips** vs **19.8** for the other players. Fake winners show a gap that big only 0.2% of the time
     - Win rate by starting pips: **18 or less: 12%** (range 5% to 26%, 40 players); **19 to 21: 24%** (17% to 32%, 110 players); **22 or more: 38%** (26% to 52%, 50 players)
     - Winners' starting numbers also came up **4% more often than expected**; everyone else's came up as expected (fake winners do that 3% of the time)
     - Rough size of each: the better pick was worth about 1 pip, the dice luck about 0.8 pip (4% of ~21 pips)
  5. **A trap:** winners collected 62 cards from production over the game vs 48 for others. That's mostly a *result* of winning (winners build more, and every building produces), not a cause
- **Sample size:** 50 games, 200 players. Small: every range above is wide
- **Caveats:** one person's games. Half the winners are the recorder, who also picked slightly better spots (20.8 pips vs 19.7), so skill and starting spots are tangled: correlation, not proven cause. Without the recorder (the 25 games someone else won), the pattern is weaker but the same: 20.4 vs 19.5 pips, luck +3% vs -1%. Players from 2014 playcatan.com, skill unknown; how that site built boards is unknown
- **What it means:** at the start, both the decision (more pips) and luck (your numbers rolling) went with winning, by similar amounts. Seat order: no evidence either way at this size. Real but small evidence, to be checked against simulation and any bigger dataset

### Colonist builds boards with the official spiral
- **Date:** 2026-11-29
- **Data:** 4 Colonist boards from Eyal's screenshots (`data/raw/screenshots/`, transcribed in `src/catan/board/examples.py`)
- **Method:** `scripts/check_colonist_screenshots.py` tries all 12 spiral setups (6 starting corners x 2 directions) with each board's own desert. Harbors checked by eye against the 9 standard spots (`docs/BOARD_SETUP.md`)
- **Answer:** **4 of 4 boards match the official spiral exactly, all 18 numbers.** Harbors are on the 9 standard spots in all 4, with shuffled types. The starting corner varies (left corner 3 times, upper right once), and so does the direction (3 clockwise, 1 counterclockwise)
- **Sample size:** 4 boards. Small, but an exact match is decisive: a random arrangement of tokens matches a spiral with odds of about 12 in 25 trillion
- **Caveats:** only 2 of the 6 possible starting corners seen so far. The harbor check was visual
- **Supporting evidence (2026-11-30):** Colonist's store sells a separate "Base Random" map, described as the classic base map with no fixed numbers, which implies the regular base map's numbers are fixed (the spiral order)
- **Update (2026-11-30):** a 5th screenshot also matches exactly, starting at a third corner (upper left), counterclockwise. Now 5 of 5 boards, 3 of 6 starting corners seen, both directions
- **What it means:** on Colonist, number layouts have a fixed structure. The center is an 11 unless the desert is there. The 2 and 12 are always on the coast. Of the four 6s and 8s, three are on the coast and one is inside, and they never touch. The tool can build real Colonist boards and rely on this structure

### Does the official spiral explain "3 red numbers on the coast, 1 inside"?
- **Date:** 2026-11-29
- **Data:** simulated board setups, no game data. (a) Every possible official-spiral setup: 6 starting corners x 2 directions x 19 desert spots = 228. (b) 200,000 boards with fully random tokens, redealt until no red numbers touch (the rulebook's alternative). Fixed random seed, so it's repeatable
- **Method:** `scripts/spiral_vs_random.py`. For each board, count red numbers (6 and 8) on the coast, the inner ring and the center; check whether reds touch, where the 2 and 12 are, and what's in the center
- **Answer:**
  - Official spiral: 228 of 228 setups have 3 reds on the coast and 1 in the inner ring, none touching. The 2 and 12 are always on the coast. The center is always an 11 or the desert
  - Fully random: the same red pattern in 39.4% of boards. 2 and 12 both on the coast: 34.5%. Center an 11 or the desert: 15.9%
- **Sample size:** all 228 spiral setups (exact, not a sample); 200,000 random boards (luck moves these percentages by about ±0.2 points)
- **Caveats:** this shows what each method *would* produce, not what Colonist *does*. Eyal's pattern is from memory, not a count. The comparison assumes Colonist's alternative would be the rulebook's random method
- **What it means:** Eyal's pattern is exactly what the official spiral guarantees and only a 39% coin flip under random placement. 10 boards in a row by chance: about 1 in 11,000. So the spiral is the leading hypothesis, to be checked on his screenshots (predictions in `docs/BOARD_SETUP.md`). **Update, same day: confirmed on 4 of 4 screenshots (entry above).** If it holds, Colonist number layouts are far less random than they look: the center is nearly always a weak 11, and the coast always holds both 8s, a 6, the 2 and the 12

### Catanatron's bots in 4-player games: speed and strength
- **Date:** 2026-12-07
- **Data:** simulated games, Catanatron 3.3.0 (GitHub commit ecf9311, pinned in `requirements.txt`), Catanatron's own random boards, its default rules (10 points, discard above 7, no friendly robber). Bank and harbor trades only. Bots: F (value function: scores each possible move with a formula, looks 1 move ahead), AB (AlphaBeta: looks 2 moves ahead, averaging over dice rolls), AB:1 (AlphaBeta looking 1 move ahead), SAB (AlphaBeta that only looks within its own turn), MCTS and G (both judge moves by playing random games to the end), plus three weak bots (R random, W weighted random, VP grabs points)
- **Method:** `scripts/bot_benchmark.py` and `scripts/bot_benchmark_summary.py`. Catanatron shuffles the seats every game. Strength: either one bot against three copies of F, or four different bots at one table; a bot as good as its opponents wins 25%. Speed: thinking time per decision and per game, measured while 4 runs shared a 4-core cloud computer (a computer working alone will be somewhat faster). Runs, all replayable from their seeds: `ab_vs_3f` (seeds 40000 to 40349: AB F F F, run as 250 + 100 games), `mixA`/`mixB` (seeds 20000 to 20149 and 30000 to 30149: AB SAB AB:1 F)
- **Answers:**
  1. **Speed (thinking time per player per game):** F 0.18 s, AB:1 0.31 s, AB 6.1 s, SAB 6.0 s. A game of 4 F bots takes 0.8 s; a game of 4 AB bots about 25 s (measured 18 to 49 s). MCTS: 40 to 77 s per game and very long games (150 to 250 turns, a sign of weak play; 2 games timed). G: 1.4 to 21 s per single decision, so minutes per game (6 decisions timed). The slowest single AB decision was 4.6 s, well under AlphaBeta's 20-second cutoff, so its results don't depend on the computer's speed
  2. **AB against three F bots:** AB won **36.9%** of 350 games (95% range 32.0% to 42.0%); the F bots won 21.0% each. AB is clearly stronger than F
  3. **Four different bots at one table (300 games):** AB **34.7%** (29.5% to 40.2%), SAB 25.0% (20.4% to 30.2%), AB:1 20.3% (16.2% to 25.2%), F 20.0% (15.9% to 24.9%). Same order: AB first; AB:1 and F tied
  4. **Weak bots:** in 600 games with R, W, VP and F at one table (seeds 10000 to 10599), F won 99.0% (97.8% to 99.5%); the other three together won 6 games
- **Sample size:** 350 games for point 2, 300 for point 3. Ranges of about ±5 points
- **Caveats:** bots against bots, bank trades only: says nothing yet about how either bot does against humans. Catanatron's published leaderboard is 1v1 with few games; this is the first 4-player comparison we know of. F's formula watches only one opponent (the next player); AB assumes every opponent plays against it and counts cards perfectly (`TRADING.md` 7a). Timing depends on the computer
- **What it means:** the choice of main bot is a real trade-off: AB is clearly stronger but about 30 times slower. At these speeds, 1,250 games (enough to see a 5-point difference) take about 5 minutes with 4 F bots and about 2 hours with 4 AB bots on a 4-core computer

### Gate 1: do the bots react to the quality of their opening?
- **Date:** 2026-12-08
- **Data:** 1,000 Colonist-style boards (`generate_board(n)`, n = 0 to 999), each played twice by 4 F bots: once with red forced into a strong opening, once into a weak one, with the same seat and the same dice (game seed 2,000,000 + n). Bank and harbor trades only (`SIMULATION.md`)
- **Method:** `scripts/gate1.py data/sim/gate1_F_0_1000.parquet 0 1000 F`. At each of its two setup picks, red takes, from what is still open: **strong** = the corner with the most pips; **weak** = a below-average inland corner (two thirds of the open inland corners are better). Everything else is the bot's own play (`src/catan/sim/forced.py`). Because each board is played both ways with the same dice, the difference in wins is caused by the opening alone (a paired, controlled test). Pass rule, set before running: a gap of at least 5 points with its 95% range above zero
- **Answer: PASSED.** Red started with 21.6 pips (strong) vs 15.8 (weak) and won **20.3%** (17.9% to 22.9%) vs **4.7%** (3.6% to 6.2%): a gap of **15.6 points** (95% range 12.8 to 18.4). On 189 boards only the strong version won, on 33 only the weak one, on 778 both ended the same way. The gap holds in every seat
- **A second result (a lead):** the "most pips" opening won only 20.3%, **below the fair 25%** an ordinary F player gets at the same table (its whole range sits below 25%). F's own openings give up about 1.6 pips (20.0 on average) but cover more resources: 4.7 of the 5 types on average vs 3.7 for "most pips", wheat 96% vs 80% of the time, ore 89% vs 64%. Against these bots, **chasing pips alone loses to a balanced opening**
- **Sample size:** 1,000 boards, 2,000 games
- **Caveats:** bots, not people, no trading. The weak opening is still a legal, plausible one (an inland spot), but nobody is forced to take it in a real game. The second result compares the forced player with ordinary F players, not two versions of the same player, and F's own formula rewards resource variety, so some of the advantage may be F's style (a bot fingerprint)
- **Recheck with AlphaBeta bots (passed):** the first 200 of the same boards, all four players AlphaBeta (`scripts/gate1.py data/sim/gate1_AB_0_200.parquet 0 200 AB`, 34 minutes on 4 cores). Strong **18.0%** (13.3% to 23.9%) vs weak **6.0%** (3.5% to 10.2%): a gap of **12.0 points** (95% range 5.7 to 18.3). F on those same 200 boards: 20.5% vs 3.5%, a gap of 17.0. The "most pips" opening again won less than a fair 25% (its whole range sits below). Note: AlphaBeta scores the positions at the end of its look-ahead with F's formula, so this recheck is a stronger player with the same sense of value, not a fully independent one
- **Larger run, and with trading (2026-12-12):** on 3,000 boards the gap is 13.5 points (12.0 to 15.1), and it holds with player trading on (entry "Openings with trading on" below)
- **What it means:** the bots respond strongly to their opening, so simulation can judge openings: the gate for the Strategizer is open. For play: a weak opening is very costly (among these bots it cuts the win rate from the 25% an ordinary opening gets to under 5%), and "take the most pips" is not the best rule. It supports the project's approach of judging real options by simulation instead of by a fixed rule

### Does seat order matter? (first Lab question from simulation)
- **Date:** 2026-12-08
- **Data:** 4,000 simulated games, 4 F bots, Colonist-style boards from our generator (game n: board `generate_board(n)`, game seed 1,000,000 + n, n = 0 to 3,999). Bank and harbor trades only. How simulations work and their limits: `SIMULATION.md`
- **Method:** `scripts/sim_batch.py data/sim/batch_F_0_4000.parquet 0 4000 F F F F`, then `scripts/sim_vs_real.py`. Two tests: (a) are the 4 seats unequal at all (chi-square), (b) do earlier seats win more (the average seat of the winner, 2.5 if seats are equal). Test (b) was chosen because of a lead from an earlier, separate run (the entry below), so this batch is a fresh check of a stated direction, not a search through many possibilities
- **Answer:** seats 1 to 4 won **26.2%, 25.5%, 24.7%, 23.6%** (each about ±1.4 points). (a) Equal seats would spread this much 13% of the time: no clear evidence of *some* difference. (b) The winner's seat averages 2.458 instead of 2.5; a tilt this big toward early seats happens 1.8% of the time with equal seats. So among these bots, **earlier seats win slightly more: about 2.6 points from first to last seat**. The earlier run on Catanatron's own boards leaned the same way
- **Compared with:** the 50 real games (16 / 36 / 28 / 20%: too few games to see anything this small, each seat ±12 points) and the 43k-game claim (24.9% to 25.2%, about ±0.4 points: no seat effect among online players)
- **Sample size:** 4,000 games
- **Caveats:** bots, not people, and no player trading. A 2.6-point gap is small: it takes a few thousand games to see it at all (about 3,000 for this tilt to stand out), and Colonist's own 41,000-game numbers show nothing. A likely mechanism, not tested: F picks its spots greedily, so the first picks get the best spots, and these bots don't make up for it later the way people might (trading, targeting the leader). **Not yet rechecked with AlphaBeta:** a tilt this small needs thousands of games, which takes hours with AlphaBeta
- **With trading (2026-12-12):** among 4 Traders on the same games the tilt held and grew (28.0% for seat 1 down to 22.6% for seat 4), so among these bots trading does not make up for it (entry "Four trading bots on 4,000 games" below). **But on 4,000 fresh games (Run E) the F bots showed no seat edge at all** (winner's seat 2.493, p 70%); over all 8,000 F games, 25.7% to 24.1% from seat 1 to seat 4, p 5.2%. The tilt without trading is smaller than this entry first reported and may be close to nothing (entry "Seat order with trading, on 4,000 fresh games")
- **What it means for play:** seat order barely matters. Among bots, seat 1 has a tiny edge; among online players, none was found. Don't let your seat change your plan much; the board and your picks matter far more

### Bots vs real games on Colonist-style boards
- **Date:** 2026-12-08
- **Data:** the same 4,000 simulated games (4 F bots, Colonist-style boards) and the 50 real games (`FINDINGS.md` 2026-11-29)
- **Method:** `scripts/sim_vs_real.py data/sim/batch_F_0_4000.parquet`
- **Answers:**
  1. **Game length:** 84.3 dice rolls per game (median 83) vs 64.3 in the real games: bot games run about 30% longer, as on Catanatron's own boards. Expected: these bots never trade with each other, so they wait longer for the cards they need
  2. **Dice:** 7s came up on 16.7% of 337,193 rolls, exactly the fair-dice rate: our dice work
  3. **Starting pips:** winners started with 20.2 pips vs 20.0 for the others (real: 20.8 vs 19.8)
  4. **Win rate by starting pips:** 18 or less: **19.9%** (2,684 players, range 18.5% to 21.5%); 19 to 21: 25.6% (10,578 players); 22 or more: **27.6%** (2,738 players, 26.0% to 29.3%). Real games: 12%, 24%, 38%
- **Sample size:** 4,000 games, 16,000 players; the real side has 50 games, 200 players
- **Caveats:** a correlation: players choose their own starts. In the real games, the stronger player also picked better spots, so part of the real 12%-to-38% gap is skill, not spots (noted in the 2026-11-29 entry). The real ranges are wide (12%: 5% to 26%; 38%: 26% to 52%), so the two only clearly differ at the extremes
- **What it means:** the bots' games look like real games in the basics (fair dice, similar starting pips) but run longer, and a good start helps these bots less than it seemed to help people: about 8 points from weak to strong starts, vs 26 in the small real sample. Gate 1 (the controlled test) tells whether the bots respond to their opening at all

### First look at bot games: length, seats, starting pips (4 F bots)
- **Date:** 2026-12-07
- **Data:** 1,000 simulated games, Catanatron 3.3.0, four copies of its value-function bot (F), on Catanatron's own random boards (official spiral, but always started from the same corner, unlike Colonist). Seeds 50000 to 50999. Bank and harbor trades only: these bots never trade with each other
- **Method:** `scripts/bot_benchmark.py` (run: `data/sim/benchmarks/ffff.jsonl 50000 1000 F F F F`), summarized by `scripts/bot_benchmark_summary.py`. Each game replays exactly from its seed. 95% ranges by the Wilson method
- **Answers:**
  1. **Game length:** 84 dice rolls per game on average (median 83), against 64 in the 50 real games. Bot games run about 30% longer, which fits bots that never trade with each other
  2. **Seat order:** seats 1 to 4 won 27.2%, 27.5%, 22.2% and 23.1% (each about ±2.7 points). Equal seats would spread this far apart about 3% of the time (chi-square 9.0, 3 degrees of freedom). So the first two seats *may* have a small edge among these bots. A lead, not a finding: it gets checked in Phase 2's seat question with 4,000 games on Colonist-style boards
  3. **Starting pips and winning:** winners started with 20.1 pips vs 19.9 for the others (real games: 20.8 vs 19.8). Win rate by starting pips: 18 or less: 20.0% (676 players, range 17% to 23%); 19 to 21: 24.7% (2,660 players, 23% to 26%); 22 to 24: 31.1% (656 players, 28% to 35%); 25 or more: 8 players, too few to say. Real games: 12%, 24%, 38% (22 or more)
- **Sample size:** 1,000 games, 4,000 players
- **Caveats:** bots, not humans, and no player trading. Catanatron's boards differ from Colonist's in where the number spiral starts. Point 3 is a correlation: bots chose their own starts, and a bot that picks a better start may also play better; the controlled test is Gate 1. The real-game comparison rests on 200 players, so its ranges are wide (12%: range 5% to 26%; 38%: range 26% to 52%)
- **What it means:** the bots do respond to the quality of their start, in the right direction but more weakly than people do. A promising early sign for Gate 1, not a pass

### Does recording every move change the games? (Phase 3 check)
- **Date:** 2026-12-10
- **Data:** Phase 2's 4,000 games (4 F bots, games 0 to 3,999, Colonist-style boards), played again with the Phase 3 recorder on, as batch `F_0_4000`
- **Method:** `scripts/sim_batch.py F_0_4000 0 4000 F F F F`, then `scripts/sim_vs_real.py F_0_4000`, compared number by number with the 2026-12-08 entries above
- **Answer:** **identical.** 337,193 dice rolls (84.3 per game, median 83), 7s on 16.7% of them; seats won 26.2%, 25.5%, 24.7%, 23.6% (chi-square 5.63, winner's seat averaging 2.458); winners started with 20.19 pips vs 19.95; the pip groups hold the same 2,684, 10,578 and 2,738 players with the same win rates. A single changed bot decision would almost surely have changed the roll total
- **Sample size:** 4,000 games, 16,000 players
- **Caveats:** this proves the recorder doesn't change the games and that the games replay exactly on this computer (12 cores; Phase 2 ran on 4). It says nothing new about Catan
- **What it means:** every Phase 2 finding still stands, and from now on every game's full record (1.3 million moves, 1.8 million card changes for these 4,000 games) is kept. The tables load in under a second, and the summaries rebuild from the record in about 11 seconds

### How often does Catanatron's win rule pick a different moment than the official rule?
- **Date:** 2026-12-10
- **Data:** the same 4,000 games (batch `F_0_4000`)
- **Method:** found by the Phase 3 checks. Counted the games whose winner is not the player whose turn it was, and the games where two players end with 10 points
- **Answer:** **15 of 4,000 games, 0.38% (range 0.23% to 0.62%).** In all 15, the player whose turn it was built a settlement that cut another player's road; Longest Road passed to a third player, who reached 10 points on someone else's turn, and Catanatron ended the game there. In one of them (game 1001220) the player whose turn it was reached 10 with the same settlement, so the game ended 10 to 10, and Catanatron named the later seat, which happened to be the player whose turn it was
- **Sample size:** 4,000 games
- **Caveats:** under the official rules (`RULES.md` section 6) the off-turn player would win at the start of their own next turn, unless the player whose turn it is reached 10 first. So the official winner differs only in some of these 15 games, and the true effect on any result is smaller than 0.4%
- **What it means:** a known rule difference, now measured: too rare to matter for any result so far. Worth knowing as a Catan rule: cutting a road can hand Longest Road, and the win, to a third player

### How well can a player track the other hands from public information? (Phase 4)
- **Date:** 2026-12-11
- **Data:** 50 games of 4 Traders (games 0 to 49, Colonist-style boards, starting dials). Each Trader tracks all three opponents after every move: 253,980 checks in all
- **Method:** `scripts/tracker_accuracy.py 0 50`. The tracker (`src/catan/sim/tracker.py`) sees only what Colonist shows: dice payouts, builds, purchases, bank and player trades, discards, Monopoly, Year of Plenty, and hand sizes. The one hidden thing is a robber steal between two other players: the tracker sees a card move but not its type, and spreads it by the victim's known cards (a victim holding 2 brick and 1 ore gives "2/3 brick, 1/3 ore"). The script compares each estimate with the real hand, which only it can see. The tracker also says when it is **certain** (no unseen steal has left more than one possible card type)
- **Answer:**
  - The estimate was **exactly right 65.3%** of the time
  - The tracker was certain on **24.1%** of checks, and **right on 100.0%** of those
  - When not certain, it had on average **0.48 cards** in the wrong place
- **Found and fixed on the way:** at first "certain" was right only 99.6% of the time. Two half-card guesses (for example "1/2 brick" from each of two steals) can add up to a whole card that isn't really there. The tracker now remembers that a guess was made, instead of judging certainty from whole numbers (test `test_two_half_cards_do_not_make_a_known_card`)
- **Sample size:** 50 games, 253,980 checks
- **Caveats:** the games are between Traders, which trade a lot, so cards move often and in the open. Unseen steals spread doubt to the thief too (the thief's hand is now unsure as well). A human who counts cards can do this too, but most don't
- **What it means for play:** from public information alone you can know another player's exact hand a quarter of the time, and be within about half a card the rest of the time. Only steals between other players hide anything. This measures how *accurate* counting can be, not how much it helps you win (not tested yet). The plausible use: knowing who holds what you need, so your offers go to the right player

### Quick Gate 2 with the starting dials (a first check that trading works)
- **Date:** 2026-12-11
- **Data:** games 310,000 to 310,999 (1,000 games each, fresh game numbers), open table, starting dials `T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)`
- **Method:** `scripts/sim_batch.py` for batches `G2pre_F` (F, T, T, T) and `G2pre_A` (`T(max_offers=0)`, T, T, T), then `scripts/gate2.py G2pre_F G2pre_A`. F never offers and rejects every offer but still uses the bank and harbors. `T(max_offers=0)` answers offers with the Trader's judgment but never makes one. Catanatron shuffles the seats every game. All table checks passed
- **Answer:** **passed.** The never-trader F won **16.2%** (162 of 1,000, range 14.0% to 18.6%), entirely below 20%. The accept-only bot won **22.5%** (225 of 1,000, range 20.0% to 25.2%), between F and 25%. Games had **11.0 and 16.0 player trades** each; 16.7% and 31.8% of answers to offers were "accept". Games took **77.6 and 74.2 rolls**, down from 84.3 without player trading (real games: 64.3)
- **Sample size:** 1,000 games per batch
- **Caveats:** bots, not people. A first check only: the official Gate 2 used 2,000 other games (below) and found the never-trader at 14.5% and the accept-only bot at 19.3%
- **What it means:** the trading layer works the way trading works at a real table: refusing to trade costs a lot, about 9 points of win rate (from a fair 25% to 16%), and trading only when asked costs a little

### Tuning the Trader's dials from game outcomes
- **Date:** 2026-12-11
- **Data:** 21,000 tuning games (2 rounds of 13 candidates plus a baseline each) and 4,000 held-out games, all with 4 Traders on Colonist-style boards, open table. Tuning games 100,000 to 100,999; held-out games 200,000 to 201,999, never used in tuning. 6.8 hours on 12 cores
- **Method:** `scripts/tune_trader.py`, results saved in `data/tuning/2026-12-11_132735.json`. A **paired comparison**: each candidate setting plays one seat against three Traders with the current best dials; then the current best plays that same seat on the same boards with the same dice. The difference in wins, game by game, comes from the dials, not from luck. One dial at a time, 2 to 3 values each (caution 0, 0.5, 2; push 0, 1; desperation 0, 1; min_value 1, 5; max_offers 1, 3; team_up 0, 1), two rounds: 500 games per candidate, then 1,000. **Rule fixed before running:** keep a change only if its whole 95% range is above zero
- **Answer: no change was kept; the starting dials stay.** Round 2, change in the candidate's win rate against the starting dials, in percentage points:

  | Change | Win rate | Difference | 95% range |
  |---|---|---|---|
  | caution 2 (wary of anyone near my score) | 18.5% | **-9.2** | -11.8 to -6.6 |
  | min_value 5 (only big gains) | 19.4% | **-8.3** | -10.8 to -5.8 |
  | min_value 1 (small gains too) | 29.1% | +1.4 | -0.0 to +2.8 |
  | max_offers 1 | 26.4% | -1.3 | -2.9 to +0.3 |
  | team_up 1 | 28.5% | +0.8 | -0.6 to +2.2 |
  | push 0 | 27.0% | -0.7 | -2.0 to +0.6 |
  | desperation 1 | 27.0% | -0.7 | -1.9 to +0.5 |
  | caution 0, caution 0.5, push 1, desperation 0, max_offers 3, team_up 0 | 27.3% to 28.1% | -0.4 to +0.4 | all include zero |

  The starting dials in the same seat won 27.7% of those 1,000 games
- **Held-out check:** final dials against starting dials on 2,000 fresh games: **exactly 0.0** (both won 23.7%). Expected: the final dials *are* the starting dials, and games replay exactly. It only confirms that games replay exactly, so the same setting in the same seat gets the same result; it says nothing about whether the tuning overfitted, because nothing was kept
- **Two things that look like findings but aren't:**
  - In round 1, push 0 and max_offers 1 had ranges entirely below zero. With 1,000 games both moved toward zero, and their ranges now include it. With 13 candidates per round, one or two short ranges missing zero by luck is expected. This is why the rule asks for the second, larger round
  - min_value 1 was slightly ahead in both rounds (+1.6, then +1.4), with its range just touching zero. Not kept: the rule was fixed in advance, and round 2 reused round 1's 500 games, so the two rounds aren't independent. A candidate for a separate test on fresh games
- **Why the starting seat won 27.7%, not 25%:** luck in these 1,000 games (range about 25.0% to 30.6%); on the 2,000 held-out games it won 23.7%. The paired comparison cancels this out, because the candidate and the baseline played the same games
- **Sample size:** 500 or 1,000 games per candidate, 13 candidates per round; 2,000 held-out games
- **Caveats:** bots, not people, on an open table (a Trader accepts every offer its judgment approves). One dial at a time, so pairs of dials that only help together would be missed. The grid is coarse. The scores come from F's formula, so "good trade" means good by F's sense of value. Tuning ran on the code before the review fixes (commit d468233); the one fix that touches the open table changes about 1 offer in 25 games, and no desperation setting made a difference, so the results stand
- **What it means for play:** two lessons are solid. Refusing to trade with anyone near your own score is costly (about 9 points of win rate), and so is holding out for big gains: a trade that helps a little is worth making. Everything else in the grid made little difference among these bots

### Gate 2: does the trading layer pass calibration? (official run, T1)
- **Date:** 2026-12-11
- **Data:** games 300,000 to 301,999 (2,000 games per batch, never used in tuning), Colonist-style boards, the tuned dials (the starting ones, entry above), code after the review fixes (commit d468233). Four batches, all table checks passed, no game hit the turn limit:
  - `G2_F`: F among three Traders, open table
  - `G2_A`: an accept-only Trader (`max_offers=0`) among three Traders, open table
  - `G2_F_human`, `G2_A_human`: the same at the human-like table (an offer the Trader's judgment approves is accepted 72% of the time if it brings the player closer to a settlement or a city by F's own measure, 22% otherwise)
- **Method:** `scripts/sim_batch.py` for each batch, then `scripts/gate2.py G2_F G2_A` and `scripts/gate2.py G2_F_human G2_A_human`. F never offers and rejects every offer, but still uses the bank and harbors. Catanatron shuffles the seats every game, so the odd bot sat in each seat about 500 times. Baseline: 4 F bots without player trading win 25% each (`F_0_4000`). **Pass rule, fixed in the design before any run:** the never-trader's whole 95% range below 20%, and the accept-only bot between the never-trader and 25%
- **Answer: PASSED at both tables.**

  | Table | Never-trader (F) | Accept-only | Each full Trader | Player trades per game | Offers accepted | Rolls per game |
  |---|---|---|---|---|---|---|
  | Open | **14.5%** (13.0% to 16.1%) | **19.3%** (17.6% to 21.1%) | 28.5% / 26.9% | 10.9 / 15.6 | 17.2% / 32.0% | 76.9 / 74.0 |
  | Human-like | **15.7%** (14.1% to 17.3%) | **20.4%** (18.7% to 22.2%) | 28.1% / 26.5% | 8.9 / 12.9 | 12.3% / 21.9% | 77.9 / 75.1 |

  (Two numbers in a cell: the batch with F, then the batch with the accept-only bot.) Without player trading, games take 84.3 rolls; real games 64.3
- **By seat** (never-trader): 17.7%, 13.6%, 12.1%, 14.7% in seats 1 to 4 at the open table; 16.7%, 14.7%, 13.4%, 17.8% at the human-like table; about 500 games and ±3.2 points each. No clear pattern beyond the small seat-1 edge among bots found earlier
- **An earlier run, before the review fixes:** these same games were first played with two bugs. At the human-like table the 72% applied only when a trade let the player afford a new build, so offers were accepted about half as often as designed. And a desperate 2-for-1 was checked as if giving one card, so about 1 in 7 of them left the offerer still short (about once in 25 games). That run gave almost the same open table (14.4% and 18.9%), but at the human-like table only 6.0 and 8.8 trades per game and a never-trader at 18.1% (16.5% to 19.9%, a thin pass). With the design's measure, trades went up by about half and the never-trader fell to 15.7%: **the more a table trades, the more it costs to sit out**
- **Compared with the research:** in the Edinburgh study behind `TRADING.md`, a never-trader won 12.7% and an accept-only bot 16.2%. Ours are about 2 and 3 points higher at the open table (14.5% and 19.3%), and about 3 and 4 points higher at the human-like table, where fewer trades happen. Same pattern, somewhat smaller effect
- **Sample size:** 2,000 games per batch, 8,000 in all
- **Caveats:**
  - How clearly the human-like table passes depends on how willing it is to trade: it passes clearly now (range ends at 17.3%), but the buggy run with half the acceptances only just passed
  - The accept-only bot won 19.3% here and 22.5% in the quick check on 1,000 other games (range 20.0% to 25.2%). The ranges overlap, but the gap shows a single 1,000-game number can be off by 2 to 3 points
  - Bots, not people. The human-like table borrows its acceptance rates from a 49-player lab study, not from Colonist. No table talk, promises or grudges
  - Games got shorter with trading (74 to 78 rolls instead of 84), but are still longer than real games (64): our bots trade less, or less well, than people
- **What it means:** the gate is open: the trading layer behaves the way trading does at a real table, so board verdicts can now be run with trading on. For play: **not trading is expensive.** A player who never trades wins about half as often as one who trades actively (15% vs 28% at both tables). Only answering others' offers recovers part of it. Making your own offers is where most of the value is

### Openings with trading on: does a good opening still matter? (Run A)
- **Date:** 2026-12-12
- **Data:** 3,000 Colonist-style boards (`generate_board(n)`, n = 0 to 2,999), each played twice as in Gate 1: red forced into the strong opening (most pips), then the weak one (a below-average inland corner), same seat and game seed (2,000,000 + n). Three sets: 4 F bots (no player trading), 4 Traders at the open table, 4 Traders at the human-like table. 18,000 games. Red's two openings were identical in all three sets on every board, so only the trading differs
- **Method:** `scripts/gate1.py` for each set (`data/sim/gate1_F_0_3000.parquet`, `gate1_T_0_3000`, `gate1_Thuman_0_3000`), then `scripts/trading_openings.py`. Rules fixed before running: `docs/superpowers/plans/2026-12-12-lab-runs.md`. **Replay check passed:** F on boards 0 to 999 reproduced the 2026-12-08 Gate 1 exactly (20.3%, 4.7%; 189 boards only strong won, 33 only weak, 778 the same)
- **Answer:**

  | Table | Strong opening (most pips) | Weak opening | Gap, points | Gate 1 |
  |---|---|---|---|---|
  | No player trading (4 F) | 18.6% (17.3% to 20.1%) | 5.1% (4.4% to 5.9%) | 13.5 (12.0 to 15.1) | passed |
  | Traders, open table | 22.9% (21.5% to 24.5%) | 7.4% (6.5% to 8.4%) | 15.5 (13.7 to 17.3) | passed |
  | Traders, human-like table | 22.6% (21.1% to 24.1%) | 8.3% (7.4% to 9.3%) | 14.3 (12.5 to 16.0) | passed |

  - **A1:** the Trader passes Gate 1 at both tables: its results respond to the opening as strongly as F's do
  - **A2, does trading shrink the gap? No.** Change per board (with trading minus without): +2.0 points at the open table (95% range +0.03 to +3.9), +0.7 at the human-like table (-1.2 to +2.7). The open table's range clears zero by a hair, and two tables were tested, so read it as "the gap does not shrink", not as "trading widens it"
  - **A3, does "most pips" still fall short of 25%? Yes, at both tables** (whole range below 25%). It moved closer, as predicted: +4.3 points at the open table (range +2.7 to +5.9), +3.9 at the human-like one (+2.3 to +5.5). But the weak opening gained too (+2.3, range +1.3 to +3.4; and +3.2, range +2.1 to +4.3). So trading softens any forced opening a little, not just the unbalanced one
  - **A4 (exploratory):** strong openings touching 3 or fewer resource types gained +5.8 points with trading (1,124 boards), those touching 4 or 5 gained +3.4 (1,876 boards). The difference, +2.4 points (range -0.8 to +5.6) at the open table and +1.5 (-1.6 to +4.6) at the human-like one, fits "trading helps narrow openings more" but doesn't establish it
- **Gate 1 on three times the boards:** without trading, 3,000 boards give strong 18.6%, weak 5.1%, a gap of 13.5 points. The first 1,000 boards gave 20.3%, 4.7% and 15.6; the new numbers sit inside those earlier ranges, and the larger run is the better estimate
- **Sample size:** 3,000 boards per set (6,000 games), 18,000 games in all
- **Caveats:** bots, not people. "Strong" means "most pips", which is not the best opening (A3): this compares two fixed rules, not the best opening on each board, which is T2. The forced player is measured against bots that choose their own spots with F's formula. Why the forced player gains with trading in both versions is not tested; a likely reason is that trading gets any player the resources their spots lack, so being forced off one's preferred spot costs less
- **What it means for play:** trading doesn't rescue a bad opening. With or without trading, a weak start leaves about a third of a strong start's win chance (about 8% against 23% here). And even with trading, "take the most pips" falls short of the balanced picks the bots make for themselves. Choose the opening with care; don't count on trading to fix it

### Re-testing dial settings on fresh games (Run B)
- **Date:** 2026-12-12
- **Data:** games 400,000 to 401,999 (2,000 games, never used before), Colonist-style boards, 4 Traders, open table. 8,000 games in all
- **Method:** `scripts/paired_dials.py 400000 2000 "T(min_value=1)" "T(min_value=0.25)" "T(max_offers=1)"`, per-game results in `data/tuning/paired_400000_2000.json`. The tuning's paired comparison: the base Trader (the tuned dials) plays the first color against three base Traders, then each candidate plays that same color in the same games. **Rule fixed before running:** better only if the whole 95% range is above zero, worse only if all below
- **Answer: no clear difference for any of the three.**

  | Candidate | Win rate | Difference, points | 95% range |
  |---|---|---|---|
  | Base (tuned dials, min_value 2, max_offers 2) | 25.2% | | |
  | min_value 1 (accept smaller gains) | 26.1% | +0.9 | -0.1 to +2.0 |
  | min_value 0.25 (accept almost any gain) | 26.6% | +1.4 | -0.0 to +2.8 |
  | max_offers 1 (one offer per turn) | 25.5% | +0.3 | -0.9 to +1.5 |

  - **min_value:** a lower threshold leaned better again (the tuning's round 2 gave min_value 1 +1.4, range -0.0 to +2.8), but each range just touches zero. If the gain is real it is about 1 point, which needs about 5,000 paired games to show clearly. A test of that size was started (Run D) but cut off by a power outage, with no results; it needs a rerun
  - **max_offers 1:** within about 1.5 points of 2 offers per turn either way, as T13 expects
- **Sample size:** 2,000 games per candidate
- **Caveats:** bots at the open table. Three candidates: about a 14% chance that at least one crosses the line by luck alone. No dial was changed
- **What it means for play:** making 1 or 2 offers per turn made no clear difference among these bots. Whether to take trades that help only a little is still open, leaning yes (and the tuning already showed that holding out for big gains costs about 8 points)

### Four trading bots on 4,000 games: seat order and game length (Run C)
- **Date:** 2026-12-12
- **Data:** batch `T_0_4000`: games 0 to 3,999, 4 Traders, open table, every move recorded; all table checks passed and every game had a winner. Same boards, seating and game seeds as `F_0_4000` (4 F bots, no player trading), so the two batches pair game by game
- **Method:** `scripts/sim_batch.py T_0_4000 0 4000 T T T T` (61 minutes on 12 cores), then `scripts/trader_reference.py F_0_4000 T_0_4000`. Rules fixed before running
- **Answer:**
  - **C1, seat order:** with trading, seats 1 to 4 won **28.0%, 25.1%, 24.3%, 22.6%** (each about ±1.4 points), against 26.2%, 25.5%, 24.7%, 23.6% without. The winner's seat averages 2.416 with trading (a tilt this big happens about 2 times in a million with equal seats) and 2.458 without (1.8%). **The early-seat edge holds with trading, and grew:** paired by game, the winner's seat moved earlier by 0.043 (95% range 0.004 to 0.081). The guess was the opposite, that trading would make up for the early seats' edge. The range ends close to zero, so Run E retested it on 4,000 fresh games: the edge with trading held, the growth just missed (entry below)
  - **C2, game length and trades:** **72.7 rolls per game** with trading, against 84.3 without and 64.3 in real games: trading closes more than half the gap to real games. Bank and harbor trades fell from 24.9 to 17.6 per game; player trades: 18.0 per game
- **Sample size:** 4,000 games per batch, 8,000 in all
- **Caveats:** bots, not people. Pairing works here: the same seat won both versions of a game 53.9% of the time (about 25% if they were unrelated). Why trading would help early seats is not tested; one idea is that shorter games make the first player's extra turn worth more. Online, Colonist's 41,000-game numbers show no seat effect at all
- **What it means for play:** nothing to change. A seat-1 edge of a few points among bots says little about people, and nobody chooses their seat. Trading made bot games shorter and closer to real ones, a sign the trading layer moves the simulation in the right direction

### Seat order with trading, on 4,000 fresh games (Run E, replicates C1)
- **Date:** 2026-12-12
- **Data:** games 4,000 to 7,999, never used for batches before. Two batches with the same boards, seating and game seeds: `F_4000_8000` (4 F bots, no player trading) and `T_4000_8000` (4 Traders, open table). All table checks passed, every game had a winner
- **Method:** `scripts/sim_batch.py` for each batch (18 and 62 minutes on 12 cores), then `scripts/trader_reference.py F_4000_8000 T_4000_8000`. **Rule fixed before running:** C1's "trading makes the early-seat edge bigger" replicates only if the paired change has its whole 95% range below zero; the Trader batch alone must give a winner's average seat below 2.5 with p below 5%
- **Answer:**
  - **With trading, early seats win more: replicated.** Seats 1 to 4 won 26.3%, 25.9%, 24.0%, 23.9%; the winner's seat averages 2.455 (p 1.1%)
  - **"Trading makes the edge bigger": not replicated, by a hair.** Paired by game, the winner's seat moved earlier by 0.038, about the same as in C1, but the 95% range runs from -0.077 to +0.0004, so it touches zero. By the rule, not shown
  - **Without trading, no seat edge on these games:** F's seats won 25.3%, 24.7%, 25.4%, 24.6% (winner's seat 2.493, p 70%). The 2026-12-08 tilt (p 1.8%) did not show up again
  - **Both sets together (8,000 games, a summary, not the test):** without trading, seats won 25.7%, 25.1%, 25.1%, 24.1% (winner's seat 2.476, p 5.2%: borderline). With trading, 27.1%, 25.5%, 24.1%, 23.3% (2.435, p about 2 in 10 million). The paired change: -0.041 (95% range -0.068 to -0.013)
  - Game length again: 73.2 rolls per game with trading, 84.6 without
- **Sample size:** 4,000 games per batch, 8,000 here; 16,000 with Run C
- **Caveats:** bots, not people. Two looks at the same question (C, then E) with the pooled one only a summary. The non-trading result shows how a p of 1.8% can fail to repeat: at that level, chance alone produces a "finding" now and then
- **What it means:** among trading bots, seat 1 wins about 27% and seat 4 about 23%, a solid result over 8,000 games. Among non-trading bots the edge is smaller than first reported and may be close to nothing. Whether trading causes the bigger edge is likely but not proven. For play, still nothing to change: nobody chooses their seat, and Colonist's 41,000 human games show no seat effect

### Tuning the robber deal thresholds (Phase 4 part 2)
- **Date:** 2026-12-12
- **Data:** games 520,000 to 521,999 (2,000 games, never used before), Colonist-style boards, 4 Traders that make robber deals (`T(deals=1)`: honesty 0.9, grudges on, long grudges 1 in 10), open table. 10,000 games in all
- **Method:** `scripts/paired_dials.py 520000 2000 ... --base "T(deals=1)"`, results in `data/tuning/paired_520000_2000_T_deals_1.json`. The paired comparison used for the trading dials: the base plays the first color against three base dealers, then each candidate plays that same color in the same games. Two dials, two values each: `post_min` (how much a deal must gain, in F's hand units, before the bot posts it; default 2) and `agree_min` (how much a deal must save it before it agrees; default 2). **Rule fixed before running** (`docs/superpowers/plans/2026-12-12-robber-deals.md`, Task 9): keep a value only if its whole 95% range is above zero
- **Answer: nothing kept; the thresholds stay at 2.**

  | Candidate | Win rate | Difference, points | 95% range |
  |---|---|---|---|
  | Base (post_min 2, agree_min 2) | 24.2% | | |
  | post_min 0 (post even small deals) | 23.9% | -0.3 | -1.0 to +0.4 |
  | post_min 5 (post only bigger deals) | 25.2% | +1.1 | -0.1 to +2.2 |
  | agree_min 0 (agree more readily) | 24.8% | +0.6 | -0.5 to +1.7 |
  | agree_min 5 (agree less readily) | 23.2% | -1.0 | -2.4 to +0.4 |

  Leads, not findings: posting only bigger deals leaned better, and being slower to agree leaned worse. With 4 candidates, about a 19% chance that one crosses the line by luck
- **Sample size:** 2,000 games per candidate
- **Caveats:** bots at a table where everyone deals, with honesty and grudges set by us (no data measures them for people). Thresholds are in F's hand units, where a useful card is worth about 10 to 12.5
- **What it means for play:** nothing yet. Among these bots, small changes to how picky a player is about robber deals make no clear difference

### How often bots make and keep robber deals (Phase 4 part 2, sanity report)
- **Date:** 2026-12-13
- **Data:** batch `D_0_2000`: games 0 to 1,999 (the same boards, seating and seeds as the first 2,000 games of `T_0_4000`), 4 Traders that make robber deals (`T(deals=1)`: honesty 0.9, grudges on, long grudges 1 in 10, the tuned thresholds), open table, every move and every deal recorded. All table checks passed, including the new deal checks; every game finished
- **Method:** `scripts/sim_batch.py D_0_2000 0 2000 "T(deals=1)" x4` (49 minutes on 12 cores), then `scripts/deals_report.py D_0_2000`. Not a pass/fail gate: no real data says how often people deal, so these numbers describe the bots, not a target
- **Answer:**
  - **Robber moves:** 26,117 (13.1 per game). **A deal was posted on 60% of them** (15,679 posts): "no block for no block" 8,488, "no block for a card" 4,114, "no steal for no steal" 2,425, "no steal for a card" 652
  - **Answers:** 37.8% of 37,854 were yes
  - **The robber player's promise to spare:** kept 12,901, broken 1,421 (9.9%: almost every spare was tempting to break, and honesty is 9 in 10)
  - **Card payments:** kept 3,285, broken 182 (5.3%), could not pay 3, lapsed 1. **Favors owed:** kept 7,072, broken 153, lapsed 2,205 (the game ended before the favor came due)
  - **Grudges:** 1,589 short, 167 long (9.5%, as set). **Payments:** 1.64 per game
  - **Game length:** 73.0 rolls per game, the same as trading without deals (72.7; real games 64.3)
  - **A lead, not a finding (not set in advance):** seats 1 to 4 won 27.7%, 27.9%, 23.2%, 21.3% (each about ±2), against 26.6%, 25.6%, 25.4%, 22.4% for trading without deals on the same 2,000 games. Paired by game, the winner's seat moved earlier by 0.055 (95% range 0.002 to 0.108). Deals may add to the early seats' edge; it would need its own test
- **Sample size:** 2,000 games, 8,000 players
- **Caveats:** bots at a table where everyone deals. Honesty, grudges and how often bots post all come from our settings and the bots' judgment, not from people. Every deal is judged in F's hand units (a block counted as 6 rolls of the hex's production plus the stolen card; `docs/DECISIONS.md` 2026-12-12)
- **What it means:** the deal machinery works at scale and behaves as designed: deals are common, most promises are kept, broken ones lead to grudges at the rates set. It is ready for experiments

### Does paying to dodge the robber pay? (T9)
- **Date:** 2026-12-13
- **Data:** games 540,000 to 541,999 (2,000 games, never used before), Colonist-style boards, open table, played at four tables: three dealing Traders whose honesty is 1.0, 0.9, 0.7 or 0.5. 16,000 games in all
- **Method:** `scripts/paired_dials.py 540000 2000 "T(deals=1,honesty=1,agree_min=inf)" --base "T(deals=1,honesty=1)" --opponents "T(deals=1,honesty=h)"`, once per honesty level. Paired: in the first color's seat, a dealer that agrees by judgment and always pays (honesty 1), then the same seat never agreeing (it still posts its own deals the same way), on the same games. **Rule fixed before running** (plan Task 10): at each level, agreeing pays if never-agree minus agree has its whole 95% range below zero, costs if all above zero
- **Answer: agreeing paid at every honesty level tested.**

  | The robber players keep their word | Agrees and pays | Never agrees | Never minus agrees, points | 95% range |
  |---|---|---|---|---|
  | always (1.0) | 26.1% | 17.6% | -8.5 | -10.5 to -6.5 |
  | 9 times in 10 | 28.2% | 20.5% | -7.7 | -9.7 to -5.7 |
  | 7 times in 10 | 28.4% | 22.5% | -5.9 | -7.9 to -3.9 |
  | half the time | 27.9% | 25.4% | -2.5 | -4.5 to -0.5 |

  The gain from agreeing shrinks as the robber players get less honest, from about 8.5 points to 2.5. **No break-even within 50% to 100% honesty**: if there is one, it is below half, which we didn't test
- **Sample size:** 2,000 paired games per level; 4 levels, so about a 19% chance that at least one crosses the line by luck (all four did, in the same direction, with the trend in order)
- **Caveats:**
  - Bots, not people, at a table where everyone deals. Honesty is our setting, not a measurement
  - "Agrees" means agreeing when the deal saves more than it costs by the bot's judgment, not agreeing to everything
  - The never-agreeing player is still robbed by the usual robber choice; part of its loss may be that dealers who agreed are spared, so the robber lands on it more often. That is a real effect of a table that deals, not a quirk
  - The deal values come from the card currency (a block counted as 6 rolls of the hex's production plus the stolen card)
- **What it means for play:** at a table where people make robber deals, saying yes to a fair one ("no block for a brick" when you'd lose more to the block and the steal) pays, even if robber players keep their word only half the time. Refusing every deal makes you the robber's natural target. Pick the deals worth taking; don't refuse on principle

### Does demanding a card on every robber move pay? (T10)
- **Date:** 2026-12-13
- **Data:** games 550,000 to 551,999 (2,000 games, never used before), Colonist-style boards, open table, at two tables of dealing Traders: grudges on (a cheated player targets the cheater and stops dealing with them; 1 in 10 for the whole game) and grudges off (forgiving). 8,000 games in all
- **Method:** `scripts/paired_dials.py 550000 2000 "T(deals=1,post_min=-inf)" --base "T(deals=1)"` (grudges on), and the same with `grudge=0` for the seat and the table (grudges off). Paired: the first color's seat posts deals by judgment, then the same seat posts the best available deal on every robber move, on the same games. **Rule fixed before running:** always demanding gains against forgiving players if the grudges-off range is all above zero; loses against players who hit back if the grudges-on range is all below zero
- **Answer: no clear difference at either table.**

  | Table | Posts by judgment | Posts every time | Difference, points | 95% range |
  |---|---|---|---|---|
  | Grudges on | 25.1% | 24.8% | -0.4 | -1.3 to +0.5 |
  | Grudges off | 24.4% | 24.2% | -0.1 | -1.0 to +0.8 |

  Neither half of T10 is supported: demanding every time neither gained against forgiving players nor lost against players who hit back
- **Sample size:** 2,000 paired games per table
- **Caveats:**
  - **Our grudges come only from broken promises, not from being asked.** A demand that people resent (the idea behind T10) isn't modeled, so this tests "post more deals", not "annoy the table". The human side of T10 stays open
  - The extra posts are mostly ones nobody wants: each player still agrees only when a deal is worth it, so posting more changes little
  - Bots, not people
- **What it means for play:** asking costs nothing among these bots, because each player still judges every deal on its merits. What matters is which deals you accept and whether you keep your word, not how often you ask. Whether people punish constant demands is a question bots can't answer

---

### Does trading change which opening is best? Fill in vs focused (T2)
- **Date:** 2026-12-13
- **Question (Eyal's hypothesis):** without trading you need all five resources; with trading you can go narrow (3 or 4 resources you're strong in) and trade for the rest, especially when the skipped ones are common on the board
- **Data:** 6,000 fresh Colonist-style boards (`generate_board(n)`, n = 3,000 to 8,999), each played 4 times with the same seed (seat, dice, steals, deck): {fill in, focused} x {no trading: 4 F bots; trading: 4 Traders at the human-like table}. 24,000 games. Seats 1 to 4: 1,434 / 1,529 / 1,529 / 1,508 boards
- **Method:** `scripts/t2_openings.py data/sim/t2 3000 6000`, then `--summary`. Design and rules fixed before running: `docs/superpowers/specs/2026-12-13-t2-narrow-openings-design.md`. Red's **first** settlement is the bot's own choice; its **second** follows a plan from what is still open. **Fill in:** add the most missing resource types. **Focused:** the most production for the strategy the first settlement fits, roads (wood, brick, wheat, sheep; chosen on 4,404 boards) or cities (ore, wheat, sheep; 1,596 boards). Everything after setup is the bot's own play. Checks passed: every game has 4 players and one winner; red's setup was identical with and without trading on every board; fill in covered at least as many types as focused on every board. Starts: fill in 19.5 pips and 4.76 types; focused 20.6 pips and 3.71 types
- **Answer: trading helps the focused opening, but not nearly enough to make it the better choice.**

  | | Fill in | Focused | Gap (focused minus fill in), points | 95% range |
  |---|---|---|---|---|
  | No trading | 24.5% | 13.0% | -11.5 | -12.6 to -10.3 |
  | Trading | 24.7% | 16.7% | -8.0 | -9.2 to -6.8 |

  - **H1, trading favors the focused plan: SUPPORTED.** Turning trading on closes the gap by **+3.4 points** (95% range +2.0 to +4.8). Without the 1,067 boards where both plans took the same corner: +4.2 (+2.4 to +5.9, 4,933 boards)
  - **H2, without trading fill in wins more: YES** (-11.5 points, whole range below zero)
  - **H3 (exploratory):** where the skipped resources are common on the board, trading closed the gap by +4.5 points (+2.4 to +6.6, 2,710 boards); elsewhere +2.5 (+0.6 to +4.4, 3,290 boards). Fits Eyal's "especially when the skipped resource is common", but the two groups' ranges overlap, so it isn't established
  - **By strategy (exploratory, looked at after the results):** roads plans 12.9% without trading, 16.7% with (+3.7 points of gap closed, range +2.1 to +5.3, 4,404 boards); cities plans 13.3% and 16.8% (+2.6, range -0.3 to +5.5, 1,596 boards). Both focused strategies lose to filling in by a lot
- **Sample size:** 6,000 boards, paired
- **Caveats:**
  - **Bots, not people.** Acceptance rates at the human-like table are the project's settings
  - **The bot doesn't play a focused opening the way a person would.** After setup, red plays with F's formula, which values variety and doesn't know it chose a roads or cities plan (no plan to buy ore, no early port target). A person who commits to the plan may do better with it. This result says "a narrow opening played by a variety-minded bot", not "a narrow plan played well"
  - **Focused is one rule for "narrow"**, not the best narrow pair on each board. It also took 1.1 more pips, and still lost, so the loss comes from the missing resources, not from production
  - **Opponents open with F's variety formula,** so the market for the skipped resources is the bots' market, not a real table's
  - The trading condition changes the other three players too (they trade), so the gain is "a table that trades", not "red alone trading"
- **What it means for play:** among these bots, **covering your resources still matters a lot more than trading can make up**: skipping one or two resources cost about 11 points of win rate without trading and about 8 with it (from a fair 25% to 17%). Trading softens a narrow opening, as Eyal expected, and a little more when the skipped resource is common, but it does not make narrow the better choice here. For the project: the assumption "trading rarely changes which opening is best" holds for this choice (fill in stays best at both settings), with a measured 3 to 4 point shift. The Strategizer should still judge openings with trading on, since the shift is real

### Archetypes: what kinds of players do the bots become? (Phase 4)
- **Date:** 2026-12-15
- **Question (Eyal's direction):** let the data group players by what they did "from placements until people are on 3 to 4 points", then ask how each group does
- **Data:** T_0_4000 and T_4000_8000, 8,000 recorded games of 4 Traders at the open table (32,000 players), regenerated in the cloud and confirmed identical to the PC's run (72.7 and 73.2 rolls per game, 18.0 player trades per game, as logged in "Reference batch of 4 Traders"). No game hit the 1,000-turn limit
- **Method:** `scripts/archetypes.py T_0_4000 T_4000_8000`. Design and stability rule fixed before running: `docs/superpowers/specs/2026-12-15-archetypes-design.md`. Each player is described at the **early read**, the end of the turn they first show 4 visible points, by 25 measures: opening pips for each resource, harbors, starting resource types, what they built, development cards bought and knights played, Longest Road and Largest Army, and net cards traded with players and with the bank. Nothing after the read is used. k-means on standard scores (each measure rescaled so its spread is 1). **Stability:** groups fit on one batch and on the other are compared on the same players (adjusted Rand index, 1 = identical); the most stable k from 3 to 8 is kept, stable if at least 0.8
- **Answer: three clear, stable groups.** k = 3 scored **0.95** (k = 4 to 8: 0.39 to 0.69), so the 3 groups are real structure, not noise. 1,131 players (3.5%) never reached 4 visible points; all of them lost and they are left out

  | Group (name from its profile) | Share | What stands out at the read | Win rate (95% range) | Reached 4 points on turn |
  |---|---|---|---|---|
  | **Cities first** (ore-wheat) | 54.2% (16,728) | 1.29 cities, ore 4.5 pips, few roads | **29.7%** (29.0 to 30.4) | 34 |
  | **Roads and settlements** (wood-brick) | 36.0% (11,107) | 1.33 new settlements, 3.8 roads, 41% hold Longest Road, ore only 2.3 pips | **22.3%** (21.6 to 23.1) | 37 |
  | **Development cards** (knights) | 9.8% (3,034) | 1.44 cards bought, 1.1 knights played, wheat 5.6 pips, buys ore from players (+0.9) | **18.1%** (16.8 to 19.5) | 47 |

  - **The gap is not just better openings.** Within each band of opening pips, cities first wins clearly more than the other two (their ranges don't overlap); roads beat development cards except at 22+ pips, where they tie: 19 pips or less 23.3% / 20.5% / 14.9%; 20 to 21 pips 32.5% / 22.8% / 17.9%; 22 or more 38.1% / 24.3% / 25.0%. The cities group's edge grows with a better opening (+15 points from worst to best band); the roads group's barely moves (+4)
  - **Seat** follows the known seat 1 edge inside every group (cities first: seat 1 32.2%, seat 4 27.3%)
- **Real-game check (run on Eyal's PC, 2026-12-15, same command; the bot numbers above came out identical): consistent with the bots, not proof on its own.** The 50 Kaggle games record only openings, so each of the 200 real players is placed in the group whose average opening is nearest (ore-heavy, wood-brick-heavy, wheat-sheep-heavy). The opening alone puts a bot in its own group only **56.5%** of the time (36.4% by chance), so this checks the openings, not the whole groups. The fair comparison is bots placed the same way: all 32,000 bot players, including those who never reached 4 points, since real players had no such filter

  | Opening looks like | Real players | Real win rate (95% range) | Bots placed the same way |
  |---|---|---|---|
  | Cities first (ore) | 70 | **32.9%** (23.0 to 44.5) | 28.8% (28.0 to 29.6), 13,075 players |
  | Roads and settlements (wood-brick) | 76 | **22.4%** (14.5 to 32.9) | 22.3% (21.5 to 23.1), 10,213 players |
  | Development cards (wheat-sheep) | 54 | **18.5%** (10.4 to 30.8) | 22.5% (21.6 to 23.4), 8,712 players |

  - **Same order as the bots, and no sign of a gap:** if real players won at the bots' rates, a difference this big would come from luck alone 79% of the time (chi-square, 3 groups)
  - **But 50 games can't show the groups differ on their own:** a spread this big among the 3 real groups would come from luck 15% of the time (clear would be under 5%). Real games agree with the bots; they don't prove it independently
  - **The recorder tangles skill with the ore opening.** The recorder (in all 50 games, won 25) opened ore-heavy 21 times of 50 (42%), the other players 49 of 150 (33%), and won more in every group (61.9% / 50.0% / 33.3%). Without the recorder the order holds, 20.4% / 16.1% / 12.8% (49 / 62 / 39 players), but every range overlaps
  - **Development cards can't be seen from an opening.** Among bots, the wheat-sheep opening wins 22.5%, the same as the roads opening; the group's low 18.1% comes from what card buyers did after the opening, which the real data doesn't record. So the real games can't check that group's result
  - **Side observation (bots are not humans): real players opened on a harbor 3 times as often.** 17.5% (12.9 to 23.4%) of the 200 real players had a harbor at a starting settlement, against 5.9% (5.6 to 6.1%) of the 32,000 bot players. The bots rarely start on a harbor. playcatan.com's 2014 boards and harbor layout may also differ from Colonist's. Matters for S9 (harbor value) and any harbor result from bot games
- **Sample size:** 30,869 grouped players, 8,000 games; the smallest group has 3,034 players, the smallest seat-by-group cell 715. Real check: 200 players in 50 games, one recorder in all of them
- **Caveats:**
  - **Bots, not people.** These are the ways the Trader's formula ends up playing, not the ways online humans play. The groups describe Catanatron's value function as much as Catan
  - **Speed is partly luck.** The read comes at 4 visible points, and the cities group got there 3 turns sooner. A city is 2 points, so good ore and wheat rolls both put a player in this group and help them win. "Cities first wins more" partly means "fast starters win more". The pip bands remove opening quality, not dice luck
  - **Development cards are under-counted at the read.** Hidden VP cards don't count as visible points, so card buyers reach the read later (turn 47) with points the read can't see. Their low win rate is real in these games, but the read is the least fair to them
  - **Correlation, not a choice.** The groups are what players became, not plans they chose; a bot doesn't decide "I'm going roads". Whether choosing cities would help a given player is a Strategizer question (simulate both on that board)
  - **One read only.** Players who switch plan after 4 points (Eyal's point about strategies changing mid-game) are labeled by their start. A mid-game second read is a follow-up
- **What it means for play:** among these bots, the early cities route (ore and wheat, upgrade before expanding) is the most common and the most successful early path, and it pays off more the better the opening. The roads route wins below a fair share at every opening strength. An early development card focus is the rarest and wins least. Matches the library's OWS and wood-brick descriptions (section 2 of `STRATEGY_LIBRARY.md`) and the T2 result that a narrow roads plan loses more than a narrow cities plan. Not a rule for the board in front of you: the Strategizer still plays out the options on that board

### Catan Trainer comparison: boards, drafting, and what opening mistakes cost (Phase 4)
- **Date:** 2026-12-15
- **Question:** do our boards, our bots' drafting, and the cost of common opening mistakes in our games match Catan Trainer's published numbers?
- **Data:** theirs: `catantrainer.com/blog/data/placement-stats.json` of **2026-12-09** (Catan Trainer, CC BY 4.0): 761 Colonist 4-player games imported by their users (691 with a result; the users win 38.4%, so they are strong), and 3,296 generated practice boards. Summary numbers only. Ours: T_0_4000 and T_4000_8000, 8,000 games of 4 Traders at the open table (32,000 players) on 8,000 Colonist-style boards
- **Method:** `scripts/trainer_compare.py T_0_4000 T_4000_8000`, definitions in `src/catan/analysis/trainer.py`, fixed before running (plan of 2026-12-15). Each game's 8 setup settlements are replayed in order; at each pick: its pips, the best pips any legal spot still had, the gap. Their three clearly defined mistakes are rebuilt: first settlement under 10 pips, no wheat, none of the board's scarcest resource. Because their users win 38.4% and bots 25%, a mistake's cost is compared as a **ratio**: win rate with the mistake divided by win rate without it (1 = no cost; their "without" numbers worked out from their totals). Built-in checks: the replayed first picks match the players table on all 32,000; no spot above 13 pips. Left out: their engine's rank buckets and seat top-3 rates (the engine isn't published), port access, low synergy and over-port (not defined)
- **Answer 1, boards: close where the definitions are clear, with one unexplained gap.**
  - Brick and ore are the usual scarcest resources in both, about three boards in four (theirs 39.5% and 35.3%; ours, ties split evenly, 38.4% and 39.2%; 17% of our boards have a tie, and their tie rule isn't published)
  - **Wood is scarcest on more of their boards:** 12.0% (10.9 to 13.1%) against at most 9.9% of ours even if every tie went to wood. Placing numbers randomly instead of by the spiral didn't change our shares (a one-off check with the generator's random-numbers setting, 8,000 boards). Cause unknown: their practice-board generator isn't described
  - Best spot still open at a seat's first pick: theirs mean 11.87, median 12; ours, seats mixed like theirs, mean 11.72, median 12. Theirs have more 13-pip spots left (23.9% vs 17.5%); who made the earlier picks on their practice boards isn't published. Open spots with 10+ pips: 7.75 vs 7.53; 11+: 3.64 vs 3.28
- **Answer 2, drafting: the bots take about as many pips, but pass up the best spot more often, and cover the scarce resource far more often.**

  | | Their users (760 games) | Our bots (32,000) |
  |---|---|---|
  | First settlement pips: median, mean | 11, 11.0 | 11, 10.8 |
  | First settlement under 10 pips | 7.6% | 9.6% |
  | First pick gave up 2+ pips vs the best open spot | 14.7% (12.4 to 17.4) | 25.3% (24.8 to 25.8) |
  | First pick took the top-pip spot | 56.4% | 45.8% |
  | Second settlement pips: median, mean | 9, 9.14 | 9, 9.18 |
  | Second pick gave up 2+ pips | 22.2% (19.4 to 25.3) | 32.5% (32.0 to 33.0) |
  | Openings with none of the scarcest resource | 27.1% | 9.9% (11.4% if a tie goes to the first resource in the usual order) |

  The bots trade pips for other things (Catanatron's placement formula also weighs resource variety) more than these strong humans do. Their users seem to chase pips harder and skip the scarce resource almost 3 times as often
- **Answer 3, mistakes: all three cost wins in both, by similar amounts.**

  | Mistake | Their users: win rate with / without, ratio (95% range) | Our bots: with / without, ratio | Luck test (same cost?) |
  |---|---|---|---|
  | First settlement under 10 pips | 21.6% (51 games) / 39.7%: **0.54** (0.32 to 0.93) | 20.2% (3,082) / 25.5%: **0.79** (0.74 to 0.85) | 0.17 |
  | No wheat | 22.9% (35) / 39.2%: **0.58** (0.32 to 1.08) | 20.0% (1,222) / 25.2%: **0.80** (0.71 to 0.89) | 0.33 |
  | None of the scarcest resource | 29.6% (189) / 41.6%: **0.71** (0.56 to 0.91) | 17.0% (3,163) / 25.9%: **0.66** (0.61 to 0.71) | 0.55 |

  - Missing the scarcest resource costs the same in both (ratios 0.71 and 0.66), and among bots it is the costliest of the three: a player without it wins about two thirds as often
  - A weak first spot and no wheat cost their users more by the point estimates (0.54 and 0.58 vs 0.79 and 0.80), but their samples are small (51 and 35 games): luck alone would give gaps this big 17% and 33% of the time. Not a real difference yet
- **Sample size:** theirs 691 decided games (35 to 189 with a given mistake) and 3,296 practice boards; ours 32,000 players, 8,000 games and boards (1,222 to 3,163 with a given mistake)
- **Caveats:**
  - **Skill:** among bots every player has the same skill, so a mistake's cost isn't mixed up with who made it. Among people, those who make a mistake may also play the rest of the game worse, which would make mistakes look costlier in their data. That could explain why their ratios for the first two look lower, but the gap isn't proven
  - **Correlation, not a test:** in both sources, players with a mistake may differ in other ways (for bots: missing the scarce resource may go with fewer pips). Not separated here, so this is not yet S1, S2 or S3 of `STRATEGY_LIBRARY.md`, which ask about these mistakes at equal pips
  - **Different players:** theirs are self-selected, strong users of a coaching tool; ours are Catanatron's formula with our Trader. Their games are real Colonist boards, their practice boards come from their own generator, ours follow Colonist's rules (`BOARD_SETUP.md`)
  - **Their numbers change weekly** and their three published versions disagree: the GitHub copy (2026-11-05, 431 games), the write-up (647 games) and the live file (2026-12-09, 761 games). We use the live file and quote its date
  - "Scarcest" is approximate in their own words; their tie rule is unknown. Ours is shown both ways where it matters
- **What it means for play:** the opening checklist holds up in both humans and bots: a first settlement of 10+ pips, some wheat, and some of the board's scarcest resource. Each one missing lowers win rate by roughly a fifth to a third among equally skilled bots, and at least as much among Catan Trainer's users. Of the three, missing the scarce resource is the most common human slip (27% of openings) and, among bots, the costliest. For the tool: our boards match theirs closely enough to compare, and our bots draft a little less pip-greedy than strong humans, which the Strategizer should keep in mind when its opponents are bots

### What is a harbor worth, and when? (S9, T4)
- **Date:** 2026-12-16
- **Question:** S9 (`STRATEGY_LIBRARY.md`): a 2:1 pays only with 8+ pips of its resource (10+ for sheep), and a 3:1 isn't worth giving up 2 pips. T4 (`TRADING.md`): harbors are worth less when players trade. Eyal (2026-12-15): a harbor "does not replace" production; a 3:1 is worth more the more you produce; "nothing replaces wheat"
- **Data:** 6,000 fresh Colonist-style boards (`generate_board(n)`, n = 9,000 to 14,999), none skipped. Each board played 8 times with the same seed (seat, dice, steals, deck): 4 versions x {no trading: 4 F bots; trading: 4 Traders at the human-like table}. 48,000 games
- **Method:** `scripts/s9_harbors.py data/sim/s9 9000 6000 --chunk 250` (the summary prints at the end; `--summary` reprints it). Design and pass/fail rules fixed before running: `docs/superpowers/specs/2026-12-15-s9-harbors-design.md`. Red's **first** settlement is the bot's own choice. In three versions red's **second** goes on the open harbor corner with the most pips, and only that harbor's type changes: **match** (the 2:1 for the resource red produces most), **3:1**, or **off** (the 2:1 for the resource red produces least, usually one it doesn't produce at all: close to no harbor). The board stays legal by trading types with the spot that held the wanted one. In the fourth version, **own**, red picks its second settlement as usual. Everything after setup is the bot's own play. Checks passed: every game has 4 players and one winner; red's corners were identical in all harbor versions of every board; red's spot held the intended type in every game. Red's own second pick was itself a harbor corner on 5.9% of boards; the harbor corner gave up 1.7 pips on average against it (median 2). Matched resource: wood 1,625 boards, sheep 1,363, wheat 1,296, brick 967, ore 749. Games came out identical across the three harbor versions on 0.8% of boards with trading (0.2% without), so the harbor changed almost every game
- **Answer: a harbor is worth real wins once you sit on it, but it doesn't make up for the production a harbor corner gives up.**

  | Red's second settlement | Win rate, with trading (95% range) | Without trading |
  |---|---|---|
  | Own pick (no forced harbor) | **25.9%** (24.9 to 27.1) | 25.2% (24.2 to 26.3) |
  | Harbor corner, matching 2:1 | **19.8%** (18.8 to 20.8) | 19.7% (18.7 to 20.7) |
  | Harbor corner, 3:1 | **16.0%** (15.1 to 17.0) | 15.2% (14.3 to 16.1) |
  | Harbor corner, off (useless 2:1) | **12.7%** (11.8 to 13.5) | 9.1% (8.4 to 9.9) |

  Same spot, same production: a matching 2:1 adds **+7.1 points** (95% range +6.1 to +8.1) over the useless one, a 3:1 adds **+3.4** (+2.5 to +4.2), with trading
  - **H1, a matching 2:1 pays from 8+ pips: SUPPORTED, but "only from 8+" FAILS.** With 8+ pips of the resource (10+ for sheep): +8.4 points (+7.1 to +9.8, 3,210 boards). Below that it still pays: +5.6 (+4.2 to +7.0, 2,790 boards). There is no cliff, just a steady climb: 5 to 7 pips +4.9 (+3.3 to +6.4, 2,297 boards); 8 to 10 pips +8.0 (+6.7 to +9.3, 3,105); 11 or more +11.4 (+8.1 to +14.7, 588). Only 10 boards had 4 pips or less, too few to judge. Without trading every band is 2 to 4 points higher
  - **H2, a 3:1 isn't worth giving up 2 pips: HOLDS, and the cost is bigger than S9 says.** Own pick minus the 3:1 harbor corner, by pips given up: 2 to 3 pips **+13.3 points** (+11.3 to +15.3, 2,587 boards). Even the matching 2:1 loses there: +9.0 (+6.9 to +11.0). Giving up 1 pip or less still cost +6.7 against the 3:1 (+4.8 to +8.6) and +2.7 against the matching 2:1 (+0.7 to +4.7, 2,638 boards). At 4 or more pips: +9.7 and +8.8 (775 boards; the dip from 2 to 3 pips is inside the ranges, don't read it). Without trading: the same picture (+10.3 and +6.0 at 2 to 3 pips)
  - **Why, looked at after the results (a lead, not a finding): the third hex.** A harbor corner is on the coast and touches at most 2 producing hexes (2.0 on average here); red's own pick touched 2.84 and 2.34 resource types against 1.78. Where the harbor corner gave up no pips: own minus 3:1 +4.9 (+2.5 to +7.3), own minus matching 2:1 +1.2 (-1.3 to +3.8), 1,473 boards. Where it also had as many resource types: +1.7 (-1.5 to +4.8) and -0.4 (-3.8 to +3.0), 779 boards. So at equal pips and variety the harbor corner roughly ties the normal pick; the loss comes from production and variety, not from the harbor
  - **H3 (Eyal), a 3:1 is worth more the more you produce: SUPPORTED.** The 3:1's worth (3:1 minus off) in the top third of red's starting pips (19 to 22): +4.3 (+2.6 to +6.0); bottom third (14 to 18): +1.7 (+0.4 to +3.0); difference **+2.6** (+0.5 to +4.7), 2,000 boards per third. Without trading: +3.4 (+1.2 to +5.5)
  - **H4 (T4), harbors are worth less with trading: SUPPORTED for both.** Matching 2:1: +10.5 without trading, +7.1 with, a drop of **3.4 points** (95% range of the drop 2.2 to 4.7). 3:1: +6.1 without, +3.4 with, a drop of **2.8** (1.5 to 4.0). Trading takes away about a third to almost half of a harbor's worth
  - **Wheat (Eyal's "nothing replaces wheat"; exploratory, a lead):** the harbor helped about as much without wheat as with it (matching 2:1: +6.8 vs +7.2; 3:1: +4.3 vs +3.1; ranges overlap; 1,214 boards without wheat). It doesn't close the wheat gap: red without wheat won about 3 points less in every harbor version (matching 2:1: 17.1% vs 20.5%; 3:1: 14.5% vs 16.4%; off: 10.2% vs 13.3%)
  - **How the harbor helped (exploratory), per game, with trading:**

    | Version | Cards lost to 7s | Bank trades at 4:1 / 3:1 / 2:1 | Ended the game with another harbor |
    |---|---|---|---|
    | Own pick | 12.2 | 2.3 / 1.5 / 0.9 | 76.6% (any harbor) |
    | Matching 2:1 | 8.6 | 1.2 / 0.6 / 5.5 | 61.4% |
    | 3:1 | 8.2 | 0.0 / 5.7 / 0.5 | 41.1% |
    | Off | 10.6 | 2.6 / 0.8 / 0.7 | 49.5% |

    A useful harbor turns 4:1 trades into 2:1 or 3:1 trades (about 5.5 a game) and cuts cards lost to 7s by about 2 a game. But red's own pick lost the most cards to 7s (it produces more) and still won the most: production beat hand safety
- **Sample size:** 6,000 boards, paired, 48,000 games. Bands 588 to 3,210 boards; the smallest exploratory group 1,214 boards; the 4-pips-or-less band (10 boards) is not judged
- **Caveats:**
  - **Bots, not people.** **The bots don't plan around harbors:** they use a harbor's rate when a trade helps, but don't build cities on the hex that feeds it, and opponents don't rob that hex. This is a harbor's worth to an opportunistic user; a player who plans around it may get more, and the robber may take more
  - **"Off" is close to no harbor, not the same.** Red ended the game with some other harbor in 49.5% of off games. So the test is "start with a useful harbor vs start without one", not "ever have one". Reaching a harbor later (S9's third claim, and Eyal's "build a road to the harbor") is untested: the bots never head for one on purpose (S9b)
  - **The harbor corner was chosen by a simple rule** (most pips among open harbor corners), the own pick by F's full formula. A player choosing among harbor corners with judgment may lose less than H2 shows
  - **A swap moves one other harbor**, which can help an opponent; that is part of every version except own
  - **Bands compare different boards.** Within a board the comparison is clean (same seat, dice, opponents); across bands, boards with 11+ pips of one resource may differ in other ways too
  - **Several questions at once:** the wheat split, the harbor-use table and the third-hex slice are leads
  - Opponents draft with F's formula, which ignores harbors, so red's harbor was rarely contested; acceptance rates at the human-like table are the project's settings
- **What it means for play:** a harbor is a real asset once you're on it: in these games a 2:1 matching your best resource was worth about 7 points of win rate with trading, a 3:1 about 3, more the more you produce. It's worth less at a table that trades with each other. But **don't pay production for it:** a harbor corner touches 2 hexes at most, and swapping your normal second settlement for the best harbor corner cost about 6 points of win rate with the matching 2:1 and about 10 with a 3:1 (more when it gave up 2+ pips). Eyal's view holds in bot games: a harbor "does not replace" production, and a 3:1 pays most with a lot of production. Read it as: take the harbor when it costs you nothing in pips and resource types, or reach it with a road later (untested). For the 2:1, forget the 8-pip cutoff: it pays from 5 pips and more with every pip. For the tool: bots never open on harbors, so the Strategizer must list harbor openings itself (it does, by playing out every opening available); harbor worth from these bots is a floor, since they don't plan around harbors

### Can look-alike openings rank openings? (Strategizer v1 trust checks)
- **Date:** 2026-12-16
- **Question:** the Strategizer scores an opening by how its look-alikes did in other bot games. Does that score predict how an opening actually does?
- **Data:** reference: T_0_4000 and T_4000_8000, 32,000 players in 8,000 games of 4 Traders at the open table. Gate 1: `data/sim/gate1_Thuman_0_3000.parquet`, 3,000 boards each played with one forced strong and one forced weak opening (Traders at the human-like table)
- **Method:** `scripts/build_reference.py T_0_4000 T_4000_8000 --gate1 data/sim/gate1_Thuman_0_3000.parquet`; design and pass rules fixed before running (`docs/superpowers/specs/2026-12-16-strategizer-v1-design.md`). An opening's look-alikes: the 1,000 nearest reference players by pips of each resource, total pips (weighted 5 times), and harbor kind (none, 3:1, 2:1). Harbor kind counts only a little: about a fifth of a harbor opening's look-alikes share its harbor kind (19.8% for 3:1, 24.1% for 2:1), so harbor openings are scored mostly by their pips. Held-out: look-alikes from T_0_4000 only, scoring every player of T_4000_8000
- **Answer: yes, among these bots, after one fix.**

  | Look-alike score, fifths of T_4000_8000's players | Scored | Actually won (95% range) |
  |---|---|---|
  | Lowest fifth | 11.7% to 21.1% | 14.7% (13.5 to 15.9) |
  | 2nd | 21.1% to 24.8% | 19.2% (17.9 to 20.6) |
  | 3rd | 24.8% to 28.2% | 23.4% (22.0 to 24.9) |
  | 4th | 28.2% to 32.2% | 29.2% (27.6 to 30.8) |
  | Highest fifth | 32.2% to 46.3% | 38.5% (36.9 to 40.2) |

  - **Held-out check: PASS.** Higher scores win more at every step, and the scores land close to the real rates (3,200 players per fifth)
  - **Within-game check: PASS.** In each of the 4,000 held-out games, the player with the top-scored opening won **40.1%** (38.6 to 41.6), against a fair 25%
  - **Gate 1 check: FAIL, then PASS after a fix.** With the design's formula (pips of each resource only), the strong opening scored above the weak one on only 52.2% of boards, although it won 22.6% against 8.3%. Cause: weak openings are rare among bots (1% of bot players start under 16 pips; Gate 1's weak openings average 15.8), so their 1,000 nearest look-alikes were mostly stronger openings. Weighting total pips 5 times fixed it: **91.8%** of boards (pass rule: 80%); both checks above were rerun with the fix and passed
  - **Weak openings are still scored too high:** Gate 1's weak openings scored about 17% on average against 8.3% actually won (strong: 27% against 22.6%). The page flags openings whose look-alikes are far away (mean distance above 26.4, the 95th percentile of the reference's own openings) as thin evidence, but the flag only partly separates them: it marks 69.9% of Gate 1's weak openings and also 43.9% of its strong ones
  - The archetype groups rebuilt inside the reference match the archetypes finding exactly: 54.2% / 36.0% / 9.8% of grouped players, winning 29.7% / 22.3% / 18.1%
- **Sample size:** 32,000 reference players; held-out 16,000 players in 4,000 games; Gate 1 3,000 boards
- **Caveats:**
  - **Bots, not people.** The checks show the score is consistent within bot games; they can't show it predicts human games
  - **Gate 1 is no longer a blind test:** the total-pips weight was chosen after seeing it fail (weights 0, 2 and 5 and 300, 500 or 1,000 look-alikes were tried; 5 and 1,000 were kept because they passed all three checks best). So the held-out checks also helped choose the weight: none of the three is fully blind
  - **Look-alikes match the opening only,** not the rest of the board: who sits next to you, room to expand, the robber
  - The reference is the open table; Gate 1 was played at the human-like table
- **What it means:** the Strategizer's ranking carries real information among bots: on a held-out game, the opening it rates best wins about 40% of the time. It is least reliable for openings unlike what bots usually take, which the page marks as thin

---

## Claims from others (not verified by us)

These are leads and comparison points, not findings. Each one gets checked with our own data before the tool uses it. The full collection of strategy and trading claims, with sources and evidence quality, is in `STRATEGY_LIBRARY.md` and `TRADING.md` (2026-12-01).

### Seat barely matters for win rate
- **Source:** FINDINGS_SUMMARY.md in github.com/OrgadYron/catan_43k_games_dataset (analysis of 41,310 of the 43,947 games, January 2025)
- **Claim:** win rate by placement position: 1st 24.91%, 2nd 24.95%, 3rd 25.18%, 4th 24.95%
- **Our quick check of the math:** with about 41,000 games per seat, luck alone moves a 25% win rate by about ±0.4 points (95% range). All four numbers sit inside that range, so the seats look equal
- **To verify:** does "pick position" mean seat order, and why were 2,637 games left out?

### Late Monopoly wins (a warning example)
- **Same source.** Claim: Monopoly played in the last 10% of a game wins 57.1% of the time, so save it for late
- **Why we don't trust the conclusion:** reverse causation. The game ends right after the winning move, so a card played at the very end is mostly the winner's final card. Winning causes "late Monopoly," not the other way around. The same file's "1 VP card: 41% win rate vs 0: 20%" has a similar problem: a VP card is literally a point, and players with strong economies buy more dev cards
- **Lesson:** a timing or count measured near the end of a game is often a symptom of winning, not a cause

### Opening quality vs win rate (Catan Trainer)
- **Source:** github.com/dglass211/catan-placement-data (CC BY 4.0, credit "Catan Trainer"), generated 2026-11-05
- **Claims:** first settlement in their engine's top spot: 46.4% win rate (138 games); outside the top five: 32% (103 games). Openings with no wheat: 28.6% (21 decided games). Their "low production" rule: first settlement under 10 pips
- **Newer snapshot** (live file, 2026-12-09, 761 games, 691 decided, users win 38.4%): top spot 42.5% (261 games), 2nd or 3rd best 42.1% (183), 4th or 5th 39.4% (71), outside the top five 27.8% (176)
- **Caveats:** imported by users of their tool (self-selected). Those players win 38 to 42% overall, far above the 25% average, so they're not typical. Their own README says the numbers are correlations, not experiments
- **Use:** a benchmark for our Strategizer, and a starting checklist of opening mistakes. **Partly checked (2026-12-15):** their three clearly defined mistakes cost wins in our bot games too, by similar amounts; see "Catan Trainer comparison" above. The engine rank gradient can't be checked: their engine isn't published
