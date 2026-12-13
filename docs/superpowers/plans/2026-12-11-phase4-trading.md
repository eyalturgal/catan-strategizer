# Phase 4, part 1: Trading Layer and Gate 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bots that trade with judgment (the Trader), a card tracker that sees only public information, trades recorded and checked in the game tables, dials tuned from game outcomes, and Gate 2 run and logged.

**Architecture:** The Trader subclasses Catanatron's `ValueFunctionPlayer` (F). It plays every non-trade move exactly as F does, and adds offering, answering and partner choice, judged with F's own scoring on copies of the game. Each Trader keeps a `CardTracker`, fed after every move by the runner, which estimates opponents' hands from public information. Bot specs like `T(caution=0.5)` travel as strings to worker processes and become Trader factories there. Tuning and Gate 2 are scripts on top of the existing batch machinery.

**Tech Stack:** Python 3.12, Catanatron (pinned commit), pandas, pyarrow, pytest. No new libraries.

**Spec:** `docs/superpowers/specs/2026-12-11-phase4-trading-design.md` (approved by Eyal 2026-12-11)

## Global Constraints

- The Trader plays every non-trade move exactly as F (`ValueFunctionPlayer` with default params).
- Never read a hidden card: the tracker sees every hand change except which card moves in a robber steal between two other players. An opponent's gain is always judged on the tracker's estimate of their hand, never their real one.
- The Trader's coin flips use `random.Random(f"trader:{game.seed}:{color.value}")`, created on first use; never `game.state.random`, never our dice.
- Starting dials: caution 1.0, push 0.5, desperation 0.5, min_value 2.0, max_offers 2, team_up 0.5, table "open". `SWING_UNITS = 25.0` (F-score units; a good 1-for-1 trade scores about 10 to 12.5).
- Caution weight: `w = caution * max(0, partner_vp - my_vp + 3) / 5 - team_up * max(0, leader_vp - partner_vp - 1) / 5` (visible points; the leader is the top other player, excluding me and the partner).
- Human-like table: accept an approved offer with chance 0.72 if it moves me toward a build (`cards_short` goes down), else 0.22. Open table: 1.0.
- Build costs (`docs/RULES.md`): road wood+brick; settlement wood+brick+sheep+wheat; city 3 ore+2 wheat; development card ore+wheat+sheep.
- Game numbers: tuning 100000 to 101999; held-out check 200000 to 201999; Gate 2 first check 310000 to 310999; official Gate 2 300000 to 301999. Game seed is 1,000,000 + n, as before.
- Gate 2 pass rule (fixed in advance): the never-trader's 95% range lies entirely below 20%, and the accept-only Trader lands between the never-trader and 25%.
- Tests: `.venv\Scripts\python -m pytest`. Commit messages have no double quotes and end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Anything Eyal reads: plain English, no em dashes.

## Review Focus

1. **An offer nobody accepts must not loop:** a rejected offer is not repeated in the same turn, and offers per turn never exceed `max_offers`. Tests in Task 3.
2. **The engine asks the offerer about its own offer:** the Trader rejects it. Test in Task 3.
3. **A responder without the asked cards** gets only "reject" from the engine. The Trader must return it, not crash. Test in Task 3.
4. **A tracker that's wrong after a hidden steal** (it thinks a player holds a card they don't): the offer is simply rejected, and games still finish. Tests in Tasks 1 and 3.
5. **Repeatability with Traders:** the same seed gives the same game, trades included. Test in Task 3.

---

### Task 1: Players hear every move; the card tracker

**Files:**
- Modify: `src/catan/sim/runner.py` (in `run_game`, after each `execute`: call `after_move(game, setup)` on every player that has that method, then the recorder's)
- Create: `src/catan/sim/tracker.py`
- Test: `tests/test_tracker.py`

**Interfaces:**
- Produces, in `catan.sim.tracker`:
  - `CT_RESOURCES = ("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE")` (Catanatron's names; the tracker works on Catanatron's state)
  - `class CardTracker(me: Color)` with:
    - `update(game) -> None`: call after every move
    - `expected(color) -> dict[str, float]`: expected count of each resource; sums to that player's real hand size
    - `estimate(color) -> dict[str, int]`: whole cards by largest remainder; sums to the real hand size
    - `is_exact(color) -> bool`: true when every expected count is a whole number
- Rules for `update`:
  - Diff every player's 5 resource counts against the last snapshot.
  - The last move is `game.state.action_records[-1]`. If it is a `MOVE_ROBBER` with a stolen card, and `me` is neither the thief nor the victim, it's a hidden steal: the victim loses 1 card spread in proportion to their expected counts, and the thief gains exactly that fractional vector.
  - Otherwise every change is applied exactly.
  - If an exact change drives a count below 0, set it to 0 and take the shortfall from that player's other resources in proportion to them, so the total stays the real hand size.
  - `me` always equals my real hand.

- [ ] **Step 1: Write the failing tests.** The test helper is `class Watcher(ValueFunctionPlayer)`, which owns a `CardTracker(self.color)`. Its `after_move(game, setup)` updates the tracker and appends checks to a list. Play 3 games with 4 Watchers (`run_game(EXAMPLE_BOARD, [lambda c: Watcher(c)] * 4, seed)`, seeds 1 to 3).

```python
def test_players_hear_every_move():
    # a Watcher's after_move is called exactly once per action record
    assert watcher.moves_heard == len(game.state.action_records)

def test_when_the_tracker_says_exact_it_is_right(games):
    # at every move, for every watcher and every opponent with is_exact(opponent):
    #   estimate(opponent) == the opponent's real hand
    assert exact_checks > 1000 and exact_mismatches == 0

def test_estimates_always_add_up_to_the_hand_size(games):
    assert size_mismatches == 0  # sum(estimate(c)) == real hand size, every move, every watcher

def test_a_hidden_steal_stays_hidden(games):
    # find a steal where the watcher is neither thief nor victim and the victim held 2+ resource types:
    # right after it, the thief's gain in the watcher's expected counts is NOT all on the stolen card,
    # and is_exact(thief) is False
    assert found_case
```

- [ ] **Step 2: Run, watch it fail**

Run: `.venv\Scripts\python -m pytest tests/test_tracker.py -v`
Expected: FAIL (ModuleNotFoundError: `catan.sim.tracker`)

- [ ] **Step 3: Implement the runner hook and `tracker.py`**

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass (the Phase 3 tests confirm games are unchanged for players without `after_move`)

- [ ] **Step 5: Commit**

```
git add src/catan/sim/runner.py src/catan/sim/tracker.py tests/test_tracker.py
git commit -m "Phase 4: players hear every move; a card tracker that sees only public information"
```

---

### Task 2: Judging a trade

**Files:**
- Create: `src/catan/sim/trader.py` (judgment part)
- Test: `tests/test_trader.py`

**Interfaces:**
- Consumes: `CardTracker` (Task 1)
- Produces, in `catan.sim.trader`:
  - `@dataclass(frozen=True) class Dials` with the starting values above, and `name() -> str` returning `T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)` (fields in that order)
  - `SWING_UNITS = 25.0`, `COSTS: dict[str, dict[str, int]]` (keys `road`, `settlement`, `city`, `dev`)
  - `cards_short(hand: dict[str, int]) -> int`: the fewest missing cards over the 4 builds
  - `position_score(game, color) -> float`: F's own score (`base_fn(DEFAULT_WEIGHTS)`)
  - `gain(game, color, gives: dict[str, int], gets: dict[str, int], hand: dict[str, int] | None = None) -> float`: on a copy of the game, with `color`'s resources set to `hand` if given, the score after the swap minus the score before. Never changes `game`
  - `weight(my_vp: int, partner_vp: int, leader_vp: int | None, dials: Dials) -> float`: the formula in Global Constraints; the team-up part is 0 when `leader_vp` is None
  - `swing(game, partner, leader, hand_before: dict, hand_after: dict) -> bool`: true when the trade newly makes it possible for the partner to take something from the leader:
    - **Longest Road:** the leader holds it, and the partner's road length + min(wood, brick) in `hand_after` exceeds the leader's length, but `hand_before` didn't.
    - **Largest Army:** the leader holds it, the partner's knights played + 1 exceeds the leader's, and `hand_after` affords a development card while `hand_before` didn't.
  - `trade_value(game, me, partner, my_gives, my_gets, partner_hand, dials) -> float` = `gain(me)` − `weight(...)` × `gain(partner, gives/gets swapped, hand=partner_hand)` + (`dials.team_up * SWING_UNITS` if `swing(...)` with the leader as in `weight`)
  - `acceptance_chance(dials, my_hand_before, my_hand_after) -> float`: 1.0 on an open table; on a human-like table, 0.72 if `cards_short` drops, else 0.22

- [ ] **Step 1: Write the failing tests**

```python
def test_weight_examples():
    d = Dials()
    assert weight(5, 2, None, d) == 0                       # partner 3 behind me
    assert weight(5, 5, None, d) == pytest.approx(0.6)      # level
    assert weight(5, 7, None, d) == pytest.approx(1.0)      # 2 ahead
    assert weight(5, 3, 9, d) == pytest.approx(0.2 - 0.5)   # runaway leader: helping a trailer is a plus

def test_the_weight_depends_on_the_gap_not_a_fixed_limit():
    assert weight(9, 9, None, Dials()) == weight(3, 3, None, Dials())

def test_cards_short():
    assert cards_short({}) == 2
    assert cards_short({"WOOD": 1, "BRICK": 1}) == 0
    assert cards_short({"ORE": 3, "WHEAT": 1}) == 1

def test_completing_a_city_is_a_gain(mid_game):            # mid_game: a game copy after 40 moves
    game, me = mid_game                                     # me's hand set to ORE 3, WHEAT 1, SHEEP 1
    assert gain(game, me, {"SHEEP": 1}, {"WHEAT": 1}) > 0
    assert gain(game, me, {"WHEAT": 1}, {"SHEEP": 1}) < 0

def test_gain_uses_the_given_hand_and_changes_nothing(mid_game):
    game, me = mid_game
    before = dict(game.state.player_state)
    with_hand = gain(game, me, {"SHEEP": 1}, {"WHEAT": 1}, hand={"ORE": 3, "WHEAT": 1, "SHEEP": 1, "WOOD": 0, "BRICK": 0})
    assert game.state.player_state == before
    assert with_hand == gain(game, me, {"SHEEP": 1}, {"WHEAT": 1})  # same hand either way here

def test_swing_longest_road(mid_game):
    # leader HAS_ROAD with length 6; partner length 5; before WOOD 1 BRICK 0, after WOOD 2 BRICK 2
    assert swing(game, partner, leader, before, after)
    assert not swing(game, partner, leader, after, after)  # nothing new

def test_trade_value_is_the_sum_of_its_parts(mid_game):
    # trade_value == gain(me) - weight * gain(partner on its estimated hand) + bonus, computed separately

def test_acceptance_chance():
    assert acceptance_chance(Dials(), {}, {}) == 1.0
    human = Dials(table="human")
    assert acceptance_chance(human, {"ORE": 3, "WHEAT": 1}, {"ORE": 3, "WHEAT": 2}) == 0.72
    assert acceptance_chance(human, {"ORE": 3, "WHEAT": 2}, {"ORE": 2, "WHEAT": 2, "WOOD": 1}) == 0.22
```

- [ ] **Step 2: Run, watch it fail**

Run: `.venv\Scripts\python -m pytest tests/test_trader.py -v`
Expected: FAIL (ModuleNotFoundError: `catan.sim.trader`)

- [ ] **Step 3: Implement the judgment functions in `trader.py`**

- [ ] **Step 4: Run, watch it pass**

Run: `.venv\Scripts\python -m pytest tests/test_trader.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```
git add src/catan/sim/trader.py tests/test_trader.py
git commit -m "Phase 4: judging a trade: my gain, the partner's, the leader, Longest Road swings"
```

---

### Task 3: The Trader bot

**Files:**
- Modify: `src/catan/sim/trader.py` (the bot)
- Test: `tests/test_trader_bot.py`

**Interfaces:**
- Consumes: Task 1, Task 2
- Produces, in `catan.sim.trader`:
  - `class Trader(ValueFunctionPlayer)`, built as `Trader(color, dials: Dials = Dials())`, with `after_move(game, setup)` (feeds its tracker) and `decide(game, playable_actions)`
  - `trader_bot(dials: Dials) -> Callable[[Color], Trader]`, whose `.name` is `dials.name()`
  - `parse_bot(spec: str)`: `"T"` or `"T(key=value,...)"` gives a `trader_bot`; an unknown key raises `ValueError`; any other spec (`"F"`, `"AB"`) is returned unchanged
- `decide` by prompt:
  - **`DECIDE_TRADE`:**
    - If the offer is my own (`state.colors[current_trade[10]] == self.color`), reject.
    - If accepting isn't playable, reject.
    - Otherwise accept when `trade_value` (partner = the offerer, `partner_hand` = my tracker's estimate) > `min_value`, and a coin flip under `acceptance_chance` succeeds. Else reject.
  - **`DECIDE_ACCEPTEES`:** confirm the acceptor with the highest `trade_value`; ties go to the one with fewer visible points. If none has `trade_value` > `min_value`, cancel.
  - **`PLAY_TURN`, after rolling, with offers left this turn:**
    - Candidates: 1-for-1 swaps (give 1 of a resource I hold, get 1 of another).
    - Keep those whose `gain(me)` > `min_value`, and that at least one opponent could accept: their estimate holds the asked cards, and `trade_value` from their side > `min_value`.
    - **Push:** if 2 or more opponents' estimates hold none of what I give, and a coin flip < `push`, and an acceptor holds 2 of what I ask, ask 2.
    - **Desperation:** if no 1-for-1 candidate has an acceptor, and one would bring `cards_short` to 0 from above 0, and I hold 2 of what I give, and a coin flip < `desperation`, offer 2-for-1 when someone could accept it.
    - Offer the candidate with the highest `trade_value` with its best acceptor.
    - Never repeat an offer within a turn. Count offers per turn, resetting when `state.num_turns` changes. Re-score only when my hand changed since the last look.
  - **Otherwise:** F's own move.

- [ ] **Step 1: Write the failing tests.** Module fixtures record games with `record_game` (the recorder already names every move type): 3 games of 4 `T`, seeds 1 to 3, on `EXAMPLE_BOARD`.

```python
def test_specs():
    assert parse_bot("F") == "F"
    assert parse_bot("T").name == Dials().name()
    assert parse_bot(Dials(caution=0.5, table="human").name()).name == Dials(caution=0.5, table="human").name()
    with pytest.raises(ValueError):
        parse_bot("T(bogus=1)")

def test_four_traders_trade_and_finish(trading_games):
    assert all(rec.game.winning_color() is not None for rec in trading_games)
    assert sum(m["type"] == "confirm_trade" for rec in trading_games for m in rec.tables["moves"]) > 0

def test_a_trader_never_accepts_its_own_offer(trading_games):
    # for every accept_trade row, its seat differs from the seat of the latest offer_trade before it

def test_offers_per_turn_stay_within_max_offers(trading_games):
    # count offer_trade rows per (game, turn) <= 2; and a game with Dials(max_offers=1) has <= 1

def test_no_offer_is_repeated_within_a_turn(trading_games):
    # the (turn, offer) pairs from offer_trade rows (offer = the 10 counts) are all distinct

def test_an_accept_only_trader_never_offers():
    # 1 parse_bot("T(max_offers=0)") + 3 T: that seat has no offer_trade rows, and some accept_trade rows over 3 games

def test_f_never_accepts_among_traders():
    # 1 "F" + 3 T over 3 games: F's seat has no accept_trade rows

def test_a_trading_game_repeats_exactly():
    a = record_game(EXAMPLE_BOARD, [parse_bot("T")] * 4, 7, "example", "t")
    b = record_game(EXAMPLE_BOARD, [parse_bot("T")] * 4, 7, "example", "t")
    assert a.tables["moves"] == b.tables["moves"]

def test_without_the_cards_a_trader_rejects():
    # Trader.decide at DECIDE_TRADE with playable_actions == [the REJECT_TRADE action] returns it
```

- [ ] **Step 2: Run, watch it fail**

Run: `.venv\Scripts\python -m pytest tests/test_trader_bot.py -v`
Expected: FAIL (ImportError: `parse_bot`)

- [ ] **Step 3: Implement `Trader`, `trader_bot` and `parse_bot`**

- [ ] **Step 4: Run the whole suite, and time one 4-Trader game**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass. Then time `run_game(generate_board(0), [parse_bot("T")]*4, 1_000_000)` under `PYTHONHASHSEED=0`; note the seconds in the ledger (target: under 3).

- [ ] **Step 5: Commit**

```
git add src/catan/sim/trader.py tests/test_trader_bot.py
git commit -m "Phase 4: the Trader bot offers, answers and picks partners with judgment"
```

---

### Task 4: Trades in the game tables

**Files:**
- Modify: `src/catan/sim/recorder.py` (trade details)
- Modify: `src/catan/data/store.py` (`DTYPES["moves"]`: `trade_give` and `trade_get` as "string", `partner_seat` as "Int64")
- Modify: `src/catan/data/checks.py` (the move check)
- Modify: `src/catan/data/summaries.py` (trade columns)
- Modify: `tests/conftest.py` (add a session fixture `trade_records`: 2 games of 4 `T` with seeds 1 and 2; `trade_raw`, `trade_s` built from them like `raw` and `s`)
- Test: `tests/test_trades_recorded.py`

**Interfaces:**
- **Recorder:** for `offer_trade`, `accept_trade`, `reject_trade` and `confirm_trade`, the first 10 numbers of the value are 5 counts given then 5 asked (in `CT_RESOURCES` order). They become `trade_give` and `trade_get`: one lowercase name per card, comma-joined, in `RESOURCES` order (e.g. `wheat` and `brick,brick`). `confirm_trade` also sets `partner_seat` from the value's 11th item (a color). Give and get are from the offerer's side.
- **Checks:**
  - `confirm_trade`: the mover changes by −give and +get; the partner by +give and −get; nothing else.
  - `offer_trade`, `accept_trade`, `reject_trade`, `cancel_trade`: no card changes.
- **`players`:** `trades_offered` (the seat's `offer_trade` moves), `trades_made` (`confirm_trade` moves as mover or partner), `player_got_<r>` and `player_gave_<r>` (the seat's positive and negative changes of r on `confirm_trade` moves). 0 when none.

- [ ] **Step 1: Write the failing tests**

```python
def test_trade_moves_name_their_cards(trade_records):
    # every confirm_trade row has non-empty trade_give and trade_get and a partner_seat != seat,
    # and its card rows are exactly: mover -give +get, partner +give -get

def test_trading_games_pass_every_check(trade_raw, trade_s):
    assert find_problems(trade_raw, trade_s) == []

def test_a_trade_that_pays_twice_is_caught(trade_raw, trade_s):
    # add +1 of the trade_get card for the partner on a confirm_trade move: a "move:" problem

def test_trade_columns(trade_raw, trade_s):
    # trades_offered == offer_trade count per seat; trades_made == confirm_trade as mover or partner;
    # sum over seats of player_got_r == sum of player_gave_r, per game and resource
```

- [ ] **Step 2: Run, watch it fail**

Run: `.venv\Scripts\python -m pytest tests/test_trades_recorded.py -v`
Expected: FAIL (KeyError or assertion on `trade_give`)

- [ ] **Step 3: Implement the four changes**

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

- [ ] **Step 5: Commit**

```
git add src/catan/sim/recorder.py src/catan/data tests/conftest.py tests/test_trades_recorded.py
git commit -m "Phase 4: player trades recorded in the tables and checked"
```

---

### Task 5: Commands for trading batches, Gate 2 and the tracker

**Files:**
- Modify: `scripts/sim_batch.py` (each bot spec goes through `parse_bot` inside the worker; specs stay strings across processes)
- Modify: `src/catan/stats.py` (`paired_diff`)
- Create: `scripts/gate2.py`, `scripts/tracker_accuracy.py`
- Test: `tests/test_stats.py` (add), `tests/test_scripts.py` (add)

**Interfaces:**
- `paired_diff(a: list[int], b: list[int]) -> tuple[float, float, float]`: the mean of a − b, with its 95% range (normal approximation: mean ± 1.96 × sd / √n)
- `scripts/gate2.py <batch> [<batch> ...]`: for each batch:
  - the **odd bot** (the spec that appears in exactly one seat per game): its win rate with its Wilson range, and the others' combined rate;
  - trades per game (`confirm_trade`), the acceptance rate (`accept_trade` over `accept_trade` + `reject_trade`, not counting offerers answering their own offer), and rolls per game;
  - for a batch whose odd bot is `F`: PASS or FAIL under the rule in Global Constraints. The accept-only half of the rule is judged when both batches are given.
- `scripts/tracker_accuracy.py <first> <count>`: plays games of 4 `T` and reports:
  - the share of (move, watcher, opponent) checks where the estimate equals the real hand;
  - the same share among those flagged exact (must be 100%);
  - the mean absolute card error per opponent.

- [ ] **Step 1: Write the failing tests**

```python
def test_paired_diff():
    mean, lo, hi = paired_diff([1, 0, 1, 1], [0, 0, 1, 0])
    assert mean == 0.5 and lo < 0.5 < hi

def test_sim_batch_with_traders(tmp_path):
    r = run("scripts/sim_batch.py", "tt", "0", "4", "F", "T", "T(max_offers=1)", "T",
            "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    bots = set(load("tt", "players", root=tmp_path)["bot"])
    assert "F" in bots and Dials().name() in bots and Dials(max_offers=1).name() in bots
```

- [ ] **Step 2: Run, watch them fail**

Run: `.venv\Scripts\python -m pytest tests/test_stats.py tests/test_scripts.py -v`
Expected: FAIL (ImportError: `paired_diff`; the old `sim_batch.py` can't build "T")

- [ ] **Step 3: Implement the four changes**

- [ ] **Step 4: Run the whole suite**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

- [ ] **Step 5: Commit**

```
git add scripts/sim_batch.py scripts/gate2.py scripts/tracker_accuracy.py src/catan/stats.py tests/test_stats.py tests/test_scripts.py
git commit -m "Phase 4: trading batches, a Gate 2 summary and a tracker accuracy report"
```

---

### Task 6: First look: tracker accuracy, speed, and Gate 2 with the starting dials

No new code unless something fails. If it does, debug it (superpowers:systematic-debugging) before going on.

- [ ] **Step 1:** `.venv\Scripts\python scripts/tracker_accuracy.py 0 50`. Expected: 100% correct among the checks flagged exact; write down the other numbers.
- [ ] **Step 2:** In the background, run `.venv\Scripts\python scripts/sim_batch.py G2pre_F 310000 1000 F T T T` and `... G2pre_A 310000 1000 "T(max_offers=0)" T T T`. Both must finish with every check passing. Note the time per game.
- [ ] **Step 3:** `.venv\Scripts\python scripts/gate2.py G2pre_F G2pre_A`. Write down the win rates, trades per game, acceptance rate and rolls per game. A result far from the pass rule doesn't stop the plan: tuning may change it. But if there are almost no trades (under 1 per game), stop and debug the Trader first.
- [ ] **Step 4:** Record the numbers in the ledger for Task 8's docs. Nothing to commit.

---

### Task 7: Tuning the dials

**Files:**
- Create: `scripts/tune_trader.py`
- Test: `tests/test_tune.py`

**Interfaces:**
- **`keep_change(diffs: list[int]) -> bool`:** true when `paired_diff`'s lower end is above 0. `diffs` holds the candidate's win (1 or 0) minus the current best's, game by game, for the bot in the first color.
- **`GRID`**, the values each dial tries:

  | Dial | Values |
  |---|---|
  | caution | 0, 0.5, 1, 2 |
  | push | 0, 0.5, 1 |
  | desperation | 0, 0.5, 1 |
  | min_value | 1, 2, 5 |
  | max_offers | 1, 2, 3 |
  | team_up | 0, 0.5, 1 |

- **`scripts/tune_trader.py`:**
  - Coordinate search, starting from `Dials()`, over the dials in the order above.
  - Round 1 uses 500 games (game numbers 100000 to 100499); round 2 uses 1,000 games (100000 to 100999).
  - **Each candidate:** the candidate spec plays the first color against 3 × the current best. **The baseline:** 4 × the current best, on the same game numbers, compared through the same first color (same seat, same dice).
  - Games are played with `run_game` (no recording), in parallel. Results are saved to `data/tuning/<timestamp>.json`: every candidate, its paired mean and range, and the kept dials.
  - **Held-out check:** the final dials against `Dials()` on games 200000 to 201999.
  - It prints a summary.

- [ ] **Step 1: Write the failing tests**

```python
def test_keep_change():
    assert keep_change([1] * 60 + [0] * 40)        # clearly better
    assert not keep_change([1, -1] * 50)           # no difference
    assert not keep_change([-1] * 30 + [0] * 70)   # worse

def test_tuning_runs_end_to_end(tmp_path):
    # run tune_trader.py with --games 4 --rounds 1 --only caution --root tmp_path: returncode 0, a JSON written
```

- [ ] **Step 2: Run, watch them fail**

Run: `.venv\Scripts\python -m pytest tests/test_tune.py -v`
Expected: FAIL (ModuleNotFoundError)

- [ ] **Step 3: Implement `tune_trader.py`.** Options: `--games`, `--rounds`, `--only <dial>` and `--root`, for tests.

- [ ] **Step 4: Run the whole suite, commit**

Run: `.venv\Scripts\python -m pytest`
Expected: all pass

```
git add scripts/tune_trader.py tests/test_tune.py
git commit -m "Phase 4: tune the Trader's dials from game outcomes, with a held-out check"
```

- [ ] **Step 5:** Run the full tuning in the background: `.venv\Scripts\python scripts/tune_trader.py`. Record the kept dials, each kept change's paired difference and range, and the held-out result in the ledger.

---

### Task 8: The official Gate 2, and the docs

- [ ] **Step 1: Run the four official batches** in the background, with `T*` = the tuned dials' spec:
  - `G2_F`: games 300000 to 301999, bots `F T* T* T*`
  - `G2_A`: the same games, bots `T*(max_offers=0) T* T* T*`
  - `G2_F_human` and `G2_A_human`: the same, with `table=human` on every Trader

  All checks must pass.
- [ ] **Step 2:** `.venv\Scripts\python scripts/gate2.py G2_F G2_A`, then the same for the two human-like batches. Record PASS or FAIL against the rule fixed in advance.
- [ ] **Step 3: Update the docs** with the measured numbers, in plain English and without em dashes:
  - `docs/FINDINGS.md`: tracker accuracy, tuning (kept dials, paired differences, held-out check), and Gate 2 (both tables). Each with date, data, method, answer, sample size and caveats; all of it is bots, not humans.
  - `docs/TRADING.md` section 8: our model as built.
  - `docs/DECISIONS.md`: the approved design, and the tuned dials.
  - `docs/SIMULATION.md`: games are no longer always bank-only; the Trader.
  - `docs/DATA_SCHEMA.md`: the trade columns.
  - `ROADMAP.md`: Phase 4 items ticked, and the next action.
  - `docs/LEARNING_LOG.md`: estimating hidden information, tuning versus overfitting, held-out checks, paired comparisons.
- [ ] **Step 4:** Run the whole suite, then commit:

```
git add docs ROADMAP.md README.md
git commit -m "Phase 4 part 1: Gate 2 result, tuned dials, docs, roadmap and learning log"
```
