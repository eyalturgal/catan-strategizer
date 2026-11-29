# Board Setup: how a classic Catan board is built

How terrain, harbors and number tokens get placed, in the official rules and (as far as we can tell) on Colonist. The board generator (Phase 1, step 4) follows this file.

**Last updated:** 2026-11-29. Each fact is marked **official** (from the rulebook), **computed** (by our own code), **from other sources**, or **to check on Colonist**.

---

## 1. The official rules

Source: CATAN Game Rules & Almanac (2020 printing), catan.com, Almanac entry "Set-up, Variable". Paraphrased here; the PDF is at https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf

**Terrain (official):** shuffle the 19 terrain hexes face down and lay them out at random. No other rules: any resource can sit next to any other.

**Harbors (official):** the frame has 9 fixed harbor spots. The 9 harbor pieces (4 generic 3:1, plus one 2:1 for each resource) are placed on those spots at random. So the **positions are fixed and the types are shuffled**. Optional variant: shuffle the order of the frame pieces to move the harbors slightly.

**Number tokens (official):** each token has a letter, A to R, on its back. Start at a corner of the island and place the tokens in alphabetical order, going counterclockwise in a spiral toward the center. Skip the desert. The robber starts on the desert.

**Fully random alternative (official):** deal the tokens in random order instead, but red numbers (6 and 8) may not sit on touching hexes. Swap tokens until they don't.

## 2. The spiral in detail

**Token order A to R** (the rulebook shows it only in a picture; confirmed by Catanatron's code and a second independent source):

| A | B | C | D | E | F | G | H | I | J | K | L | M | N | O | P | Q | R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | 2 | 6 | 3 | 8 | 10 | 9 | 12 | 11 | 4 | 8 | 10 | 9 | 4 | 5 | 6 | 3 | 11 |

Notice it alternates strong and weak numbers. That's what spreads the good numbers around the island.

**The path (our reading of the rule, matches Catanatron):** the 12 coastal hexes counterclockwise from a corner hex, then the 6 inner-ring hexes starting from the one next to the starting corner, same direction, then the center. The desert is skipped and the order carries on at the next hex.

**What the spiral always produces (computed,** `scripts/spiral_vs_random.py`, **all 228 possible setups:** 6 starting corners x 2 directions x 19 desert spots**):**
- Exactly **3 red numbers on the coast and 1 in the inner ring**, never in the center
- Red numbers **never touch**
- The **2 and the 12 are always on the coast**
- The **center hex is always an 11** (or the desert, when the desert lands there)
- The inner ring always holds a 9, 4, 5, 6 and 3, plus one of: a 10, an 11, or the desert

**Fully random tokens, for comparison (computed, 200,000 boards, red numbers redealt until they don't touch):** the 3-on-the-coast, 1-inside pattern happens only 39.4% of the time. The 2 and 12 are both on the coast 34.5% of the time. The center is an 11 or the desert 15.9% of the time.

## 3. Harbor positions

From Catanatron's standard base map (to check against the official frame and Colonist). Going around the coast's 30 edges, the harbors are spaced 3, 3, 4 edges apart, repeating. On our hex numbers:

| Hex | Side with the harbor |
|---|---|
| 0 | upper left |
| 1 | upper right |
| 6 | upper right |
| 11 | right |
| 15 | lower right |
| 17 | lower right |
| 16 | lower left |
| 12 | left |
| 3 | left |

Each harbor serves the 2 corners at the ends of its edge.

## 4. Colonist.io

**What we know (from Colonist's patch notes):** rooms have settings including Friendly Robber and Balanced Dice. Balanced Dice means rolls are not fully independent: over a game, the numbers come up closer to their expected counts than real dice would. Averages still follow the pips, but streaks are smoothed out. That matters when we measure luck.

**What we don't know:** no Colonist page we found says how it places numbers or harbors.

**Our hypothesis:** Colonist uses the official spiral. Evidence so far: Eyal noticed that every game seems to have 3 red numbers on the coast and 1 in the second ring. That is exactly what the spiral guarantees. Fully random placement does it only 39% of the time, so seeing it 10 boards in a row by chance would be about 1 in 11,000. But this observation is from memory, not a count, so it needs checking.

**Predictions to check on Eyal's screenshots.** If Colonist uses the official spiral, every board must show:
1. 3 red numbers on the coast, 1 in the inner ring, none in the center
2. The 2 and the 12 on the coast
3. An 11 or the desert in the center
4. Strongest check: start at one coastal corner, walk around the coast, and the numbers read 5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, skipping the desert (in one of the two directions)

And for harbors: 5. the same 9 spots every game, only the types change.

One board that breaks 1, 2 or 3 is enough to reject the hypothesis. Boards that pass all of them make it very likely.

## 5. Open questions
- Does Colonist use the spiral? (screenshots)
- Does Colonist start the spiral at a random corner, or always the same one?
- Are Colonist's harbors at the standard spots?
- Which dice does Eyal play with: random or balanced?
- Which settings do the dataset's games use? (read from `gameSettings` when we get the data)
