# Trading and the Human Game

How people trade and negotiate in Catan, what AI research found about trading, what our simulator can and can't do, and our plan for modeling it. **Every entry is someone else's claim, not our finding**, labeled by evidence. Our own results go in `FINDINGS.md`.

**Last updated:** 2026-12-13 (section 9: robber deals built, T9 and T10 tested). 2026-12-12: first results for T2 and T13. Earlier: 2026-12-07 (section 7a: Catanatron's bots tested). Built from the research report `reports/Catan strategies and trading.md`, which has the full sources.

---

## 1. Bottom line

- **Trading matters a lot between bots.** In 10,000-game simulations, a bot that never trades wins **12.7%** instead of a fair 25%; one that only accepts offers wins 16.2%. Adding trading lifted a search bot from 41% to 58%.
- **Catanatron's bots never offer a trade.** Its engine supports trades between players, but out of the box every simulated game is bank-and-harbor trading only. That inflates harbors' value and erases the leverage of holding a scarce resource. They don't accept trades either: the value-function bot rejected all 2,148 offers we made, and the search bots crash when offered one (checked 2026-12-07, section 7a).
- **Our assumption is only partly tested.** We assumed trading "rarely changes which opening is best" (`DECISIONS.md`, 2026-11-30). No published work tests this either way, so it's the first trading experiment to run (T2). A first piece (2026-12-12): among our bots, a good opening matters at least as much with trading on as without. T2 (2026-12-13): trading helps narrow openings by 3 to 4 points but fill in stays best (`FINDINGS.md`).
- **Human negotiation runs on cheap talk.** Promises not to rob, boycotts of the leader, threats and grudges are all legal as talk and none are enforceable.
- **The best human evidence is small:** in a lab study (49 players), people accepted a lopsided 2-for-1 offer **72%** of the time when it advanced the build they had planned, but only 22% when it pulled them off their plan.

## 2. The rules of trading

**Official** (Catan FAQ and rules):
- Only the player whose turn it is may trade; the others can't trade among themselves.
- Every trade swaps resource cards both ways: no gifts, no credit, no secret trades, no paying cards for a service (like being spared by the robber).
- After a 7, nobody trades until the robber has moved. You can't use someone else's harbor.
- Lopsided trades are legal, future trades may be discussed but bind no one, and players may lie about their hands.

**Colonist** (community guidelines): trading, deals and alliances are allowed. Forbidden: agreeing in advance who wins, gifting cards to a chosen winner, throwing a game (kingmaking), and targeting one player all game out of spite.

**A tension:** Colonist's strategy guide says paying a card to avoid being blocked is almost always worth it; the official FAQ forbids paying to avoid the robber. On Colonist it just takes the form of a lopsided (legal) trade.

## 3. How strong players trade

- **Price scarcity:** ask a lot for scarce resources, offer little for abundant ones; hold cards you'll need soon, especially scarce ones.
- **Starve the leader:** almost never trade with the leader unless it helps you a lot, you're far behind, or the race for first is close. Judge the leader by production (cities count double), cards held, and road and army potential, not just points. Even a fair 1:1 with the leader helps the leader more.
- **The relative-gain test:** a trade is good when you gain more than your partner. Sometimes that means refusing a deal that looks good for you because it lifts a rival more.
- **Trade for builds:** trade for what you can use this turn.
- **Harbors set the price ceiling.** A player with a matching 2:1 harbor never needs to pay worse than 2:1 to a person; a player without one faces 4:1. That's why a leader with a harbor can shrug off a boycott. (Negotiation theory calls this your best alternative to a deal.)
- **Timing:** player trades beat bank trades early; once the average score passes 5, cut back on key trades and lean on harbors.

**When a bad-looking trade is right:** when it completes a build now, saves half your hand from a 7 (getting under the discard line), or buys protection you value more than the card. Wrong when it feeds the leader or a direct rival.

**The lab study** (49 Catan players, 40 positions each, every offer a 2-for-1 against them):
- Accepted 71.5% of offers that advanced their planned build (348 of 487), and every offer needed to carry out the plan.
- Accepted 21.9% of offers that pulled them off their plan; one sentence explaining what the trade would enable raised that to 33.2%.
- Experienced players accepted plan-breaking offers half as often as novices (13.8% vs 31.2%), but were moved *more* by a good argument.
- The most persuasive argument: the trade lets you use a harbor. The least: it lets you block someone.

## 4. Promises, threats, grudges and ganging up

- **Promises are cheap talk:** "I won't rob you", "I'll trade you later", "help me stop him". Real human game logs contain ore-for-wheat offers sweetened with a promise not to rob. Colonist's blog names no-block deals (cards for not being robbed) and non-steal deals (block without stealing). All non-binding.
- **Robber deals are trust games:** the roller must move the robber before any trade, so someone has to go first and trust the other.
- **Extortion limits itself:** don't demand too much or too often, and don't rob the same player twice in a row when nobody clearly leads; the victim turns against you. Even the 2025 world champion skipped a spot that would have hurt two rivals, to avoid early enemies.
- **Ganging up has a free-rider problem:** each trailing player gains when *someone else* spends a robber or boycott on the leader. Table talk is how players coordinate it.
- **Kingmaking** (a player who can't win decides who does) is reportable on Colonist.
- **Reputation is thin online:** Colonist's karma only tracks leaving games; the embargo button (blocking trades with a player) sits in their profile. In leagues among regulars, being liked helps at the table. **No data** measures how often promises are kept, how often robberies lead to embargoes, or how long grudges last.

## 5. Trading on Colonist

- 4-player ranked: 10 points, 7-card discard limit, 60-second turns, hidden bank card counts, visible hand sizes.
- Trade window (2023 redesign): every opponent's response shows live, counteroffers are allowed, several players can accept one offer and the offerer picks among them, open offers like "one sheep for anything" are possible. So each trade is a small auction: the active player can pick the partner who gains least, usually whoever is furthest behind.
- Games are short (about 14 minutes on average in early 2023), leaving room for only one or two offers per turn.
- Second place earns rating in 4-player ranked and leaving costs karma, which should reduce spiteful kingmaking.
- Players report that Colonist's own bots always rob the point leader.
- Ranked 1v1 has almost no player trading.
- **No study** measures trade frequency, acceptance or embargo use on Colonist.

## 6. What AI research found

- **JSettlers** (2003): bots plan the fastest route to 10 points and trade to execute it, refusing anyone at 8+ points.
- **Edinburgh simulations** (10,000 games per condition, one modified bot vs three standard): never trading 12.7%, accept-only 16.2%, a "super-persuader" against maximally gullible opponents just over 38% (a ceiling). **Boycotting the leader works best when triggered at about 7 points** (26.1% vs 25%); at 8 it's too late. This assumes the other players go along with the boycott.
- **Search with trading** (Rubin et al. 2017): adding a trade module lifted a search bot from 41.3% to 58.2% against three JSettlers bots (game count not stated, about ±7 points). Against opponents who never trade, it gained nothing.
- **Learned agents:** most deep-learning Catan agents refuse all trades. One 2018 agent handled full rules with trading (steered by preferences mined from 60 human games, capped at 3 offers per turn) and won up to 53.7% against strong hand-coded bots over 2,000 games.
- **Humans vs negotiating bots** (62 games, 9 to 17 per bot type): improving the bots' *general game strategy* mattered more than their negotiation. Samples too small for strong claims.
- **Language models:** none has negotiated Catan well. The best result had a model write code for a Catanatron bot (54% vs AlphaBeta in 1v1); a model picking moves directly won 16% of 20 games. A 2025 thesis bot won 5 of 40 ranked Colonist games against humans and never traded with them.

## 7. Catanatron and trading (from its code, December 2026)

- The engine supports player-to-player trades (offer, accept, reject, confirm, cancel) since September 2022. An offer is 10 numbers: 5 resource counts given, 5 asked.
- **No built-in bot ever offers a trade**: offers are left out of the moves bots choose from, because the possible offers are unlimited. A custom player can offer on its own turn after rolling.
- Responders can only accept or reject: no counteroffers. The offerer confirms one acceptor or cancels.
- Bank and harbor trades work normally. The reinforcement-learning interface has only those.
- Defaults match the base rules: 10 points, discard above 7, no friendly robber.
- Bot strength: the docs call AlphaBeta (2-move search with a value function) the strongest, but the published leaderboard is 1v1 with only 15 to 25 games per top pairing (about ±15 to 20 points of uncertainty). The base value function looks at only one opponent.
- **To check before relying on it:** (1) the value-function bot probably rejects every offer (a tie in its scoring goes to "reject"); (2) whether the search bots can see opponents' hidden cards; (3) how fast AlphaBeta runs in 4-player games.
- JSettlers2 has ready-made trading bots but is Java, slow (about 2 minutes per 4-player game) and an older design.

### 7a. Checked on 2026-12-07 (Catanatron 3.3.0, our own tests)

Method and full numbers: `docs/FINDINGS.md` (2026-12-07), scripts `scripts/bot_trade_test.py` and `scripts/bot_benchmark.py`.

1. **The value-function bot (F) rejects every offer: confirmed.** A test bot offered a trade once per turn. F answered 2,148 offers and rejected all 2,148: 1,107 fair 1-for-1 offers and 1,041 generous 2-for-1 offers in F's favor (20 games each). The random-style bots (R, W, VP) did accept some, at random, which shows the offers themselves worked. Reason, from the code: accepting doesn't change F's score until the trade goes through, so "accept" and "reject" tie, and the tie goes to "reject", which is listed first.
2. **New: the search bots crash on any offer.** AlphaBeta (any depth), Same-Turn AlphaBeta and MCTS stop with an error ("Unknown ActionType REJECT_TRADE") the first time someone offers them a trade: their search has no case for answering a trade. So in Catanatron, games with player trading can only include our own bots, F, or the weak random-style bots, unless we answer offers for the search bots ourselves.
3. **New: an engine bug in trade order.** After an offer, the engine asks every other player in seating order, but it forgets to skip the offerer: the offerer is asked to answer its own offer whenever it isn't seated first (1,408 of 1,581 test offers: the offerer sat first in only 2 of the 20 test games). A built-in bot then rejects its own offer, which does no harm; our own trading bots must reject their own offers too.
4. **Hidden cards (from the code):**
   - F looks only at its own hand and public information when scoring a move. One small leak: to score a robber move it tries the steal on a copy of the game, so the card it "imagines" stealing is drawn from the victim's real hand.
   - AlphaBeta assumes perfect card counting: it scores Monopoly using opponents' real hands, and inside its search the opponents' possible moves come from their real hands. At the default depth (2 moves ahead) the search rarely reaches an opponent's move, so this rarely matters. It does not peek at the development card deck, and it treats a robber steal as equally likely to be any of the 5 resources.
   - The Victory Point bot (VP, a weak bot we won't use) does peek: it sees whether the next development card is a victory point.
5. **AlphaBeta's speed in 4-player games:** about 60 to 110 milliseconds per decision, so a game with 4 AlphaBeta bots takes about 20 to 50 seconds, against under 1 second with 4 F bots. Details and strength in `docs/FINDINGS.md`.

## 8. Our plan for modeling trading

A ladder from simple to advanced (details in the report):

| Level | Model | Status |
|---|---|---|
| 0 | Bank and harbors only | Catanatron's default |
| 1 | Fixed rules: offer 1:1 for the cards that complete your next build; accept if it lets you build now or raises your position; refuse anyone at 7+ points; 1 to 3 offers per turn | Replaced by judgment (below), at Eyal's direction |
| 2 | Level 1 plus an acceptance probability with a **generosity knob**, calibrated to the lab rates (72% plan-fitting, 22% plan-breaking, 33% with an argument) | **Built** as the human-like table setting |
| 3 | Relative-gain test: accept only if you gain more than the proposer, with a penalty growing with the proposer's points | **Built**, as a weight that grows with the partner's lead (caution) |
| 4 | Search that weighs accepting vs declining | Later, if fast enough |
| 5 | Opponent modeling: track likely hands; reputation and grudges as switches | Hand tracking **built**; reputation and grudges later |
| 6 | Acceptance learned from human trade logs | Needs data we don't have |
| 7 | Reinforcement-learning negotiator | Much later |
| 8 | Language-model negotiator | Not planned (negative evidence) |

**Rules for using it:**
- **Calibration check first (T1):** a never-trading bot among three traders must fall well below 25% (near 12.7 to 16.2%). If it doesn't, the trading layer isn't working.
- **Report every result under bank-only play and at least two generosity settings,** so the trading assumption is always visible.
- Promises, tributes and grudges come later as switchable rules, with their honesty rates as inputs, never outputs.
- The real calibration source for how people accept trades will be Eyal's own Colonist games.
- **Engine limits (section 7a):** our trading bots must reject their own offers (engine bug), and any search bot in a trading game needs our code to answer offers for it, or it crashes.

### 8a. The Trader, as built (2026-12-11)

Design: `docs/superpowers/specs/2026-12-11-phase4-trading-design.md` (approved by Eyal). Code: `src/catan/sim/trader.py` and `src/catan/sim/tracker.py`. Results: `docs/FINDINGS.md` (2026-12-11).

**Eyal's direction:** trades need judgment, not fixed formulas. Rules of thumb (don't trade with the leader) are weighted defaults that can be broken when a trade is worth the risk. Price like a market. Track cards and aim offers at whoever needs what you give. Judge by the current position, with no look-ahead. Learn across games by tuning the dials. Team up against a clear leader.

**How it plays:** every move that isn't a trade is F's move. On top of that:
- **Judging a trade:** value = my gain − w × their gain + swing bonus.
  - **Gains** are F's score of the position after the trade minus before, tried on a copy of the game. The partner's gain is judged from my *estimate* of their hand, never their real one.
  - **The weight w** = caution × max(0, partner's points − my points + 3) / 5, minus team_up × max(0, leader's points − partner's points − 1) / 5. The leader is the third player with the most visible points. A partner 3 or more points behind me doesn't count against me; against a runaway leader, w can go below zero, so helping a trailing partner becomes a plus.
  - **Swing bonus:** if the leader is at least 2 visible points ahead of the partner, and the trade could newly let the partner take Longest Road or Largest Army from the leader, the trade gets team_up x 25 extra in F's score units (about the value of one or two good trades). The design described it as "like the leader losing 2 points"; in F's units a point is worth vastly more, so the bonus as built is a nudge, not a 2-point swing.
- **Answering an offer:** accept if the value is above min_value (on the human-like table, then only 72% of the time if it brings me closer to a settlement or a city by F's own measure, 22% otherwise). Always reject its own offers and offers it can't pay.
- **Making offers** (own turn, after rolling, up to max_offers per turn, never repeating one within a turn): give 1 card of a resource I hold for 1 I'm short of. An offer is only made if some opponent probably holds the card (by the tracker) and would probably say yes by their own judgment. **Push:** when two or more opponents lack what I give, ask for 2 instead of 1, with chance `push`, if someone would still accept. **Desperation:** when no 1-for-1 would be accepted, give 2 for 1, with chance `desperation`, if that completes a build right now. Of the offers left, the one with the highest value for me is made.
- **Choosing a partner:** the acceptor for whom the trade's value is highest; on a tie, the one with fewer visible points.
- **Card tracker:** sees everything Colonist shows. A steal between two others is spread by the victim's known cards; when the stolen card could have been more than one type, both players are marked unsure. Right 100% of the time when it says it's certain (`FINDINGS.md`).
- **Randomness:** the Trader's coin flips come from its own stream, seeded by the game and the player's color, so games still replay exactly.

**The dials and their values:**

| Dial | Meaning | Value | From tuning |
|---|---|---|---|
| caution | how much a leader's gain counts against mine | 1.0 | 2 is much worse (-9 points of win rate) |
| push | how readily I ask 2 for 1 | 0.5 | 0 and 1 no clear difference |
| desperation | how readily I give 2 for 1 to complete a build | 0.5 | 0 and 1 no clear difference |
| min_value | how good a trade must be (in F's score units; most 1-for-1 gains are 2.5 to 12.5, the largest seen 22.5) | 2.0 | 5 is much worse (-8 points); 1 slightly better but not proven (+1.4, range -0.0 to +2.8) |
| max_offers | offers per turn | 2 | 1 and 3 no clear difference |
| team_up | how much helping a trailer against the leader counts | 0.5 | 0 and 1 no clear difference |
| table | open (accept whenever judgment says yes) or human (72% if the trade brings me closer to a settlement or city, else 22%) | reported at both | a setting, not tuned |

**Known quirk of F's formula (from the tests):** F weighs progress toward a settlement heavily, so trading away a sheep to complete a city can score *lower* than keeping it. The Trader inherits F's sense of value, quirks included.

## 9. Trading hypotheses to test

| # | Hypothesis |
|---|---|
| T1 | A never-trading bot among three traders wins well below 25%; an accept-only bot lands in between (calibration). **Tested 2026-12-11: passed** (never-trader 14.5% and accept-only 19.3% at the open table, 15.7% and 20.4% at the human-like one; `FINDINGS.md`) |
| T2 | **Turning player trading on changes which opening is best on a board** (the first experiment: tests our own assumption). **Partly tested 2026-12-12:** the gap between a strong and a weak opening holds with trading on (13.5 points without, 15.5 and 14.3 with), and "most pips" still falls short of 25%. **Tested 2026-12-13 (6,000 boards):** trading closes the gap between a narrow (focused) and a fill-in second settlement by +3.4 points (range +2.0 to +4.8), but fill in still wins clearly with trading (24.7% vs 16.7%). The ranking didn't change for this choice among bots (`FINDINGS.md`, "Fill in vs focused (T2)") |
| T3 | Trading shifts the gap between OWS and wood-brick openings |
| T4 | Harbors are worth less when player trading is on. **Tested 2026-12-16: supported** (6,000 boards, bots): a matching 2:1 was worth 10.5 points without trading and 7.1 with (drop 3.4, range 2.2 to 4.7); a 3:1 6.1 and 3.4 (drop 2.8, range 1.5 to 4.0) (`FINDINGS.md`, "What is a harbor worth") |
| T5 | A leader boycott at 7 points beats one at 8, needs at least two players joining, and fails against a leader with a matching harbor |
| T6 | Even 1:1 trades with the leader lower the acceptor's win rate and raise the leader's, more so near 10 points |
| T7 | Accepting a 2-for-1 only when it completes a build now beats never going below 1:1 and always accepting |
| T8 | When several players accept, choosing the one furthest behind beats choosing at random |
| T9 | Paying a card of the robber player's choice for a card I name, to dodge the robber, pays only if the robber player keeps the deal often enough (find the break-even). **Tested 2026-12-13: agreeing paid at every honesty level tested** (never agreeing cost 8.5 points when robber players always keep their word, 7.7 at 9 in 10, 5.9 at 7 in 10, 2.5 at half; no break-even down to 50%; `FINDINGS.md`) |
| T10 | Demanding tribute on every 7 gains against forgiving players and loses against players who boycott back. **Tested 2026-12-13: no clear difference either way** (-0.4 and -0.1 points). Our grudges come only from broken promises, not from being asked, so resentment of constant demands is untested (`FINDINGS.md`) |
| T11 | A player out of contention can swing the win between the top two by who they trade with |
| T12 | Bank-and-harbor-only bots reproduce the 43k "trade efficiency" pattern, showing it reflects trade mix and wealth, not bad deals |
| T13 | Capping offers at 1 per turn changes little once 1 is allowed; 2-for-1 offers buy acceptance at a measurable cost. **First half supported 2026-12-12:** 1 offer per turn vs 2: +0.3 points (95% range -0.9 to +1.5) on 2,000 fresh games. The 2-for-1 half is untested |
| T14 | Human-like acceptance rates raise a persuading bot's win rate by a measurable but limited amount |

## 10. What no number of bot games will capture

- Persuasion that works by pointing out options the listener hadn't seen, promises whose value depends on trust, and table talk that decides who gets called the leader.
- Spite, revenge, tilt after bad dice, distrust of manipulative players, alliances that form and break.
- Deception and hidden information (a final was won from 4 visible points after an opponent, misreading the hidden threat, offered a 2-for-1).
- Humans miscount cards; bots track perfectly or follow a fixed model.
- Incentives outside winning: rating for second place, karma, friendships, resigning.
- Bot fingerprints: a plan can beat a bot because of the bot's blind spots. People beat the original JSettlers bots 70% of the time, so bot-vs-bot rankings may not transfer to human tables.

So every simulated finding carries its honest label: **what works against these bots, under this trading model, on these rules.**
