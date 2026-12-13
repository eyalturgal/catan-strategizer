# Phase 4, part 1: the trading layer and Gate 2 (design)

**Date:** 2026-12-11. **Status:** approved by Eyal, 2026-12-11.
**Direction (Eyal, 2026-12-11):** trading bots use judgment. They judge each trade on the current position, with risk and without looking ahead. Rules of thumb such as "don't trade with the leader" are weighed, not obeyed blindly. Prices follow supply and demand at the table, read from what a player can see. When someone else is clearly leading, the others team up against them by trading with each other, for example helping a player take Longest Road away from the leader. The dials that shape this judgment are tuned by playing thousands of games and keeping what wins. Deals around the robber ("no block for a brick") come in part 2, right after Gate 2.

---

## 1. Why

- **Catanatron's bots never trade with each other**, so every simulated game so far is bank-and-harbor only. That makes harbors look more valuable than they are and removes the leverage of holding a scarce resource. It also makes games 30% longer than real ones (84 rolls vs 64).
- **Two gates come before any board verdict** (`DECISIONS.md`, 2026-12-01). Gate 2: a bot that never trades, among three that do, must win well below 25%. Published bot studies put it at 12.7%, and 16.2% for a bot that only accepts offers (`TRADING.md` sections 1 and 8). If ours doesn't drop, our traders aren't trading well enough to trust.
- **After Gate 2 comes T2**: does turning trading on change which opening is best? That tests our own untested assumption. T2 gets its own design once Gate 2 has passed.

**Done when:** the trading bots are built and tested, trades are recorded and checked in the game tables, the dials are tuned, and Gate 2's result (pass or fail, with sample size and range) is logged in `FINDINGS.md`.

## 2. Goals, non-goals, anti-goals

**Goals**
- **The Trader**, a bot that plays every move exactly as F does, and also offers and answers trades with judgment.
- **A card tracker** that estimates each opponent's hand from public information only.
- **Dials** for the judgment, tuned from game outcomes and checked on fresh games.
- **Trades recorded** in the Phase 3 tables, and checked like every other move.
- **Gate 2:** run, logged, and judged against a pass rule set in advance.

**Non-goals (later)**
- T2 and the other trading experiments.
- **Deals around the robber (part 2, right after Gate 2; section 7):** "no block for a brick", "no steal for no steal", "no block for no block". They are non-binding promises, so they need bots that keep or break their word and remember who did which.
- Grudges, retaliation and boycotts. These come later as switches, because the opponents are bots that don't remember.
- Counteroffers (the engine has none).
- A machine-learning model of trades.
- AlphaBeta in trading games. It crashes when offered a trade, and the code that answers for it comes with the first AlphaBeta check that needs it.

**Anti-goals (failures even if it "works")**
- **Bots that peek at hidden cards.** The tracker sees only what a player at a Colonist table could see.
- **Trading that disturbs the shared dice.** The Trader's coin flips use its own seeded stream, so "trading on" and "trading off" versions of a game still see the same rolls.
- **Dials that only work on the games they were tuned on** (overfitting). Tuned dials are checked on fresh games.
- **A trader so generous it hands wins away.** Gate 2 and the tuning would both show it.

## 3. Constraints

- **The engine's trading** (`TRADING.md` 7 and 7a):
  - Only the player whose turn it is may offer, and only after rolling.
  - An offer is 5 counts given and 5 counts asked, and goes to the whole table.
  - Each other player accepts or rejects. The offerer confirms one acceptor or cancels.
  - An engine bug asks the offerer about its own offer, so the Trader rejects its own offers.
- **The rules** (`RULES.md`): trades swap cards both ways; no gifts.
- **Repeatable:** the same seed gives the same game, trades included.
- **Speed:** a game with 4 Traders should stay under about 3 seconds, so 1,000 games take minutes, not hours.
- **What Colonist shows:** every dice payout, build, development-card purchase (not which card), bank and harbor trade, player trade, discard, Monopoly and Year of Plenty. A robber steal (on a 7 or a knight) shows which card only to the thief and the victim. Confirmed by Eyal (2026-12-11): steals between other players are the only resource cards you can't see. (Which development card was bought is hidden too, but the tracker follows resources.)

## 4. Approaches

| | Approach | Trade-off |
|---|---|---|
| A | Fixed rules ("offer 1-for-1 for the cards that complete your next build") | Simple, but "your next build" is a fixed priority, the kind of fixed rule Eyal doesn't want deciding things |
| **B** | **F's judgment, extended (chosen)** | Judges trades like every other move, adapts to the board, fast. Eyal extended it: rules of thumb as weights, market pricing, card tracking, dials tuned from outcomes |
| C | Look-ahead search on each trade | Strongest, but about 30 times slower; and Eyal: "judge it by its current position", with learning done across games, not inside one decision |

## 5. The design

### 5.1 The Trader

It plays every non-trade move exactly as F does (`ValueFunctionPlayer`), and adds three things.

**Judging a trade.** For a trade with a partner, the Trader works out:
- **my gain:** F's score of my position after the trade, minus before. F scores by trying the trade on a copy of the game.
- **their gain:** the same for the partner, but on a copy where the partner's hand is replaced by my tracker's estimate. I never use their real hand.
- **the value of the trade** = my gain − w × their gain + the **swing bonus**. The weight w has two parts:
  - **Caution** rises with how far ahead of me the partner is: `caution` × max(0, partner's visible points − my visible points + 3) / 5.
    - A partner 3 or more points behind me: their gain doesn't count against me.
    - Level with me: it counts 0.6 × caution.
    - 2 points ahead: it counts 1.0 × caution.
    - A player close to winning can still take a risky trade, because the weight depends on the gap between the two players, not on a fixed points limit.
  - **Teaming up** lowers it when a third player is clearly leading: minus `team_up` × max(0, leader's visible points − partner's visible points − 1) / 5. The leader here is whoever has the most visible points, other than me and the partner. Against a runaway leader, w can go below 0, so helping a trailing partner becomes a plus for me: they compete with the leader for the same spots, Longest Road and Largest Army.
- **The swing bonus:** if the trade lets a trailing partner take Longest Road or Largest Army from the leader, it counts like the leader losing 2 points, times `team_up`.
  - Longest Road: by my estimate of their hand, the cards make roads that could lift their longest road past the leader's.
  - Largest Army: the cards complete a development card when they are one knight short of passing the leader.
  - This is a reading of the board, like a player saying "this gets them Longest Road", not a search.

The Trader **accepts** an offer when the value is above `min_value`, and then only with the table's acceptance chance (5.3). It always rejects its own offers.

**Making offers.** Once per decision on its own turn, after rolling, while fewer than `max_offers` offers have been made this turn:
1. **Candidates:** give 1 or 2 cards of one resource I hold; get 1 card of a resource I'm short of. No offer already rejected this turn.
2. **Who could accept:** from the tracker, the opponents who probably hold the card I ask for, and whose own judgment would probably say yes (their value, by my estimate, is above `min_value`). An offer nobody could accept isn't made.
3. **Price, like a market:**
   - Start at 1-for-1.
   - Ask 1 card for 2 when what I give is something the others lack and need: across the table, the tracker counts how many opponents are short of it. `push` sets how readily.
   - Give 2 for 1 when the trade completes a build right now and no 1-for-1 would be accepted. `desperation` sets how readily.
4. **Make** the candidate with the highest value for me that someone could accept, if that value is above `min_value`. Otherwise play on as F.

**Choosing a partner.** When several players accept, confirm the one for whom the value is highest (their gain counting least against me, or most for me when teaming up against a leader); on a tie, the one with fewest visible points.

**Others' trades count too.** The tracker sees every trade between other players, so each Trader's picture of who holds what, and who is catching up, stays current.

**Randomness.** The Trader's coin flips come from its own stream, seeded by (game seed, seat). They never touch Catanatron's random stream or our dice.

### 5.2 The card tracker

Each Trader keeps, for every opponent, a count of each resource it knows they hold, plus a count of unknown cards. It updates after every move, from the change in every hand, seen through what Colonist shows:
- **Everything except steals is fully visible:** dice payouts, builds, purchases, bank and harbor trades, player trades, discards, Monopoly and Year of Plenty.
- **A robber steal** is fully visible to the thief and the victim. Anyone else sees the victim lose 1 unknown card and the thief gain it. The tracker guesses its type in proportion to the victim's known cards, and updates the guess when later moves reveal it (for example, a player spending a brick they weren't known to have).
- **Hand sizes are always exact,** because they are public.

The runner already passes each move to a recorder. It also tells every player that wants it, after each move, and the Trader uses that.

**Checked by:** comparing the tracker's estimate with the true hands over many games. It should be exact for any player who has had no unseen steal, and close otherwise.

### 5.3 The dials, and one table setting

**Tuned dials** (how a strong trader trades), with their starting values:

| Dial | Meaning | Start |
|---|---|---|
| caution | how much a leader's gain counts against mine | 1.0 |
| push | how readily I ask 2-for-1 when I hold what others lack | 0.5 |
| desperation | how readily I give 2-for-1 to complete a build now | 0.5 |
| min_value | how good a trade must be before I offer or accept it | small, just above 0 |
| max_offers | offers per turn | 2 |
| team_up | how much I value helping a trailing player against a clear leader | 0.5 |

**Table setting** (how easy the table is to trade with, not tuned, always reported):
- **Open table:** a Trader accepts every offer its judgment approves.
- **Human-like table:** it accepts an approved offer 72% of the time if the offer moves it toward a build (F's "closer to a settlement or city" measure goes up), and 22% otherwise. These are the rates from the 49-player lab study (`TRADING.md` section 3).

### 5.4 Tuning the dials (learning from outcomes)

- **How a candidate setting is tested:** it plays one seat (rotated through all 4) against three Traders using the current best setting. The current best plays the same boards, seats and dice, so the difference comes from the dials, not luck.
- **Search:** one dial at a time, 3 or 4 values each, two rounds. A change is kept only if it wins more and its 95% range excludes "no difference".
- **Size:** 500 games per candidate in the first round and 1,000 in the second. About 25 candidates, a few hours of computer time, run in the background.
- **Held-out check:** the final dials against the starting dials on 2,000 fresh games (game numbers never used in tuning). If the gain shrinks there, the tuning overfitted and we say so.
- **Caveat, always stated:** this is what wins among these bots, on an open table.

### 5.5 Gate 2

- **When:** run twice. Once with the starting dials, as a quick check that trading works at all. Then, after tuning, the official run.
- **Main test:** one plain F (never offers, rejects every offer, still uses the bank and harbors) among three Traders, seats rotated, **2,000 games** on game numbers not used in tuning, open table.
- **Second test:** an accept-only Trader (answers offers, never makes them) among three Traders, 2,000 games.
- **Baseline:** 4 F bots, bank-only (`F_0_4000`): 25% each.
- **Pass rule, set now:** the never-trader's 95% range lies entirely below 20%, and the accept-only bot lands between the never-trader and 25%.
- **Also reported:**
  - both tests at the human-like table setting;
  - trades per game and the acceptance rate;
  - game length, which should move toward the 64 rolls of real games;
  - how each seat does.

### 5.6 Recording trades, and checking them

- **`moves`:** new move types `offer_trade`, `accept_trade`, `reject_trade`, `confirm_trade`, `cancel_trade`. New columns:
  - `trade_give` and `trade_get`: the cards, comma-joined, for example `wheat` and `brick,brick`;
  - `partner_seat` on `confirm_trade`.
  - The bank-trade columns (`give`, `give_count`, `get`) keep their meaning.
- **The move check** (`src/catan/data/checks.py`):
  - a `confirm_trade` changes exactly the mover's hand (−give, +get) and the partner's (+give, −get);
  - the other trade moves change no cards.
- **`players`:** `trades_offered`, `trades_made` (as offerer or partner), and `player_got_<resource>` and `player_gave_<resource>`.
- **Bot names** record the dials, for example `T(caution=1.0,push=0.5,desperation=0.5,min_value=0.001,max_offers=2,table=open)`, so every game says exactly which trading was on.

### 5.7 Docs to update

- `TRADING.md` section 8: our model as built.
- `FINDINGS.md`: tracker accuracy, tuning, Gate 2.
- `DECISIONS.md`: this design.
- `SIMULATION.md`: games are no longer always bank-only.
- `DATA_SCHEMA.md`: trade columns.
- `ROADMAP.md`.
- `LEARNING_LOG.md`.

## 6. Calls Claude made (for Eyal to check)

1. **The caution weight depends on the gap** between the partner's points and mine, not on a fixed points limit, so "worth the risk" is possible at any score.
2. **Their gain is judged from my estimate of their hand,** never their real one.
3. **Six dials are tuned; how easy the table is to trade with is not.** It's a setting, always reported at two levels (open and human-like), because it describes the other players, not our skill.
4. **Tuning tests one seat against the current best, on shared boards and dice,** with a held-out check on fresh games.
5. **Gate 2's pass rule is fixed in advance:** the never-trader's 95% range is entirely below 20%.
6. **Teaming up is a weight, not a pact.** Each trailing bot decides for itself, so "the table teams up" happens only when it pays for each of them. That's the free-rider problem from the research, kept honest.
7. **The swing bonus reads the board one build ahead** (could this trade get them Longest Road or Largest Army?), without searching moves.
8. **Robber deals are part 2,** after Gate 2, so a Gate 2 result isn't tangled with promise-keeping. Grudges and boycotts wait longer.

## 7. Part 2, sketched: deals around the robber (Eyal, 2026-12-11)

Built right after Gate 2, as a switch (deals on or off), because not every table plays this way. Tested by T9 (does paying to dodge the robber pay?) and T10 (does demanding a card on every 7 pay?).

- **No block for a card:** the player about to move the robber (on a 7 or a knight) offers a player not to block them, in exchange for a card, for example "1 of anything for your brick". If they agree, the robber goes elsewhere and the trade is offered afterwards. It's non-binding: they can decline once the robber has moved.
- **No steal for no steal, no block for no block:** two players promise not to rob each other.
- **Inputs, never outputs:** the share of players who keep their word (the honesty rate), and whether a broken promise is remembered. These are settings we vary, because no data measures them.
- **The robber decision itself** changes: whom to block weighs the deal against F's usual choice.
- **Needs:** promises recorded as moves in the tables, so their effect can be measured like any trade.

## 8. Left to the builder

- How offers are generated in detail (which "short of" resources to ask for, how many candidates).
- How the tracker spreads an unseen stolen card, and when it updates the guess.
- Keeping trade judgment fast: score only the few candidate offers that pass a cheap pre-check.
- How the runner notifies players after each move.
