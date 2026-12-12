# Robber Deals Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Traders that make, keep or break, and remember the four robber deals, every deal recorded and checked, then the dials tuned and T9 and T10 run.

**Architecture:** A `TableChat` (new `src/catan/sim/deals.py`) is created by the runner for every game and joined by every Trader. A Trader with deals on posts a deal at its robber prompt, answers other players' posts, collects payments as ordinary 1-for-1 trades, and keeps grudges. The chat's events become a new `deals` raw table, checked and summarized like the others. With deals off (the default) nothing a Trader does changes.

**Tech Stack:** Python 3.12, Catanatron (pinned, ecf9311), pandas/pyarrow, pytest.

**Spec:** `docs/superpowers/specs/2026-12-12-robber-deals-design.md` (approved by Eyal, 2026-12-12). Builds on `docs/superpowers/specs/2026-12-11-phase4-trading-design.md`.

## Global Constraints

- Deals are off by default. With deals off, every Trader plays and is named exactly as before: the fingerprint test of Task 1 must pass after every task.
- No deal decision uses a hand the bot can't see. Opponents' hands come from `self.tracker.estimate(color)` (whole cards).
- Colonist's rules (`docs/RULES.md`): no trade before the robber has moved and the turn's dice are rolled; a payment is a 1-for-1 trade (no gifts); only the current player offers.
- Honesty, grudges and the long-grudge chance are inputs: never tuned, always reported with a result.
- Every random draw a deal needs comes from the Trader's own stream (`self._chance`), never from Catanatron's or the dice.
- Never copy Catanatron's code into the repo; call it.
- Tests: `.venv/Scripts/python -m pytest`. Commits: no double quotes in the message, end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, confirm with `git log -1`. Never commit `data/`.
- Text written for Eyal (docs, findings, script output): plain words, no em dashes.

## Decisions this plan makes (within what the design leaves to the builder)

1. **One currency for deal judgments: F's hand units** (`gain()` in `trader.py`, the units trades already use: a useful card is worth about 10 to 12.5). F's raw score counts production at 100,000,000 per unit, so in raw F units any block would outweigh any card about a million to one. A block is therefore counted as the cards it costs: `BLOCK_ROLLS = 6` rolls (the average wait for the next 7, 1 roll in 6; knights ignored) of the blocked hex's production, each card valued by F's hand scoring, plus the stolen card. The robber move itself stays F's own choice among the moves the promises allow.
2. **"No steal" posts are open only to the player the robber is about to rob**, and only when another opponent with cards sits on that hex. Others on the hex weren't going to be robbed, so they would never agree; the design's wider wording gives the same result.
3. **A clear leader is left out of "no block" posts:** an opponent at least 2 visible points ahead of every other player, the poster included.
4. **Grudge bonus in F units:** the cheater's production lost on the hex, times F's production weight (`DEFAULT_WEIGHTS["production"]`). The cheater then counts like F's main enemy for that move, which is "large enough to win unless the cheater's hexes produce almost nothing".
5. **Tuning uses `scripts/paired_dials.py`** (the same paired method and keep rule as `tune_trader.py`), because `tune_trader.py` has a fixed grid of the part 1 dials.

## Review Focus

1. Every possible "no block" spot is taken by agreers: the robber can't keep the promise. Expect: the spare side recorded as "lapsed", not "broken", no grudge, the game goes on (Task 5).
2. The agreer no longer holds the card when payment comes: expect "could_not_pay", not "broken", no grudge (Task 6).
3. The game ends before a payment or a favor comes due: expect every open side "lapsed" in the table, nothing left "open" (Tasks 3 and 6).
4. A knight played before the roll: expect the payment offered only after the roll (Task 6).
5. The poster's tracker says an opponent holds the card but they don't: expect them to decline, since answers use the real hand (Task 5).

---

### Task 1: Deal settings, with today's games unchanged

**Files:**
- Modify: `src/catan/sim/trader.py` (`Dials`, `parse_bot`)
- Test: `tests/test_deals.py` (new)

**Interfaces:**
- Produces: `Dials` fields `deals: int = 0`, `honesty: float = 0.9`, `grudge: int = 1`, `long_grudge: float = 0.1`, `post_min: float = 2.0`, `agree_min: float = 2.0` (after `table`). `post_min=-inf` means post on every robber move where a post is possible (T10); `agree_min=inf` means never agree (T9).

- [ ] **Step 1: Write the fingerprint test first and watch it PASS on today's code** (it guards against change, so it must pass before and after)

```python
FINGERPRINT = """
import hashlib, json
from catan.board.examples import EXAMPLE_BOARD
from catan.sim.recorder import record_game
from catan.sim.trader import parse_bot
def fp(bots, seed):
    rec = record_game(EXAMPLE_BOARD, [parse_bot(b) for b in bots], seed, "example", "t")
    moves = rec.tables["moves"]
    h = hashlib.sha256(json.dumps(moves, sort_keys=True, default=str).encode()).hexdigest()[:16]
    g = rec.tables["games"][0]
    print((len(moves), g["winner_seat"], g["rolls"], sum(m["type"] == "confirm_trade" for m in moves), h))
fp(["T"] * 4, 7)
fp(["F", "T", "T", "T"], 3)
"""

def test_games_with_deals_off_replay_exactly():
    out = subprocess.run([sys.executable, "-c", FINGERPRINT], capture_output=True, text=True,
                         env={**os.environ, "PYTHONHASHSEED": "0"}, check=True).stdout.split("\n")
    assert out[0] == "(355, 1, 57, 21, '2b83af716b4a2016')"
    assert out[1] == "(365, 4, 76, 9, 'b31d6ddd71fcaef5')"
```

Run: `.venv/Scripts/python -m pytest tests/test_deals.py -q` Expected: 1 passed.

- [ ] **Step 2: Write the failing settings tests**

```python
OLD = "T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)"

def test_default_name_unchanged():
    assert Dials().name() == OLD and parse_bot("T").name == OLD
    assert parse_bot("T(deals=0,honesty=0.5)").name == OLD  # deal settings hidden while deals are off

def test_deal_settings_parse_and_name():
    bot = parse_bot("T(deals=1,honesty=0.7,post_min=-inf,agree_min=inf)")
    assert bot.name == OLD[:-1] + ",deals=1,honesty=0.7,grudge=1,long_grudge=0.1,post_min=-inf,agree_min=inf)"
    assert parse_bot(bot.name).name == bot.name

def test_bad_deal_settings():
    for spec in ("T(deals=2)", "T(grudge=0.5)", "T(honesty=1.5)", "T(long_grudge=-0.1)"):
        with pytest.raises(ValueError):
            parse_bot(spec)
```

Run: same command. Expected: the 3 new tests FAIL (unknown dial `deals`).

- [ ] **Step 3: Implement** the six fields with `__post_init__` checks (`deals`, `grudge` are 0 or 1, stored as int; `honesty`, `long_grudge` in [0, 1]; thresholds any float), `name()` printing the six only when `deals == 1`, and `parse_bot` accepting them (`float(value)` already reads `inf` and `-inf`).

- [ ] **Step 4: Run** `.venv/Scripts/python -m pytest tests/test_deals.py tests/test_trader_bot.py tests/test_trader.py -q` Expected: all pass.

- [ ] **Step 5: Commit** `Robber deals task 1: deal settings on the Trader, old names and games unchanged`

### Task 2: Valuing robber moves in cards

**Files:**
- Create: `src/catan/sim/deals.py`
- Test: `tests/test_deals.py`

**Interfaces:**
- Consumes: `gain`, `weight`, `leader_of`, `position_score`, `_set_hand`, `hand_of` from `trader.py`; `robber_possibilities` from `catanatron.models.actions`; `number_probability` from Catanatron.
- Produces (all in `deals.py`, none ever changes `game`):
  - `BLOCK_ROLLS = 6`; `GRUDGE_WEIGHT = DEFAULT_WEIGHTS["production"]`
  - `touches(game, color, action) -> bool`: the action's hex has a building of `color`, or `color` is its victim
  - `hex_production(game, color, coordinate) -> dict[str, float]`: cards per roll `color` gets from that hex (number probability, 1 per settlement, 2 per city), ignoring the robber
  - `card_value(game, color, card, hand=None) -> float` = `gain(game, color, {}, {card: 1}, hand)`
  - `steal_cost(game, color, hand=None) -> float`: mean, over each card held (counting copies), of `-gain(game, color, {c: 1}, {}, hand)`; 0 for an empty hand
  - `steal_gain(game, thief, victim_hand) -> float`: mean, over each card in `victim_hand`, of `card_value(game, thief, c)`; 0 if empty
  - `robber_cost(game, color, action, hand=None) -> float`: `BLOCK_ROLLS * sum(rate * card_value(game, color, r, hand))` over `hex_production` of the action's hex, plus `steal_cost` if `color` is the victim
  - `robber_value(game, mover, action, hands, dials) -> float`: `steal_gain` from the victim's hand in `hands`, plus, for each other player `o`, `weight(vp(mover), vp(o), vp(leader_of(game, mover, o)), dials) * robber_cost(game, o, action, hands[o])`, minus `robber_cost(game, mover, action, hands[mover])`. `hands` maps every color to the hand the mover believes (its own real, others estimated)
  - `grudge_bonus(game, cheater, action) -> float` = `GRUDGE_WEIGHT * sum(hex_production(game, cheater, hex).values())`
  - `best_robber(game, color, actions, bonus=None) -> Action`: F's choice: for each action, a copy, `execute`, `position_score(copy, color) + (bonus(action) if bonus else 0)`; the first strict maximum wins (as F does)
  - `predict_robber(game, robber, viewer, estimates) -> Action`: on a copy where every hand but the viewer's is set to `estimates[color]`, `best_robber` among the copy's playable actions whose victim (if any) holds a card in the copy. Needs the game at `robber`'s MOVE_ROBBER prompt

- [ ] **Step 1: Write the failing tests.** Fixture `robber_moment`: four `ValueFunctionPlayer`s on `EXAMPLE_BOARD`, seed 1, `game.play_tick()` until `current_prompt == ActionPrompt.MOVE_ROBBER` (and a second fixture at a later robber move where some opponent has a city, found the same way).

```python
def test_hex_production_counts_cities_twice(city_moment): ...  # a city corner's hex: 2 x number_probability
def test_robber_cost_is_zero_for_a_player_it_misses(robber_moment): ...  # untouched color -> 0.0
def test_robber_cost_adds_the_steal_for_the_victim(robber_moment):
    # same hex, victim v vs not v: the difference equals steal_cost(game, v)
def test_best_robber_matches_f(robber_moment):
    assert best_robber(g, c, g.playable_actions) == ValueFunctionPlayer(c).decide(g, g.playable_actions)
def test_grudge_bonus_steers_the_robber(robber_moment): ...  # with bonus for a cheater, the pick touches the cheater
def test_predict_robber_uses_estimates_not_real_hands(robber_moment): ...  # victim estimated at 0 cards is never predicted as victim
def test_valuations_never_change_the_game(robber_moment): ...  # player_state and robber spot identical before and after every function
```

Run: `.venv/Scripts/python -m pytest tests/test_deals.py -q` Expected: FAIL (no module `catan.sim.deals`).

- [ ] **Step 2: Implement** the functions above in `deals.py`, with a module docstring that states Decision 1 of this plan (the card currency and why).

- [ ] **Step 3: Run** the same command. Expected: all pass.

- [ ] **Step 4: Commit** `Robber deals task 2: robber moves valued in cards`

### Task 3: The table chat

**Files:**
- Modify: `src/catan/sim/deals.py`
- Test: `tests/test_deals.py`

**Interfaces:**
- Produces:
  - `DEALS = ("no_block_card", "no_steal_card", "no_block_favor", "no_steal_favor")`; `SIDES = ("spare", "pay", "favor")`; results `"kept" | "broken" | "could_not_pay" | "lapsed"`
  - `@dataclass Promise`: `deal`, `creditor` (the poster), `debtor` (the agreer), `card: str | None`, `coordinate` (no steal only), `card_given: str | None = None`, `spare: str = "open"`, `pay: str = "open"` (for favors, `pay` holds the favor's outcome)
  - `class TableChat`:
    - `join(player)`: registers `player` in `dealers` (Color to player) only if `player.dials.deals == 1`
    - `post(game, robber, deal, card, coordinate, open_to) -> list[Color]`: records a `post` event; asks each dealer in `open_to`, in seating order, `player.answer_post(game, robber, deal, card, coordinate) -> bool`; records an `answer` event each (result `agreed` / `declined`); stores and returns a `Promise` per agreer
    - `settle(game, promise, side, result)`: sets the side, records an event (`side` is the event name); on `broken`, calls `start_grudge(game, cheater)` on the wronged player if it is a dealer
    - `payments_due(creditor) -> list[Promise]`: card deals with `spare == "kept"` and `pay == "open"`
    - `favors_owed(debtor) -> list[Promise]`: favor deals with `spare == "kept"` and `pay == "open"`
    - `pending_payment: Promise | None`
    - `note(event: dict)`, `drain() -> list[dict]` (events since the last drain), `end_game(game)` (every `open` side of an agreed promise becomes `lapsed`)
  - Event dict keys: `event`, `deal`, `color`, `partner`, `card`, `card_given`, `coordinate`, `result` (colors as `Color`, missing ones `None`)

- [ ] **Step 1: Write the failing tests** with small fake dealers (`dials.deals`, a preset `answer_post`, a list recording `start_grudge` calls):

```python
def test_only_dealers_join(): ...
def test_post_asks_only_open_dealers_in_seat_order_and_records_answers(): ...
def test_a_broken_promise_starts_a_grudge_for_the_wronged_player_only(): ...
def test_payments_due_and_favors_owed_follow_the_promise(): ...
def test_end_game_lapses_every_open_side(): ...  # Review Focus 3
def test_drain_returns_each_event_once(): ...
```

Run: `.venv/Scripts/python -m pytest tests/test_deals.py -q` Expected: the 6 new tests FAIL.

- [ ] **Step 2: Implement** `Promise` and `TableChat`.

- [ ] **Step 3: Run** the same command. Expected: all pass.

- [ ] **Step 4: Commit** `Robber deals task 3: the table chat`

### Task 4: A chat in every game, and a deals table

**Files:**
- Modify: `src/catan/sim/runner.py` (`run_game`), `src/catan/sim/recorder.py` (`Recorder`), `src/catan/data/store.py` (`RAW_TABLES`, `DTYPES`, `_read_parts`), `src/catan/sim/trader.py` (`Trader.join_chat`), `docs/DATA_SCHEMA.md`
- Test: `tests/test_deals_recorded.py` (new)

**Interfaces:**
- Consumes: `TableChat` (Task 3).
- Produces:
  - `run_game`: creates one `TableChat`, calls `join_chat(chat)` on every player that has it, sets `recorder.chat = chat` when recording, and calls `chat.end_game(game)` after the loop, then `recorder.after_game()` when recording
  - `Trader.join_chat(chat)`: stores `self.chat` and calls `chat.join(self)`; `self.chat = None` until then
  - `Recorder`: `self.deals` rows; after each move (and in `after_game`) it drains the chat and stamps each event with `move` (the move just made), `turn`, `seat` and `partner_seat` (from colors) and `hex` (`hex_of(coordinate)`); `finish` returns a fifth table `deals`
  - `RAW_TABLES = ("games", "moves", "cards", "turns", "deals")`; `DTYPES["deals"] = {**_ID, "move": "Int64", "turn": "Int64", "event": "string", "deal": "string", "seat": "Int64", "partner_seat": "Int64", "card": "string", "card_given": "string", "hex": "Int64", "result": "string"}`
  - `_read_parts`: a batch saved before the deals table existed (no `deals` folder) reads as an empty deals table with those columns; any other missing table still raises

- [ ] **Step 1: Write the failing tests**

```python
def test_a_game_without_deals_has_an_empty_deals_table(): ...  # 4 x T, deals off: rec.tables["deals"] == []
def test_old_batches_load_with_an_empty_deals_table(tmp_path): ...  # parts saved without deals: load_raw and load(b, "deals") give 0 rows, DTYPES columns
def test_chat_events_are_stamped_with_move_turn_and_seats(): ...  # a fake chat with one event: the row has the move just made and seats, not colors
```

Run: `.venv/Scripts/python -m pytest tests/test_deals_recorded.py -q` Expected: FAIL.

- [ ] **Step 2: Implement** the changes above, and add the `deals` table to `docs/DATA_SCHEMA.md` (one line per column; events `post`, `answer`, `spare`, `pay`, `favor`, `grudge`; results `agreed`, `declined`, `kept`, `broken`, `could_not_pay`, `lapsed`, `short`, `long`).

- [ ] **Step 3: Run** `.venv/Scripts/python -m pytest tests/test_deals_recorded.py tests/test_deals.py tests/test_store.py tests/test_recorder.py tests/test_runner.py -q` Expected: all pass, the fingerprint included.

- [ ] **Step 4: Commit** `Robber deals task 4: a chat in every game and a deals table`

### Task 5: The Trader at the robber

**Files:**
- Modify: `src/catan/sim/trader.py` (`Trader.decide`, new `_robber`, `answer_post`, `start_grudge`), `src/catan/sim/deals.py` if a helper belongs there
- Test: `tests/test_deals_bot.py` (new)

**Interfaces:**
- Consumes: Tasks 2 to 4.
- Produces:
  - `Trader.grudges: dict[Color, str]` (`"short"` or `"long"`)
  - `Trader.decide`: at the MOVE_ROBBER prompt with `dials.deals == 1`, returns `self._robber(game, playable_actions)`; otherwise unchanged
  - `Trader.answer_post(game, robber, deal, card, coordinate) -> bool`
  - `Trader.start_grudge(game, cheater)`: if `dials.grudge`, `"long"` with chance `long_grudge`, else `"short"`; notes a `grudge` event

`_robber`, in this order (hands: my real hand, others from the tracker; bonus: the sum of `grudge_bonus` over my grudges):
1. **Favors I owe:** allowed = actions not touching any creditor (no block: no creditor building on the hex; no steal: creditor not the victim). A favor is tempting if `best_robber(all actions, bonus)` touches its creditor; then keep it with chance `honesty`. Untempting favors are kept. If keeping leaves no action, the favor is `lapsed`.
2. **Base move:** `base = best_robber(allowed, bonus)`.
3. **Candidate posts** (skipped if no other dealer): `no_block_card` for each resource I could be paid (I hold some other card to give); `no_block_favor`; `no_steal_card` per resource and `no_steal_favor` when base robs a dealer V and another opponent holding a card (by estimate) is on base's hex, open to V only. `no_block` posts are open to dealers not in my grudges, minus a clear leader (Decision 3).
4. **Value of a post:** expected agreers = open players who, judged from my side (their estimated hand, base as their predicted move), would agree. Value = the sum over them of my gain (card: `gain(me, {Y: 1}, {card: 1})`, Y my cheapest card other than the one asked; favor: `max over robber_possibilities(state, agreer) of robber_cost(me, ...)` / 3) minus the sparing cost, `max(0, robber_value(base) - robber_value(best_robber(moves that keep the promise to them)))`. Post the best if its value is above `post_min`, or, with `post_min = -inf`, whenever one has an open player who could agree.
5. **After answers:** allowed2 = allowed minus moves touching agreers (no steal: same hex, another victim). If allowed2 is empty, every spare is `lapsed` and the move comes from allowed (Review Focus 1). If `best_robber(allowed, bonus)` touches an agreer, one draw with chance `honesty` keeps every promise (pick from allowed2); otherwise pick from allowed. Each agreer's spare is `kept` unless the chosen move touches them (`broken`).
6. Short grudges are spent after the move.

`answer_post` (my real hand): `False` if the poster is in my grudges, or for a card deal I don't hold the card (Review Focus 5). Saved: for no block, `robber_cost(me, predict_robber(...))` if that move touches me, else 0; for no steal, `steal_cost(me)` if I'm the predicted victim, else 0. Cost: card, `-gain(me, {card: 1}, {})`; favor, my best `robber_value` over `robber_possibilities(state, me)` minus my best among those not touching the poster. Agree if saved minus cost is above `agree_min`.

- [ ] **Step 1: Write the failing tests** (games on `EXAMPLE_BOARD`, recorded, seeds as given):

```python
DEALER = "T(deals=1)"
def test_dealers_post_and_agree(): ...  # 4 x DEALER, seeds 1-3: some post, some agreed answer
def test_with_full_honesty_no_promise_is_broken(): ...  # 4 x T(deals=1,honesty=1), seeds 1-3: no broken result
def test_with_no_honesty_some_promise_breaks(): ...  # 4 x T(deals=1,honesty=0), seeds 1-5: at least one broken
def test_kept_no_block_spares_every_agreer(): ...  # each kept spare: the robber hex has no building of the agreer
def test_only_dealers_answer(): ...  # ["F", "T", DEALER, DEALER]: answers only from the two dealer seats
def test_answers_use_the_real_hand(robber_moment): ...  # asked for a card it doesn't hold: False
def test_a_grudge_aims_the_robber_and_is_spent(robber_moment): ...
def test_never_agree_and_always_post(): ...  # agree_min=inf never agrees; post_min=-inf posts at every robber move with a possible post
def test_when_no_move_can_keep_the_promise_it_lapses(robber_moment): ...  # every opponent agrees, no hex avoids them: lapsed, no grudge
```

Run: `.venv/Scripts/python -m pytest tests/test_deals_bot.py -q` Expected: FAIL.

- [ ] **Step 2: Implement** as above.

- [ ] **Step 3: Run** `.venv/Scripts/python -m pytest tests/test_deals_bot.py tests/test_deals.py -q` Expected: all pass, the fingerprint included.

- [ ] **Step 4: Commit** `Robber deals task 5: the Trader posts, agrees, keeps or breaks its word at the robber`

### Task 6: Payments, and long grudges in trades

**Files:**
- Modify: `src/catan/sim/trader.py` (`decide`, `_answer`, `_choose`, `_acceptors`)
- Test: `tests/test_deals_bot.py`

**Interfaces:**
- Consumes: `TableChat.payments_due`, `pending_payment`, `settle` (Task 3).
- Produces:
  - At PLAY_TURN after rolling, before ordinary offers: while `chat.payments_due(me)` has a promise, offer `{Y: 1}` for `{card: 1}` (Y: my cheapest card other than `card`, stored as `card_given`), set `chat.pending_payment`; with no card to give, the pay side is `lapsed`. Payments don't count against `max_offers`
  - `_answer`, while a payment is pending: the debtor without the card rejects (`could_not_pay`, Review Focus 2); with it, the payment is tempting if `gain(me, {card: 1}, {Y: 1}) < 0`, then kept with chance `honesty` (accept, `kept`) or broken (reject, `broken`); untempting payments are kept. Everyone else rejects a payment
  - `_choose`, for a payment: confirm the debtor if it accepted, else cancel; then clear the pending payment. A pending payment left when the prompt returns to PLAY_TURN (nobody accepted) is cleared there
  - Long grudges: `_answer` rejects offers from the cheater, `_acceptors` leaves the cheater out, `_choose` never confirms the cheater

- [ ] **Step 1: Write the failing tests**

```python
def test_kept_payments_match_trades(): ...  # each kept pay: a confirm_trade between the two seats, card for card_given, same turn, after the robber move
def test_payments_come_after_the_roll(): ...  # Review Focus 4: every payment offer follows the payer's roll in that turn
def test_without_the_card_the_debtor_could_not_pay(robber_moment): ...  # could_not_pay, no grudge
def test_a_long_grudge_refuses_trades(): ...  # an offer it would accept is rejected when the offerer is a long-grudge cheater
def test_nothing_is_left_open_at_game_end(): ...  # Review Focus 3: no agreed promise has a side still open in the recorded table
```

Run: `.venv/Scripts/python -m pytest tests/test_deals_bot.py -q` Expected: the 5 new tests FAIL.

- [ ] **Step 2: Implement** as above.

- [ ] **Step 3: Run** `.venv/Scripts/python -m pytest tests/test_deals_bot.py tests/test_deals.py tests/test_trader_bot.py -q` Expected: all pass.

- [ ] **Step 4: Commit** `Robber deals task 6: payments as trades, long grudges refuse trades`

### Task 7: Checks and player summaries for deals

**Files:**
- Modify: `src/catan/data/checks.py` (new check `deals`, in `CHECKS` and the docstring list), `src/catan/data/summaries.py` (`_counts` or a new `_deals`), `docs/DATA_SCHEMA.md`
- Test: `tests/test_deals_recorded.py`

**Interfaces:**
- Produces:
  - Check `deals`, each part able to fail: a kept no-block spare's robber hex has no building of the agreer built before that move (`HEX_CORNERS` and the build moves); a kept no-steal spare's robber move doesn't rob the agreer; every kept payment has a `confirm_trade` between the two seats, `trade_give == card_given` and `trade_get == card` from the poster's side, later in the same turn; no `broken` result for a seat whose bot name contains `honesty=1.0`; every grudge follows a broken promise by its cheater against its holder; no `confirm_trade` between the two seats after a long grudge; no agreed promise without a final result on each of its sides
  - Player columns, 0 when absent: `deals_posted`, `deals_agreed`, `promises_kept`, `promises_broken` (spare for the poster, pay or favor for the agreer), `deal_cards_got`, `deal_cards_paid`, `deal_trades` (completed payments, either side). `trades_made` still counts payments; subtract `deal_trades` for ordinary trades

- [ ] **Step 1: Write the failing tests:** a session fixture of two recorded games of 4 x `T(deals=1)` and their tables;

```python
def test_deal_games_pass_every_check(deal_raw, deal_s): ...
def test_a_kept_spare_on_the_agreers_hex_is_caught(deal_raw, deal_s): ...  # corrupt one row
def test_a_payment_without_a_trade_is_caught(deal_raw, deal_s): ...
def test_a_broken_promise_at_full_honesty_is_caught(deal_raw, deal_s): ...
def test_a_grudge_without_a_broken_promise_is_caught(deal_raw, deal_s): ...
def test_an_unfinished_promise_is_caught(deal_raw, deal_s): ...
def test_deal_summary_columns(deal_s): ...  # columns exist, non-negative, deal_trades <= trades_made
```

Run: `.venv/Scripts/python -m pytest tests/test_deals_recorded.py -q` Expected: FAIL.

- [ ] **Step 2: Implement** the check and the columns; document the columns in `docs/DATA_SCHEMA.md`.

- [ ] **Step 3: Run** `.venv/Scripts/python -m pytest -q` (full suite). Expected: all pass.

- [ ] **Step 4: Commit** `Robber deals task 7: deal checks and player summaries`

### Task 8: Scripts: paired tests against chosen opponents, and a deals report

**Files:**
- Modify: `scripts/paired_dials.py`
- Create: `scripts/deals_report.py`
- Test: `tests/test_scripts.py`

**Interfaces:**
- Produces:
  - `paired_dials.py ... --opponents SPEC` (default: the base): the three other seats play SPEC; the base and each candidate play the first color. The saved JSON gains `"opponents"`
  - `deals_report.py BATCH... [--root]`: per batch, games, robber moves, posts per robber move, share of answers agreed, results per side (kept / broken / could not pay / lapsed), grudges short and long, payments per game, rolls per game, wins by seat with Wilson ranges. Its docstring names the FINDINGS entry it backs

- [ ] **Step 1: Write the failing tests:** `test_paired_dials_with_opponents` (2 games, candidate `T(deals=1,agree_min=inf)`, base `T(deals=1)`, opponents `T(deals=1,honesty=0.5)`: output names all three, JSON has `opponents`); `test_deals_report` (a 3-game batch of 4 x `T(deals=1)` in `tmp_path`: output has "posts per robber move", "kept", "broken", "rolls per game").

Run: `.venv/Scripts/python -m pytest tests/test_scripts.py -k "opponents or deals_report" -q` Expected: FAIL.

- [ ] **Step 2: Implement.**

- [ ] **Step 3: Run** the same command. Expected: pass.

- [ ] **Step 4: Commit** `Robber deals task 8: paired tests against chosen opponents, deals report`

### Task 9: Replay check, tuning and the sanity report (long runs, in the background)

Rules fixed here, before any run. Game ranges never used before. Results are bot games at a table where everyone deals, with honesty 0.9 and grudges on unless stated.

- [ ] **Step 1: Replay check.** `scripts/sim_batch.py REPLAY_T_0_100 0 100 T T T T`, then compare its `players` table with the first 100 games of `T_0_4000`: every column except `code_version` and `batch` identical. Expected: identical. If not, stop: deals off changed something.
- [ ] **Step 2: Tuning.** `scripts/paired_dials.py 520000 2000 "T(deals=1,post_min=0)" "T(deals=1,post_min=5)" "T(deals=1,agree_min=0)" "T(deals=1,agree_min=5)" --base "T(deals=1)"`. Keep a value only if its whole 95% range is above zero (4 candidates: about a 19% chance that one crosses either way by luck). If one or more are kept, take the best kept and check it on held-out games `530000 2000` against the base: keep it only if that range is also above zero. A kept value becomes the new default in `Dials`.
- [ ] **Step 3: Sanity batch.** `scripts/sim_batch.py D_0_2000 0 2000 "T(deals=1)" "T(deals=1)" "T(deals=1)" "T(deals=1)"` (with the tuned thresholds), all checks passing, then `scripts/deals_report.py D_0_2000`. Not a pass/fail gate: report the numbers.
- [ ] **Step 4: Log** in `docs/FINDINGS.md`: "Tuning the deal thresholds" and "How often bots make and keep robber deals", each with data, method, answer, sample size, caveats (honesty is an input; bots, not people).
- [ ] **Step 5: Commit** `Robber deals task 9: replay check, deal tuning, sanity report`

### Task 10: T9 and T10, and the docs

- [ ] **Step 1: T9, paying to dodge the robber.** For each honesty h in 1.0, 0.9, 0.7, 0.5: `scripts/paired_dials.py 540000 2000 "T(deals=1,honesty=1,agree_min=inf)" --base "T(deals=1,honesty=1)" --opponents "T(deals=1,honesty=h)"`. The difference is never-agree minus agree. **Rule:** at h, agreeing pays if the whole 95% range is below zero, costs if it is all above zero, otherwise no clear difference. The break-even is reported as the honesty levels between "pays" and "doesn't". 4 levels: about a 19% chance that one crosses by luck.
- [ ] **Step 2: T10, demanding on every robber move.** Grudges on: `scripts/paired_dials.py 550000 2000 "T(deals=1,post_min=-inf)" --base "T(deals=1)"`. Grudges off: `scripts/paired_dials.py 550000 2000 "T(deals=1,grudge=0,post_min=-inf)" --base "T(deals=1,grudge=0)" --opponents "T(deals=1,grudge=0)"`. **Rule:** always demanding gains against forgiving players if the grudges-off range is all above zero; it loses against players who hit back if the grudges-on range is all below zero.
- [ ] **Step 3: Docs.** `docs/FINDINGS.md` (T9, T10 entries with sample sizes and the honesty caveat); `docs/TRADING.md` (T9's wording becomes "a card of the robber player's choice for a card I name", T9 and T10 rows updated); `docs/DECISIONS.md` (Decision 1, the card currency); `ROADMAP.md` (status, next action, last updated); `docs/LEARNING_LOG.md`. Full suite, then commit `Robber deals task 10: T9 and T10 results, docs updated`.

Run times, roughly (deal games may run slower than plain trading games): tuning about 2.5 hours, sanity batch 1 hour, T9 about 4 hours, T10 about 2 hours, all on 12 cores in the background.
