# Phase 4, part 2: deals around the robber (design)

**Date:** 2026-12-12. **Status:** approved by Eyal, 2026-12-12.
**Direction (Eyal, 2026-12-11 and 2026-12-12):** extortion is a real layer of play on Colonist, not a small one. "No block for a brick": the player moving the robber says it, someone agrees, the robber goes elsewhere, and then the robber player offers "anything I want for your brick", which the other is expected to accept. Nothing enforces it. Most people keep their word, because that's the code of the game; someone who breaks it angers the other player and gets targeted back. "No block for no block" and "no steal for no steal" are one-for-one swaps: I spare you now, you spare me on your next robber move, and that's the end of it. Not every table plays this way. (2026-12-12, on approving the design:) it's a way to get a resource you're missing, like trading: "no block for wheat" instead of blocking someone to steal their wheat. Players can reply "zero", lie, or just say okay; someone holding an ore they really don't want to lose would rather pay than risk a random steal. Grudges are usually small, since someone else soon leads, but in about 1 game in 10 someone stays on you the whole game or never trades with you again.

Builds on the part 1 design (`docs/superpowers/specs/2026-12-11-phase4-trading-design.md`, section 7) and the Trader in `src/catan/sim/trader.py`.

---

## 1. Why

- **To learn whether these deals are worth making or accepting** in Eyal's own games: T9 (does paying a card to dodge the robber pay, and how honest must the robber player be?) and T10 (does demanding a card on every robber move pay, and does it backfire against players who hit back?).
- **To make bot tables play more like Colonist tables,** so later board verdicts can be run at a table where people extort, as well as one where they don't.

**Done when:** deal-making Traders are built and tested, every deal is recorded and checked in the game tables, the new dials are tuned, and T9 and T10 are run with rules fixed in advance and logged in `FINDINGS.md` with sample sizes.

## 2. Goals, non-goals, anti-goals

**Goals**
- Four deals, made by Traders through a shared table chat: no block for a card, no steal for a card, no block for no block, no steal for no steal.
- Every deal decision judged on the current position with F's scoring, like trades.
- Keeping one's word at a set rate (an input we vary), and memory of who broke a promise.
- Every deal recorded in a new table and checked like every other move.
- T9 and T10.

**Non-goals (later, if ever)**
- **Deals the other player starts** ("I'll pay you not to block me"). Eyal described only the robber player proposing.
- **Table-wide reputation:** other players trusting a cheater less. Only the cheated player remembers.
- **Short grudges that reach ordinary trades,** and leader boycotts (T5). Only the long grudge (5.5) refuses trades.
- Deals worth more than one card, threats, bluffing, free-text chat.
- Deals at the human-like table. Its acceptance rates come from a study of trades, not deals; experiments use the open table.

**Anti-goals (failure even if it works)**
- **Changing any earlier result.** With deals off (the default), every Trader plays and is named exactly as before, so Gate 2, the tuning and the 2026-12-12 runs replay identically.
- **Peeking.** No deal decision uses a hand the bot can't see; opponents' hands come from the card tracker's estimate, as in trading.
- **Breaking Colonist's rules.** No trade before the robber has moved, no gifts (every payment swaps a card both ways), only the player whose turn it is trades.
- **Treating honesty as a finding.** No data measures how often people keep these promises. The honesty rate is always an input, reported with every result, never something the experiments conclude.

## 3. Rules the deals live under

From `docs/RULES.md` and `docs/TRADING.md` section 2, and checked in Catanatron's code:
- On a 7 or a knight, the robber must move to a new hex. If any opponent with at least one card has a building on that hex, the mover **must** steal from one of them (Catanatron offers no "move without stealing" option then). So "no steal" needs another opponent with cards on the same hex.
- Nobody trades until the robber has moved. A knight can be played before the roll; trades happen only after the roll. So a deal's payment is a normal trade later in the same turn.
- The official rules forbid paying for protection; Colonist allows it as an ordinary trade. We follow Colonist.

## 4. Approaches considered

1. **A shared table chat (chosen by Eyal, 2026-12-12).** Each game gets one chat that every bot at the table can read. Deals are posted and answered there, and the chat records everything. The payment is a normal trade. Bots that don't deal (F, or a Trader with deals off) never answer.
2. **Bots dealing with each other directly, nothing recorded.** Faster to build. Rejected: the part 1 design requires promises recorded as moves, and without the record we could measure only win rates, not why.
3. **Fixed habits as the main behavior** ("always demand, always agree"). Rejected for the Trader: Eyal's direction is judgment, not fixed rules. Kept as a setting for Lab tests (T10's "demand on every robber move").

## 5. The design

### 5.1 The table chat

- One per game, created by the game runner and handed to every player that can deal. Public: every bot reads every post, the way everyone sees Colonist's chat.
- Holds: the deal posted at each robber move, each answer, each open promise (who owes what to whom), and each outcome (kept, broken, couldn't pay).
- Writes its events to the recorder, so they land in the deals table (5.6).

### 5.2 The four deals

| Deal | Posted when | What the robber player promises | What the agreer owes |
|---|---|---|---|
| No block for a card | Before the robber moves | No robber on any hex where the agreer has a building | 1 named card (say brick), in exchange for 1 card of the robber player's choice |
| No steal for a card | After choosing the hex, before stealing | Steal from someone else on that hex | The same |
| No block for no block | Before the robber moves | As in "no block for a card" | No block on the agreer's next robber move |
| No steal for no steal | After choosing the hex | As in "no steal for a card" | No steal on the agreer's next robber move |

- **One post per robber move**, decided at the robber prompt among all four kinds at once (a "no steal" post names the hex the robber will go to). Open to the whole table; which players deal is known to everyone, like knowing who reads the chat. The robber player may leave out players it means to block anyway (for example, a clear leader). Anyone it's open to may agree; several can.
- **Answers:** agree, or decline. Replying "zero" is declining, whether it's true or a lie: no promise is made, and the robber player blocks by its usual judgment, which uses its card tracker (it may know the reply was a lie).
- **Who can agree:** only someone who could keep their side. A card deal needs the agreer to hold the card, by the robber player's tracker estimate when posting and for real when answering. "No steal" deals are open only to players on the chosen hex, and only if another opponent with cards is on it too.
- **If everyone agrees to "no block",** the robber goes to a hex touching none of them (the desert, or one touching only the robber player).
- **The robber player posts only if it holds a card to give** (for card deals), since gifts aren't allowed.
- **Payment:** after the robber has moved (and after the roll, for a knight played first), the robber player offers each agreer, one by one, "1 card of my choice for your brick". It gives the card it needs least. These offers don't count against the Trader's usual offers per turn. Payments are ordinary trades in the moves table and are also flagged in the deals table, so summaries can count them apart from ordinary trades. Other players may also accept, but the robber player confirms only the agreer. If the agreer no longer holds the card when payment is due, the deal ends as "couldn't pay", which is not a broken promise.
- **Favors** ("no block for no block") come due on the agreer's next robber move, and end there, kept or broken. If the game ends first, the favor lapses.

### 5.3 How each decision is judged

Every judgment uses F's scoring of the current position, as trades do, with no look-ahead beyond the move at hand and opponents' hands taken from the card tracker.
- **Posting (robber player):** for each possible post (a card deal for each resource it's short of, the favor deals, or nothing), estimate the gain over its usual robber move: the cards or favor it would collect, from the players its tracker expects to agree, minus what sparing them costs this robber move. Post the best one if its gain clears a threshold (a dial). A setting of "always" posts the best available deal on every robber move where a legal post exists, whatever its gain (T10). Only players who deal are counted as possible agreers.
- **Agreeing:** a player agrees if what it owes costs less than what it saves. What it saves: the damage of the robber move it predicts the robber player would make without the deal (F's choice from the robber player's seat, with unseen hands replaced by tracker estimates), if that move hits it. The steal counts as the average loss over the cards in its hand, so a hand holding one card it badly needs weighs that risk, and paying a card it can spare looks better. What a card costs: its position score with and without the trade. What a favor costs: how much worse its own best robber move would be right now if the robber player's hexes were off limits (a stand-in for its next robber move).
- **The robber move itself:** F's usual choice among the moves the promises allow.

### 5.4 Keeping or breaking one's word

- Each dealing bot has an **honesty rate** (default 0.9: Eyal says most people keep their word).
- A promise is tested only when breaking it would gain something by the bot's own judgment: the agreer's hex is the robber player's best block; the agreer would rather keep its card; the favor's target is the bot's best robber move. Then the bot keeps its word with chance equal to the honesty rate, from its own random stream (so the dice and other draws don't shift).
- The robber player breaks by blocking or stealing from the agreer anyway; no payment is asked then. The agreer breaks by declining the payment, or by blocking the robber player when the favor comes due.

### 5.5 Memory: being targeted back

- A bot that was cheated holds a **grudge** against the cheater (a setting, on by default).
- With a grudge, its next robber move adds a bonus to F's score for moves that block the cheater, large enough to win unless the cheater's hexes produce almost nothing (the builder sizes it). After that move the grudge is spent.
- It also makes no more deals with the cheater for the rest of the game.
- Ordinary trades with the cheater are judged as usual.
- **A long grudge,** with a set chance per broken promise (default 0.1: Eyal, about 1 game in 10): the bonus applies on every robber move for the rest of the game, and the cheated bot refuses every trade with the cheater too.

### 5.6 Recording and checks

- **A new `deals` table** alongside moves, cards and turns (Phase 3 layout, `docs/DATA_SCHEMA.md`): one row per post, answer, promise outcome and grudge, with game, turn, seats, deal type, the card asked for and given, and kept / broken / couldn't pay / lapsed. A per-player summary adds deals posted, agreed, kept, broken, and cards gained or paid through deals.
- **New checks** (in `src/catan/data/checks.py`), each able to fail:
  - a kept "no block" means the robber move touched no agreer's building; a kept "no steal" means the steal victim wasn't an agreer;
  - every paid deal matches a completed trade between the right two players with the right cards, after the robber moved;
  - with honesty 1, no promise is ever broken;
  - every grudge follows a broken promise against that player, and a bot with a long grudge never completes a trade with the cheater.

### 5.7 Settings (new dials)

- **Deals on or off** (off by default, so every earlier result replays exactly and a Trader's name stays the same).
- **Honesty rate** (default 0.9). An input, never tuned.
- **Grudges on or off** (on by default). A setting, never tuned.
- **Long grudge chance** (default 0.1). An input, never tuned.
- **Posting threshold** (how much a deal must gain to be worth posting), with "always" for T10. Tuned.
- **Agreeing threshold** (how much a deal must save to agree). Tuned.

### 5.8 Tuning and checks before any experiment

- **Tuning:** the two thresholds, by the part 1 method (`scripts/tune_trader.py`): one seat against three base Traders, on shared boards and dice, with deals on, honesty 0.9, grudges on, open table. Keep a change only if its whole 95% range is above zero; a held-out check on fresh games.
- **Sanity report** (not a pass/fail gate, since no real data exists to calibrate against): how often a deal is posted, agreed, kept and broken per game; game length; and the replay check that deals off reproduces earlier batches exactly.

### 5.9 The experiments (rules fixed in the plan before running)

- **T9, paying to dodge the robber.** One seat never agrees to any deal; paired with the same seat agreeing by judgment and always paying (its own honesty 1.0), against three dealing Traders whose honesty is 1.0, 0.9, 0.7 and 0.5. The two versions differ only in agreeing; both post deals the same way. Answer: at which honesty level agreeing stops paying (the break-even). T9's wording in `TRADING.md` changes from "a 2-for-1" to "a card of the robber player's choice for a card I name".
- **T10, demanding on every robber move.** One seat posts on every robber move ("always"); paired with the same seat posting by judgment, at tables with grudges on and off. Every other setting at its default. Answer: whether always demanding gains against forgiving players and loses against players who hit back.
- Results are bot games at a table where everyone deals, with honesty as an input: say so with every number.

## 6. Decisions and why

1. **Only the robber player proposes,** as Eyal described. Victim-started deals can come later.
2. **Favors are one-for-one and end at the next robber move,** as Eyal described.
3. **Promises are tested only when breaking pays.** Nobody breaks a promise for nothing; the honesty rate applies to the tempting cases.
4. **Grudges stay with the cheated player and are usually small** (one targeted robber move, no more deals), because someone else soon leads. About 1 in 10 is long: on the cheater all game, and no trades. Table-wide reputation is a later switch.
5. **Deals are off by default** so nothing measured so far changes.
6. **Honesty and grudges (including the long-grudge chance) are settings, not tuned,** because they describe the other players, not our skill (as with the human-like table in part 1).

## 7. Left to the builder

- How the chat object is passed to players and to the recorder, and how the new settings are written in a bot's name (for example `T(deals=1,honesty=0.7)`), as long as a Trader with deals off keeps its old name.
- The exact estimate of a deal's gain for posting (which resources to consider, how to count expected agreers).
- How to predict the robber player's move cheaply when deciding whether to agree.
- How the Trader's answer logic recognizes a deal payment, and the order of payments when several players agreed.
- The deals table's exact columns and the per-player summary's names.
- Grid values for tuning the two thresholds.
