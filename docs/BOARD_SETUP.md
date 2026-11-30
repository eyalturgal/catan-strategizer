# Board Setup: how a classic Catan board is built

How terrain, harbors and number tokens get placed, in the official rules and on Colonist. The board generator (Phase 1, step 4) follows this file.

**Last updated:** 2026-11-29. Each fact is marked **official** (from the rulebook), **computed** (by our own code), **from other sources**, or **verified on Colonist** (checked against real Colonist boards).

**Bottom line: Colonist follows the official rules.** All 4 of Eyal's screenshots match the official spiral exactly, and their harbors sit on the standard 9 spots (section 4). Colonist's own store backs it up: it sells a separate "Base Random" map, described as the classic map with no fixed numbers (read 2026-11-30). The board generator, `src/catan/board/generate.py`, builds boards exactly this way. Game rules and Colonist's settings are in `RULES.md`.

---

## 1. The official rules

Source: CATAN Game Rules & Almanac (2020 printing), catan.com, Almanac entry "Set-up, Variable". Paraphrased here; the PDF is at https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf

**Terrain (official):** shuffle the 19 terrain hexes face down and lay them out at random. No other rules: any resource can sit next to any other.

**Harbors (official):** the frame has 9 fixed harbor spots. The 9 harbor pieces (4 generic 3:1, plus one 2:1 for each resource) are placed on those spots at random. So the **positions are fixed and the types are shuffled**. Optional variant: shuffle the order of the frame pieces to move the harbors slightly.

**Number tokens (official):** each token has a letter, A to R, on its back. Start at a corner of the island and place the tokens in alphabetical order, going counterclockwise in a spiral toward the center. Skip the desert. The robber starts on the desert.

**Fully random alternative (official):** deal the tokens in random order instead, but red numbers (6 and 8) may not sit on touching hexes. Swap tokens until they don't.

## 2. The spiral in detail

**Token order A to R** (the rulebook shows it only in a picture; confirmed by Catanatron's code, a second independent source, and Eyal's 4 Colonist boards):

| A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 2 | 6 | 3 | 8 | 10 | 9 | 12 | 11 | 4 | 8 | 10 | 9 | 4 | 5 | 6 | 3 | 11 |

Notice it alternates strong and weak numbers. That's what spreads the good numbers around the island.

**The path (verified on Colonist):** the 12 coastal hexes in order from a corner hex, then the 6 inner-ring hexes starting from the one next to the starting corner, same direction, then the center. The desert is skipped and the order carries on at the next hex. If the starting corner is the desert, the first token goes on the next hex.

**What the spiral always produces (computed,** `scripts/spiral_vs_random.py`, **all 228 possible setups:** 6 starting corners x 2 directions x 19 desert spots**):**
- Exactly **3 red numbers on the coast and 1 in the inner ring**, never in the center
- Red numbers **never touch**
- The **2 and the 12 are always on the coast**
- The **center hex is always an 11** (or the desert, when the desert lands there)
- The inner ring always holds a 9, 4, 5, 6 and 3, plus one of: a 10, an 11, or the desert

**Fully random tokens, for comparison (computed, 200,000 boards, red numbers redealt until they don't touch):** the 3-on-the-coast, 1-inside pattern happens only 39.4% of the time. The 2 and 12 are both on the coast 34.5% of the time. The center is an 11 or the desert 15.9% of the time.

## 3. Harbor positions

The 9 standard spots (from Catanatron's base map; **verified on Colonist**, section 4). Going around the coast's 30 edges, the harbors are spaced 3, 3, 4 edges apart, repeating. On our hex numbers:

| Spot | Hex | Side with the harbor |
|---|---|---|
| 1 | 0 | upper left |
| 2 | 1 | upper right |
| 3 | 6 | upper right |
| 4 | 11 | right |
| 5 | 15 | lower right |
| 6 | 17 | lower right |
| 7 | 16 | lower left |
| 8 | 12 | left |
| 9 | 3 | left |

Each harbor serves the 2 corners at the ends of its edge. In code: `src/catan/board/harbors.py` (spots 1 to 9 here are indexes 0 to 8 there).

## 4. Colonist.io (verified on 5 boards, 2026-11-29 and 30)

Eyal's screenshots are saved in `data/raw/screenshots/` (local only) and transcribed in `src/catan/board/examples.py`. `scripts/check_colonist_screenshots.py` tries every spiral setup on each board.

| Board | Desert | Spiral starts at | Direction (on screen) | All 18 numbers match the spiral? | Harbors on the 9 standard spots? | Harbor types, spots 1 to 9 |
|---|---|---|---|---|---|---|
| 1 | hex 7 | hex 7, left corner (the desert, so A goes on hex 3) | clockwise | yes | yes | 3:1, sheep, ore, brick, 3:1, 3:1, wheat, wood, 3:1 |
| 2 | hex 12 | hex 7, left corner | clockwise | yes | yes | wheat, brick, 3:1, 3:1, ore, sheep, 3:1, wood, 3:1 |
| 3 | hex 17 | hex 2, upper right corner | clockwise | yes | yes | 3:1, wood, wheat, ore, 3:1, 3:1, sheep, 3:1, brick |
| 4 | hex 8 | hex 7, left corner | counterclockwise | yes | yes | brick, 3:1, wheat, ore, 3:1, wood, 3:1, 3:1, sheep |
| 5 (2026-11-30) | hex 12 | hex 0, upper left corner | counterclockwise | yes | yes | 3:1, 3:1, brick, sheep, wheat, 3:1, wood, ore, 3:1 |

**What this shows:**
- **Numbers follow the official spiral.** An exact 18-number match is not a coincidence: random tokens have trillions of possible arrangements, and only 12 of them (per desert spot) are spirals.
- **The starting corner varies** (seen: left corner 3 times, upper right once, upper left once: 3 of the 6 corners so far) **and so does the direction** (3 clockwise, 2 counterclockwise). Assumption for the generator: any of the 6 corners, either direction. More screenshots will show whether all 6 corners really occur.
- **Harbors sit on the same 9 spots every game, and only the types change.** The board is never rotated.
- **Terrain looks fully random** (board 4 has all three brick hexes in the top row).

**Also known (Colonist's patch notes):** rooms have settings including Friendly Robber and Balanced Dice. Balanced Dice means rolls are not fully independent: over a game, numbers come up closer to their expected counts than real dice would. Averages still follow the pips, but streaks are smoothed out. That matters when we measure luck.

## 5. Open questions
- Does the spiral start at all 6 corners equally? (more screenshots)
- Which dice does Eyal play with: random or balanced?
- Which settings do the games in any future dataset use? (read from the data)
