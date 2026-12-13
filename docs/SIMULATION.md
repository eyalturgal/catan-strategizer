# Simulation: how games are simulated, and what they can't tell us

Every simulated finding in `FINDINGS.md` comes from games played by bots, not people. This page says how those games are played and where they stop being evidence about real play. Each simulated finding links here.

**Last updated:** 2026-12-10.

---

## 1. How a simulated game is played

- **Engine:** Catanatron 3.3.0, installed from GitHub and pinned to one commit (`requirements.txt`). Its rules match Colonist's 4-player ranked game, with the small differences listed in `RULES.md` section 6.
- **Boards:** our own generator (`src/catan/board/generate.py`), the way Colonist builds boards: terrain and harbor types shuffled, numbers by the official spiral from a random corner in a random direction. Translated into Catanatron's map by `src/catan/sim/translate.py`, checked corner by corner on 1,006 boards (`tests/test_translate.py`). We don't use Catanatron's own boards: its spiral always starts at the same hex.
- **Bots:** Catanatron's. The main bot is F (value function: scores each possible move with a formula, looking one move ahead); key results are rechecked with AlphaBeta (looks two moves ahead, averaging over dice rolls), which is clearly stronger but about 30 times slower (`FINDINGS.md`, 2026-12-07; `DECISIONS.md`, 2026-12-08).
- **Dice:** our own fair dice, from a seeded stream (`src/catan/sim/runner.py`). Two versions of an experiment with the same seed see the same rolls. Random dice only, matching how Eyal plays (2026-12-09; Colonist's balanced dice are described in `RULES.md` section 2 but not used).
- **Seats:** Catanatron shuffles the seating every game (from the seed); every row records the seat.
- **Repeatable:** every game is fixed by its seed and replays exactly, move for move, as long as Python's hash seed is fixed too. Every simulation script fixes it itself (`ensure_hash_seed`). Checked across computers on 2026-12-10: the same game (Colonist board 1, seed 7) came out identical on Eyal's Windows computer and in the Linux cloud session, so results from either can be combined.
- **Saved games** (from 2026-12-10): every move, card change and turn of every game, under `data/raw/sim/<batch>/`, with summary tables (players, boards, games) under `data/processed/<batch>/`. Never committed; rebuild them by rerunning the script with the same numbers. Tables and columns: `DATA_SCHEMA.md`. (Phase 2 saved one row per player per game under `data/sim/`; those files are gone, and the same games were replayed into the new tables.)

## 2. What bot games can't tell us

| Limit | Why it matters | Where it's documented |
|---|---|---|
| **No player trading.** Catanatron's bots never offer a trade, F rejects every offer, and the search bots crash on one. Simulated games are bank-and-harbor only until our trading layer exists (Phase 4) | Harbors look more valuable than with people, holding a scarce resource gives no bargaining power, and games run longer (84 rolls vs 64 in real games) | `TRADING.md` 7a |
| **F watches one opponent.** Its scoring formula looks at its own position and the next player's production only | It can ignore a runaway leader across the table | `TRADING.md` 7a |
| **AlphaBeta counts cards perfectly.** Inside its search it uses opponents' real hands (e.g. for Monopoly) | It plays a slightly easier game than a human can | `TRADING.md` 7a |
| **Bot fingerprints.** A plan can beat these bots because of their blind spots | Rankings from bot games may not hold at a human table | `TRADING.md` section 10 |
| **No table talk, no grudges, no tilt** | Robber targeting, boycotts of the leader and deals are all human | `TRADING.md` sections 4 and 10 |
| **Small rule differences** | Win timing, bank shortages | `RULES.md` section 6 |
| **Unknown skill match.** Bots aren't calibrated to any human skill level | "What wins against these bots" is not "what wins on Colonist" | `DECISIONS.md` 2026-11-29 guardrails |

**So every simulated finding carries this label:** what works against these bots, with bank-and-harbor trading only, under these rules. Where a real-game comparison exists (the 50 Kaggle games, Catan Trainer), the finding says how the two compare.

## 3. Scripts that produce simulated results

| Script | What it does |
|---|---|
| `scripts/bot_benchmark.py`, `scripts/bot_benchmark_summary.py` | Bot speed and strength (Catanatron's own boards) |
| `scripts/bot_trade_test.py` | How Catanatron's bots answer trade offers |
| `scripts/sim_batch.py` | Play a batch of games on Colonist-style boards, record every move, build and check the tables |
| `scripts/build_tables.py` | Rebuild a batch's summary tables from its saved record, without replaying |
| `scripts/sim_vs_real.py` | A batch compared with the 50 real games |
| `scripts/gate1.py` | Gate 1: the same board played with a strong and a weak forced opening |
