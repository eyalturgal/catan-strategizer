# Learning Log

Concepts that came up while building, in plain words. Newest session first.

## 2026-12-16 (end of day): building and checking the Strategizer

**Fast answers come from work done in advance.**
The first plan was to simulate every board you enter, which takes an hour. The tool you have answers in about 3 seconds because the work was done beforehand: 8,000 recorded games, boiled down into a table of 32,000 players. The price: it can only judge an opening by openings it has already seen, and it sees the opening alone, not the rest of the board. Speed and board-specific detail pull against each other; the page says which one it gave up.

**Test data has to look like the real thing.**
The page crashed on one real board because a few winners never built a city, and the real table stores "never" in a way the made-up test table didn't. All the tests passed while the real page broke. The fix included making the test table use the real table's types, so the tests now fail the way real data would.

**Fresh eyes find what the author can't.**
A reviewer who hadn't written the code ran it against the real data and found the crash plus nine smaller problems in about ten minutes. The author's own tests missed them because the author's blind spots were built into the tests. It's the same reason a second player reviewing your game spots mistakes you didn't see.

**A tool's limits belong on the screen, not in a document.**
Thin evidence is common (most candidate openings, and the development-card route on most boards), so the page now says why each route is thin and what the routes can't see. A warning you never read is no warning.

## 2026-12-16 (later): the Strategizer, instant routes from look-alikes

**Nearest neighbors: judge something by the most similar cases you've seen.**
To score an opening, the tool finds the 1,000 bot players whose openings looked most like it (similar pips of each resource, similar total, same kind of harbor) and counts how often they won. No new games are played, so it's instant. It's the same idea as pricing a house from the most similar houses sold nearby.

**Test on games it didn't learn from (a held-out check).**
A score can look great on the data it was built from and still be useless. So the scores were built from one half of the games and tested on the other half: openings scored in the top fifth actually won 38.5%, the bottom fifth 14.7%, and the scores landed close to the real rates. That is the evidence the ranking means something.

**Rare cases borrow from common ones.**
Weak openings are rare among bots (1% start under 16 pips), so a weak opening's "nearest" look-alikes were mostly stronger openings, and it scored almost as well as a strong one. The Gate 1 check caught it (52% instead of 80%). Counting total pips extra fixed it (92%). Lesson: a nearest-neighbor answer is only as good as the data near the question; far from the data, say "thin evidence".

**A check you tune to is no longer a blind test.**
The fix was chosen after seeing Gate 1 fail, so Gate 1 can't be the proof any more. The two held-out checks were rerun and still passed, but they were also looked at when choosing the weight, so none of the three is fully blind now. Honest reporting says which checks were blind and which weren't; a fresh batch of games would make a blind check again.

## 2026-12-16: what is a harbor worth? (S9)

**Change one thing, keep everything else.**
To measure a harbor alone, red sat on the same corner in three games with the same dice, and only the harbor's type changed: one that matches red's best resource, a 3:1, or a useless one. Because the bots don't draft by harbor, every settlement stayed put. So any difference in wins comes from the harbor, not from a better spot or luckier rolls. That is why one board's games can be compared directly, and 6,000 boards give a tight answer (about plus or minus 1 point).

**Two questions that sound alike: "is X worth something?" and "is X worth what it costs?"**
On the same spot, a matching 2:1 was worth about 7 points of win rate. But the bot's normal second pick still beat every harbor version, on average by 6 points or more. Both are true. The harbor has value; getting it cost more, because a harbor corner is on the coast and touches 2 hexes at most, while a normal pick usually touches 3. Your instinct, "it does not replace production", is the second question.

**A threshold or a slope?**
The old rule said a 2:1 pays "only from 8 pips". The data shows no cliff at 8: the 2:1 was worth about 5 points at 5 to 7 pips, 8 at 8 to 10, 11 at 11 or more. Rules of thumb often turn a slope into a cutoff because a cutoff is easier to remember. Check which one the data actually shows.

**An interaction: when one thing changes another's effect.**
Trading cut a harbor's worth by a third to a half (2:1: 10.5 points without trading, 7.1 with). The interaction is the difference of the two differences. It answers "does X matter more or less when Y is on?", which a single comparison can't.

**Looking after the results is allowed, as long as you say so.**
Why did the harbor corner lose even when it gave up no pips? A look after the run found the third hex: at equal pips and resource types the harbor corner about tied the normal pick. It's a lead, not a finding, because it was chosen after seeing the numbers. A test planned in advance would confirm it.

**A floor, not the full value.**
The bots use a harbor when a trade helps but never plan around one (no cities on the hex that feeds it). So the 7 points is what a harbor gives an opportunistic player. A player who plans around it may get more; a table that robs that hex may take some away.

## 2026-12-15 (later still): comparing with Catan Trainer

**Comparing groups with different baselines: use a ratio.**
Catan Trainer's users win 38% of their games; our bots win 25% by definition. So "21.6% win rate with a weak first spot" can't be compared with the bots' 20.2% directly. Instead, divide: win rate with the mistake by win rate without it. Their users: 21.6 / 39.7 = 0.54. Bots: 20.2 / 25.5 = 0.79. Now both are on the same scale ("how much of your chances does the mistake keep?"), whatever the group's average.

**Equal skill makes a cleaner test.**
In human data, the players who make a mistake may also be weaker players, so the mistake gets blamed for their whole game. In bot games every seat has the same bot, so a mistake's cost isn't mixed up with skill. That may be why the human ratios look harsher for a weak first spot and no wheat. With only 35 to 51 human games per mistake, though, the gap could still be luck.

**When a definition is missing, try it both ways.**
Catan Trainer doesn't say how they handle a tie for scarcest resource (17% of boards have one). So the comparison shows our numbers under two tie rules. The conclusion (bots skip the scarce resource about 10% of the time, people 27%) holds under both. If a result flips when you change a rule nobody published, it isn't a result.

**Published numbers move.**
Their GitHub copy said 431 games, their write-up 647, their live file 761, with different win rates in each. Always quote which version and which date you compared against.

## 2026-12-15 (later): checking the archetypes against real games

**Compare like with like.**
The real games only show openings, so real players were sorted into groups by opening alone. Comparing them with the bots' full-group win rates would be unfair: the opening alone puts a bot in its own group only 57% of the time. So the bots were sorted the same way, by opening only, and that is the number the real players are measured against. Whatever you can't see in one set, you hide in the other too.

**"Agrees with" is not "proves".**
Real ore-heavy openers won 33%, wood-brick 22%, wheat-sheep 19%: the same order as the bots. A luck test says the real numbers fit the bots' well. But a second luck test says the real gap alone could be luck 15% of the time. Both are true at once: with 200 players, the real games are consistent with the bot result, and too small to establish it on their own. Small samples can rarely prove a difference; they can only fail to contradict one.

**One strong player can tilt a small dataset.**
The recorder is in all 50 games, won half of them, and leaned toward ore openings. So in this set "ore openings win" and "the recorder wins" are tangled. Taking the recorder out keeps the same order, with even wider ranges. With 43,000 games one player wouldn't matter; with 50, they are a quarter of the rows.

**A side difference can be the most useful finding.**
Real players started on a harbor 3 times as often as the bots (17.5% vs 5.9%). That tells us something about the bots, not about Catan: harbor openings are rare in our simulated games, so any harbor question needs an experiment that forces them.

## 2026-12-15: archetypes, letting the data group players

**Clustering (k-means): the first machine learning in the project.**
Give it a list of players, each described by numbers (ore pips, cities by 4 points, knights played...). It finds k groups of players who look alike, by putting k centers where the players crowd together. Nobody tells it what "OWS" is. We name the groups afterwards, by looking at what each one stands out for.

**Standard scores: comparing apples and oranges.**
Pips run from 0 to 12, knights from 0 to 2. Left alone, the big numbers would dominate. So each measure is rescaled to "how many typical steps above or below average" (a standard score). "Knights +2.5" means 2.5 steps more than the average player.

**Stability: are the groups real?**
Clustering always returns groups, even from noise. So we find the groups on half the games, then on the other half, and check whether they sort the same players the same way (the adjusted Rand index: 1 = identical, 0 = chance). Only groups that come back the same count as stable. The 200-game trial scored 0.71 for 3 groups: promising, not yet stable. On 8,000 games it scored 0.95: the same 3 groups (cities first, roads and settlements, development cards) came back from each half.

**Holding one thing fixed to check a gap (stratifying).**
Cities first won 29.7%, roads 22.3%. Maybe cities players just had better openings? To check, compare them only against players with similar opening pips (three bands). Cities first still won most in every band, so better openings don't explain the gap. What the bands can't remove is dice luck after the opening: a player whose ore rolls come early builds cities sooner and lands in that group, so part of the gap is luck.

**Read early, judge later.**
Players are described at the moment they first show 4 points (Eyal's "you can tell by then"), and only then do we look at who won. Describing them by their final position would mostly find "winners built more", which says nothing.

## 2026-12-13: T2, does trading change the best opening?

**An interaction: a difference of two differences.**
T2 didn't ask "which second settlement wins more?" It asked "does turning trading on change the gap between them?" Without trading, focused openings won 11.5 points less than filling in; with trading, 8.0 less. The interaction is the change: +3.4 points. Measuring a change in a gap needs far more games than measuring one gap, which is why it took 6,000 boards.

**Paired games remove luck that has nothing to do with the question.**
Each board was played 4 ways with the same dice, seat and cards. So when the results differ, the plan or the trading caused it, not a lucky roll. Pairing is what made 6,000 boards enough.

**A real effect can be too small to change the decision.**
Eyal's idea was right in direction: trading does help a narrow opening, and a little more when the skipped resource is common. But the help (3 to 4 points) is much smaller than the cost of skipping resources (8 to 11 points). "Statistically real" and "big enough to change what you do" are two different questions.

**Know what the bot can't do.**
The bot that played the narrow opening keeps playing with a formula that values variety; it doesn't know it committed to a roads plan. So the result is about a narrow opening played by a variety-minded player. A plan-aware player might do better, and that's a question for the Strategizer.

## 2026-12-12 and 13: robber deals

**Comparing things in the same currency.** F scores a position with huge weights on production (100,000,000 per unit) and small ones on cards in hand (about 10 for a useful card). Comparing "being blocked" with "paying a card" on that scale would make every block look a million times worse than any card, so every bot would agree to every deal. The fix was to turn a block into cards: how many cards the hex would have given over the next 6 rolls (the average wait for the next 7), plus the card the robber steals. Two things can only be compared once they're measured in the same unit, like converting dollars and shekels before adding them.

**A fresh pair of eyes finds what tests can't.** All the tests passed, but the reviewer found the bot peeking at an opponent's real hand in one corner of the math, deals restarting after a grudge, and payments slipping through a long grudge. The tests had checked what the code was written to do; the reviewer checked it against what the design said. Each fix then got a test that failed first, so the problem is pinned down for good.

**Save as you go.** Two runs were lost to power cuts because the script saved only at the end. Now it saves after each setting and picks up where it left off, so a cut costs at most one setting's games. Because every game replays exactly from its seed, the saved half and the new half fit together perfectly.

**When an experiment's answer is "it depends on something we didn't model".** T10 asked whether demanding a card on every 7 backfires. Among our bots it changed nothing, because a bot only gets angry at broken promises, not at being asked. So the honest answer is narrow: posting more deals costs nothing among bots that judge every deal; whether people resent constant demands is still open. A result is only as wide as the model behind it.

## 2026-12-12: a day of Lab runs

**A replay check is a free alarm.** The first 1,000 boards of today's opening run were the same games as Gate 1 on 2026-12-08. Games replay exactly from their seed, so the new run had to match the old one game for game: 189 boards where only the strong opening won, 33 where only the weak one did, 778 the same. It matched, which shows that four days of new code didn't change how F plays.

**More games move the estimate, inside its range.** On 1,000 boards the "most pips" opening won 20.3%; on 3,000 it won 18.6%. Neither number is wrong: the smaller run was less precise, and the new number sits inside its range. Always quote the range, not just the number.

**Points and percentages tell different stories.** Trading lifted the weak opening from 5.1% to 7.4% (about half again) and the strong one from 18.6% to 22.9% (about a quarter more). Relatively, the weak opening gained more; in points, the strong one did. For a decision, what matters is points of win chance, so the gap between a good and a bad opening did not shrink.

**Writing the guess down makes a surprise visible.** We guessed trading would erase the small seat-1 edge among bots. It grew instead. Because the guess and the test were written down before the run, nobody can quietly say afterwards "that's what we expected". A surprise that only just crosses the line gets retested on fresh games before anyone believes it.

**"Just touches zero" twice is not a result.** Accepting smaller gains leaned better by about 1 point in two separate tests, each time with the range ending right at zero. It's tempting to add them up or loosen the rule. Instead, a bigger test was planned before seeing more data: to see a 1-point difference clearly takes about 5,000 paired games, and how many games a test needs depends on how small the effect is.

**A finding that doesn't repeat.** On 2026-12-08, 4,000 non-trading bot games showed early seats winning slightly more, with only a 1.8% chance of a tilt that big by luck. Today, 4,000 fresh games showed no tilt at all. A 1.8% chance sounds small, but run enough tests and chance will produce a few of them. That's why a surprising result gets repeated on new games before it counts. The trading bots' seat edge did repeat (p 1.1% on the new games), so that one stands.

## 2026-12-11: Phase 4, a bot that trades with judgment

**Judging a trade by its effect on the position.** The Trader doesn't follow a fixed price list. It tries the trade on a copy of the game and asks "how much better is my position now?", using the same scoring formula F uses for every move. Then it asks the same about the other player, and subtracts that, weighted by how dangerous the other player is: their gain counts more the further ahead of me they are. Against a runaway leader the weight can turn negative, so helping a trailing player becomes a plus. That's "don't trade with the leader" and "team up against the leader" as weights, not laws.

**Estimating what you can't see.** Almost everything in Catan is public, so a careful player can count every hand. The one gap is a steal between two other players: you see a card move, not which one. The tracker handles it with expected values: if the victim held 2 brick and 1 ore, the thief now holds "2/3 of a brick and 1/3 of an ore". Expected values are the right average but can fool you: two half-card guesses add up to one whole card that may not exist. So the tracker also remembers *that* it guessed, and only calls a hand certain when no guess is involved.

**Paired comparisons: let luck cancel out.** To compare two dial settings, both play the same boards with the same dice in the same seat. Each game gives a difference: did the change turn a loss into a win, or a win into a loss? Most games end the same way both times, so luck mostly cancels and a small difference shows up with far fewer games. The same idea as Gate 1's strong and weak openings on the same board.

**Tuning versus overfitting.** Trying many settings and keeping the best one is a trap: with 13 candidates, one of them will look good by luck. Round 1 showed this: two changes had ranges entirely below zero with 500 games, and both moved back toward zero with 1,000. Three defenses were set before running: a strict rule (keep a change only if its whole range is above zero), a second, bigger round, and a held-out check on games never used in tuning. The tuning kept nothing, and that's a real answer: the starting dials were already about as good as anything in the grid, except for two clearly bad settings.

**A test that can only say zero.** The held-out check compared the final dials with the starting dials, but nothing changed, so it compared a setting with itself. Games replay exactly, so it came out at exactly 0.0. That's not a finding about Catan. It only shows that games replay exactly; it can't tell whether tuning overfitted, because nothing was kept. A check that can only give one answer tells you little.

**Fixing the rules before seeing the data.** Gate 2's pass rule (the never-trader's whole range below 20%) and the tuning's keep rule were written into the design before any game ran. If you pick the rule after seeing the numbers, you can make almost anything pass.

**Tests check the code, a review checks the design.** All the tests passed, yet a fresh reviewer found the human-like table using a different yardstick from the one we designed ("does this let me build something new?" instead of "does this bring me closer to a settlement or city?"). The tests had checked what the code did, not what the design said. Fixing it changed the result: trades at that table went up by about half, and the never-trader's win rate fell from 18.1% (a thin pass) to 15.7%. A result is only as good as the match between the code and the plan.

## 2026-12-10: Phase 3, keeping the whole game

**A record of events beats a summary.** A bank statement lists every payment; a balance only says what's left. Phase 2 kept only the balance of each game (seat, start, final points, who won), so any new question meant replaying the games. Now every move is kept, like the statement, and any summary (when the first city came, which cards came from harbors) is worked out from it in seconds. Database people call this an "event log".

**Bookkeeping that must balance is a free test.** Each card a player gained, minus each card they spent, must equal the hand they end with. But because we read the hands straight from the game, that sum always balances: it can't catch a mistake. So the real check asks something the recording doesn't guarantee: did each move change the cards the way the rules say? A city must cost exactly 3 ore and 2 wheat, a 7 gives nobody anything, a stolen card leaves one hand and arrives in another. A check is only worth something if it *could* fail.

**Replaying old results is a test.** Games are fixed by their seed, so Phase 2's 4,000 games were played again with the new recorder switched on. If recording had changed anything (a single different bot decision), the totals would differ: 337,193 dice rolls is a number no changed game is likely to hit by chance.

**When a check fails, ask whether the data or the check is wrong.** The first full run stopped on one game out of 4,000: a player who didn't win had 10 points. The check assumed that can't happen. Replaying that game move by move showed it can: a settlement cut one player's road, Longest Road jumped to a third player, and two players reached 10 on the same move. The data was right; the check's assumption was wrong. Fixing it meant changing the check, not the data, and the investigation measured a known rule difference along the way (15 games in 4,000 ended on someone else's turn).

**Tables are stored in columns, and in parts.** Parquet files store each column together (all the turn numbers, then all the seats), which makes them small and fast to load. A batch is saved in parts of 250 games, so a big batch never has to fit in memory at once.

## 2026-12-10: Phase 2 done; a check by a different route

**Checking by a different route.** The tests compared our board with Catanatron's using code. The hand check compared them a different way: the simulator's own description of each settlement against the app's tooltip, by eye. Two independent routes agreeing is stronger than the same route twice, because a mistake would have to fool both. It's the same reason Phase 1 ended with adding up pips by hand.

## 2026-12-08: The simulation engine, and the first controlled test

**A controlled test beats a correlation.** Across 4,000 ordinary bot games, players with better starts won a bit more, but they also chose those starts, so we can't tell the start from the player. Gate 1 removes that: each board is played twice, the only difference being one player's opening, with the same seat and the same dice. The difference in wins (15.6 points) can only come from the opening. Same idea as a medical trial: same patients, one change.

**Sharing the dice (common random numbers).** Our runner rolls its own dice from a seeded stream, so both versions of a board see exactly the same rolls. Dice luck then cancels out of the comparison, and fewer games give a clear answer. On 778 of 1,000 boards both versions ended the same way; the answer comes from the 222 where they differed.

**"Most pips" is a rule, and rules break.** Forcing the opening with the most pips won only 20%, below the 25% an ordinary bot gets, because it gave up resource variety (3.7 of 5 resource types vs 4.7). More production of the wrong things lost to slightly less production of everything. Against these bots, anyway; that's a lead to check, not a law.

**Testing a stated direction vs searching.** "Are the 4 seats unequal at all?" spreads its attention over every possible pattern, so it's a weak test for one specific pattern. Yesterday's games suggested one direction: earlier seats win more. Testing just that direction on fresh games is sharper (1.8% chance by luck, vs 13% for the general test). This only works because the direction was stated before looking at the new games. Picking the direction after seeing the data would be fooling ourselves.

**Tests that catch the right mistakes.** When new tests pass on the first try, it's worth breaking the code on purpose to see them fail. For the translator, two deliberate bugs (wrong tile order, harbors shifted one spot) were both caught. A test that can't fail proves nothing.

## 2026-12-07: Measuring the simulator's bots

**Fair share, and testing one bot against three.** In a 4-player game, a bot exactly as good as its opponents wins 25% of the time. To measure a bot, seat it against three copies of another and see how far from 25% it lands, with a range. AlphaBeta against three F bots won 36.9% of 350 games (95% range 32% to 42%): clearly better, because the whole range sits above 25%.

**Looking ahead costs time.** F looks one move ahead and scores the result with a formula. AlphaBeta looks two moves ahead and averages over every possible dice roll. That extra look-ahead made it stronger, and about 30 times slower: roughly 6 seconds of thinking per player per game against 0.2 seconds. Strength vs speed is a real trade-off: a slow bot means fewer games, and fewer games means wider uncertainty.

**Tiny details decide behavior: ties.** F never accepts a trade, but nobody designed it that way. Accepting doesn't change its score until the trade completes, so "accept" and "reject" tie, and a tie goes to whichever option is listed first, which is "reject". Before trusting what a bot does, check how it breaks ties.

**A seed isn't enough: hidden randomness.** We gave every game a seed, yet the same seed produced a different game on a second run. A second, hidden source of randomness: Python shuffles the order of some internal lists on every run (a security feature), and the bots break ties by that order. Fixing that order too makes every game replay exactly. The lesson: "reproducible" is something you test by running twice, not something you assume.

**Perfect vs hidden information.** In real Catan you can't see other players' cards. Some bots partly can: AlphaBeta plans as if it counted every card perfectly. So the bots play a slightly easier game than humans do, and results get that label.

**Correlation is a preview, not the test.** In 1,000 bot games, players who started with 22 to 24 pips won 31% vs 20% for 18 pips or fewer. That shows the bots respond to their start, but they also chose those starts themselves. The real test (Gate 1) assigns good or bad starts on purpose, so the start is the only difference.

## 2026-12-01: What the strategy and trading research taught

**Opinion, model, or data?** Most Catan strategy advice is expert opinion, some is math models (which assume no robber and no trading), and very little is measured game outcomes. Knowing which kind a claim is tells you how much to trust it. The strategy library labels every claim this way.

**Thresholds vs "more is better".** In the only outcome data, bad openings lose 10 to 20 points of win rate, but the best and second-best openings win equally often. So the lesson is "stay above the bar", not "always squeeze out one more pip". When two options are statistically tied, the honest answer is "they're tied".

**Mechanical and reverse-causal statistics.** "Players with VP cards win more" is partly arithmetic: a VP card *is* a point. "Monopoly played late wins more" is backwards: the winner's last move is late by definition. Before trusting a statistic, ask whether the result could be causing the number.

**How many games a test needs.** To tell a 30% win rate from 25% takes about 1,250 games per option; to tell 27% from 25% takes about 7,500. Small differences need big samples. A trick to need fewer: give both options the same boards and the same dice, so the only difference is the decision.

**Harbors set the price in every negotiation.** A player with a matching 2:1 harbor never needs to pay more than 2:1 to a person, so harbors cap what anyone can charge them. Negotiation theory calls this your best alternative to a deal.

**Cheap talk.** A promise that can't be enforced ("I won't rob you") is cheap talk. It still works between people who expect to play together again, and much less between strangers online.

## 2026-11-30 (evening): Licenses, and how the tool will judge a board

**Licenses.** A license is a permission slip for code. No license means others may look but not reuse. MIT means anyone may use, change, share or even sell the code, as long as the copyright notice stays with it, and the author isn't liable for anything. GPL (copyleft) adds one condition: anyone who hands out a program built on GPL code must share that program's code under the GPL too. Running it on your own computer or a website doesn't count as handing it out. Data has its own licenses (Creative Commons), separate from code. This project's code is MIT; it uses Catanatron (GPL) without copying it in.

**Judge the real options, not a rule.** "Take the highest pips" is a rule, and rules break: if you pick fourth and the high-pip spots are gone, or taking them leaves you with wood and brick twice, the rule gives bad advice. Instead, the tool will list what's actually available at your picks, play each option out many times with bots that adapt like good players, and count which wins most. Strategies aren't chosen up front; they emerge from what wins on this board, and then get a familiar name.

**Reading a plan from the winning games.** Once the best opening is known, the winning simulated games show the plan: what got built first, when the first city came, whether Longest Road or Largest Army decided it, and which resources had to come from trades or harbors.

## 2026-11-30 (later): Phase 1 step 5 (seeing the board)

**Showing "how much" without numbers everywhere.**
Each spot is a dot, and the dot's *area* grows with its production. Area, not width, because our eyes judge size by area: a dot twice as wide looks four times bigger. So the radius grows with the square root of the pips, and a 12-pip spot really does look about 4 times a 3-pip spot.

**Details on demand, and nothing hidden behind them.**
Hovering a spot shows what it touches and its pips; the same numbers are always in the tables too. That's a good rule for any chart: hovering is a shortcut, never the only way to read a value.

**Typical vs actual (a baseline).**
The scarcity table compares each resource's pips with what's typical for its number of hexes: hexes x 3.2, since the average number token is worth 58 / 18 = 3.2 pips. Ore has 3 hexes, so about 9.7 pips is typical. A board where ore has only 6 pips is ore-scarce, so ore is worth more there. Comparing to a baseline turns a raw number into a judgment.

## 2026-11-30: Dice, randomness, and Phase 1 step 4 (random boards)

**Random dice vs balanced dice.**
Random dice are like real dice: every roll is independent, and a 7 is always 6 in 36 no matter what came before. So the odds of each roll are fixed, but over one game the counts can wander a lot. Balanced dice are the opposite trade: Colonist draws from a deck of the 36 dice combinations instead of rolling, so a combination that came up can't come up again until the deck is reshuffled (at 12 cards left). That forces the counts over a game close to the expected odds. On top of that, the same number twice in a row is made 30% less likely. Think coin flips (random) vs drawing cards without putting them back (balanced). Either way, pips are the right measure of a spot; balanced dice just mean less luck inside one game.

**What's random on a board and what isn't.**
Random every game: the terrain layout (so where the desert is), the harbor types, and where the number spiral starts and which way it turns. Fixed: the shape, the harbor spots, and the order of the numbers along the spiral. That makes about 44 quadrillion possible boards, but given where the desert is, only 12 possible number layouts.

**Repeatable randomness: seeds.**
A computer's "random" numbers come from a formula started by a seed. The same seed always gives the same board. That lets us rerun any experiment and get exactly the same result, and come back to an interesting board later just by its seed.

**Generate, check, retry.**
For fully random numbers, the rule "red numbers can't touch" is enforced the simple way: deal the tokens, check, and redeal if it breaks the rule. It takes about 7 deals on average. This trick (called rejection sampling) is a common way to get random results that obey a rule.

## 2026-11-29 (later still): Simulation-first, and Phase 1 step 3 (harbors, distance rule)

**Why simulate, and its catch.**
With no big human dataset available, we'll make our own data: play thousands of games with bots and count what wins. The catch: bots aren't people, so a simulation tells you what wins *against those bots*. We keep it honest by using strong bots, checking that a recommendation holds against different opponent styles, and comparing the bots' basic numbers with real games.

**Fixed vs variable.**
Some parts of a board never change: the shape and the 9 harbor spots. Others change every game: terrain, numbers and harbor types. The code keeps them apart. Fixed parts live in the board's shape, and variable parts live in each board. Eyal's screenshots are what proved the harbor spots are fixed.

**The distance rule is a graph rule.**
A settlement takes its own corner and its 2 or 3 neighbors out of play: 3 corners on the coast, 4 inland. With 8 settlements in the opening, a big part of the 54 corners disappears fast. That's why draft order matters even when seat order barely changes win rates: it decides which spots are still open when you pick.

## 2026-11-29 (later): Screenshots and the first real data

**Confirming a hypothesis.**
The spiral hypothesis predicted all 18 numbers on each board, given where the desert is. All 4 of Eyal's screenshots matched exactly. A random arrangement would match with odds of about 12 in 25 trillion, so one exact match is already near-certain proof, and 4 settle it. The more precise a prediction, the more a match means.

**Small samples make big-looking differences.**
In 50 games, seat 2 won 36% and seat 1 only 16%. That looks huge, but with 50 games each number has a range of about ±12 points, and equal seats would produce a spread this big about 1 time in 5. "Not enough evidence" is not the same as "no effect": 50 games simply can't see a small effect.

**Skill hides inside the data.**
The person who recorded the games won half of them, double the 25% an average player wins. They also picked slightly better starting spots. So "better starting spots go with winning" is tangled with "this player is good": a better player picks better spots *and* plays better afterwards. That's correlation, not proven cause.

**The shuffle test (a permutation test).**
To ask "could this gap be luck?", pretend a random player in each game was the winner, thousands of times, and see how often those fake winners look as different as the real ones. Winners' starting spots were 1 pip better; fake winners got a gap that big only 0.2% of the time. So the gap is real for these games, even if its cause is tangled.

**Decision vs luck at the start.**
Winners started with about 1 more pip (a decision), and their starting numbers rolled about 4% more often than expected (luck, worth roughly 0.8 pip). In these 50 games both mattered, by similar amounts. One game tells you nothing; 50 begin to show the pattern.

**Fair dice still swing.**
Across all 3,214 rolls the dice were fair. Inside single games, 7s ranged from 5% to 27% of the rolls, against an expected 17%. Over many games luck evens out; within one game it doesn't have to.

## 2026-11-29: Board setup research and Phase 1, step 2 (production)

**From a noticed pattern to a tested hypothesis.**
Eyal noticed that Colonist boards seem to always have 3 red numbers on the coast and 1 in the second ring. That's an observation. "Colonist uses the official spiral" is a hypothesis: a possible explanation. A good hypothesis makes predictions that could turn out wrong. This one predicts the center hex is always an 11 or the desert, and that the 2 and 12 are always on the coast. One screenshot that breaks a prediction kills the hypothesis. That's what makes it testable.

**A simulation as the referee: pattern or coincidence?**
To know whether a pattern means something, ask how often it would happen by chance. We built 200,000 boards with fully random numbers: the "3 on the coast, 1 inside" pattern showed up 39% of the time. So one board proves nothing. But 10 boards in a row by chance is 0.39 multiplied by itself 10 times, about 1 in 11,000. Under the spiral, it happens every single time.

**Production: expected cards per roll.**
A spot's pips divided by 36 is how many cards a settlement there earns per dice roll, on average. A 9-pip spot earns 9/36 = 0.25 cards per roll, about one card every 4 rolls (counting every player's rolls, not just yours). A city doubles it. This is an expected value: what happens on average over many rolls, not a promise for one game.

**Scarcity.**
Add up the pips of each resource across the whole board and you see what's rare. On the project's example board, ore and sheep have 10 pips each while wood and wheat have 13. Rare resources are harder to get and worth more in trades. All five always add up to 58.

**Balanced dice.**
Colonist has a "Balanced Dice" setting. With it, rolls aren't fully independent: over a game, numbers come up closer to their expected counts than with real dice. Averages still follow the pips, but there are fewer hot and cold streaks.

## 2026-11-25: Working from more than one computer

**GitHub is the cloud copy.**
Every finished step is committed and pushed, so GitHub always holds the latest code and docs. The project folder on a computer is a working copy. What GitHub doesn't hold on purpose: the `.venv` folder (rebuilt with one command) and game data (re-downloaded).

**Push and pull.**
Push sends your commits from a computer up to GitHub. Pull brings GitHub's latest down to a computer. Rule for two computers: push before you stop on one, pull before you start on the other. Python runs the same on Windows and Mac, so the project works on any computer with Python and Git. The README has the setup steps.

## 2026-11-25: Phase 1, step 1 (the board's shape)

**Coordinates: giving every hex an address.**
Each hex gets two numbers, its row and its position along the row. With addresses, "who is next to this hex?" becomes simple arithmetic instead of something typed in by hand. The corners are then found from the shape itself: each hex has 6 corner points, and a point where 2 or 3 hexes meet counts as one corner. That's how 19 hexes x 6 corners = 114 corner points shrink to 54 real corners.

**The board is a graph.**
A graph is a set of things plus the connections between them. Here the things are the 54 corners (settlement spots) and the connections are the 72 edges (road spots). Most Catan rules are graph rules: the distance rule says no two settlements on connected corners, and a road network is a path through the graph.

**Invariants: facts that must always be true.**
Some numbers can be predicted before writing any code: 24 inland corners touch 3 hexes, 12 coastal corners touch 2, and 18 touch only 1. The coast has 30 corners and 30 edges, and 42 pairs of hexes touch. The tests check all of these. If a later change breaks the board, a test fails right away, instead of a strategy quietly coming out wrong weeks later.

## 2026-11-25: Setup

**Git, GitHub and hosting are three different things.**
Git keeps the history of a project's files on your computer. GitHub is a website that stores a copy of that history online (backup, sharing, portfolio). Hosting (like Vercel for the stock project) is what turns code into a website anyone can visit. This project uses the first two. It runs on your own computer, so v1 needs no hosting.

**Keep the recipe, not the cake.**
Big data files (about 7 GB of games) never go on GitHub: it refuses files over 100 MB, and the data isn't ours to republish. Instead, GitHub keeps the scripts that build our tables from the raw data. Lose the tables and you can rebuild them; lose the scripts and you can't.

**A Python environment is like `node_modules`.**
`requirements.txt` lists the libraries the project needs (like `package.json`). The `.venv` folder holds the installed copies (like `node_modules`), private to this project and never committed. So two projects can use different versions of the same library without clashing.

**Luck has a size, and you can measure it.**
Someone found win rates by seat of 24.9%, 25.0%, 25.2% and 25.0% over about 41,000 games each. Even if every seat were exactly equal, luck alone would push each number up or down by about 0.4 points. All four differences are smaller than that, so they tell us nothing. The bigger the sample, the smaller the luck. With only 100 games, luck alone could move a win rate by about 8 points.

**Reverse causation.**
The same analysis says Monopoly played in the last 10% of the game wins 57% of the time. But the game ends right after the winning move, so the last card played is usually the winner's. Winning causes the late Monopoly; the late Monopoly doesn't cause the win. Ask "could the result be causing the thing, instead of the other way around?"

**Dice odds come from counting.**
Two dice have 36 equally likely combinations (6 x 6). A 7 can be made 6 ways, a 6 or 8 in 5 ways, down to a 2 or 12 in 1 way. Those counts are the pips on the number tokens. The project's first test counts all 36 combinations in code and checks they match the pip table.
