# Rules Reference

The rules the project relies on, each labeled by how much to trust it. Board setup details are in `BOARD_SETUP.md`; this file covers everything else, plus a summary of the board.

**Last updated:** 2026-12-07 (section 6: Catanatron checked against these rules).

## How much to trust each source

| Label | Source | Trust |
|---|---|---|
| **Official** | CATAN Game Rules & Almanac, 2020 printing (catan.com) | The rules of the game |
| **Colonist** | Colonist's own pages: rules page, FAQ, store, engineering blog, patch notes | How Colonist actually runs it |
| **Evidence** | Our own checks (screenshots, data, code) | As strong as the sample size |
| **Third party** | Fan sites, guides, other people's code | A lead to check, never a fact |

---

## 1. The board (summary)

**Random every game** (Official, verified on Colonist):
- Terrain: the 19 hexes are shuffled, so the desert can be anywhere
- Harbor types: shuffled across the 9 harbor spots
- Number spiral: starts at a random corner of the island, in a random direction

**Fixed every game:**
- The shape, and the 9 harbor spots (Official; Evidence: 4 of 4 screenshots)
- The order of the numbers along the spiral: 5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11 (Official; Evidence: 4 of 4 screenshots match exactly)

**Colonist's own wording backs this up** (Colonist, store page, read 2026-11-30): it sells a separate map, "Base Random", described as the classic base map with no fixed numbers. So the regular base map has fixed numbers: the spiral. If Eyal ever plays in a room using "Base Random", the numbers are dealt randomly instead.

**How many different boards?** (computed) about 244 billion terrain layouts x 15,120 harbor arrangements x 12 spiral setups: roughly 44 quadrillion. You'll never see the same board twice, but the numbers always follow one of the 12 spiral patterns for wherever the desert is.

## 2. Dice: random vs balanced

**Random dice** (Colonist's original, and real dice): every roll is independent. A 7 is always 6 in 36, no matter what came before. Over one game the counts can wander far from the odds. Colonist's own analysis: in a 50-turn game, there's a 57% chance some number gets rolled 3 times in a row.

**Balanced dice** (Colonist, engineering blog, "How We Built a Fair Dice Algorithm", 30 Sep 2020): instead of rolling, the game draws from a deck of the 36 possible dice combinations.
- A combination that's been drawn can't come up again until the deck is reshuffled, which happens when 12 cards are left
- On top of that, the chance of rolling the same number twice in a row is cut by 30%
- Colonist reports that this brings a game's roll counts much closer to the expected odds, and cuts what it calls "doubles" (repeats) from 5.43 to 3.75 per game
- It's an optional setting; the original random dice still exist

**What it means for us:**
- Pips stay the right measure either way: the deck holds exactly the 36 combinations, so long-run frequencies are the same
- With balanced dice there's less luck inside a single game, and a number that hasn't come up lately is a bit more likely soon (until the reshuffle)
- Our simulations need to use whichever dice Eyal plays with

**Third party, unconfirmed:** a guide says that in 1v1, Colonist also adjusts the chance of a 7 depending on whose turn it is. Colonist's blog doesn't mention it.

**Open:** which dice Colonist's ranked games use isn't stated on its rules page or FAQ.

## 3. Game rules for the simulation (Official)

**Pieces per player:** 5 settlements, 4 cities, 15 roads. The bank has 95 resource cards (19 of each) and 25 development cards.

**Building costs:**

| Build | Cost | Points |
|---|---|---|
| Road | 1 brick, 1 wood | 0 |
| Settlement | 1 brick, 1 wood, 1 sheep, 1 wheat | 1 |
| City (upgrades a settlement) | 3 ore, 2 wheat | 2 |
| Development card | 1 ore, 1 sheep, 1 wheat | 0 (1 if it's a victory point card) |

**Setup:** snake order 1-2-3-4-4-3-2-1, a settlement and a road each time. The second settlement pays its starting resources (one card per touching hex). Only the distance rule applies during setup.

**A turn:** roll for production, then trade, then build, in any order. One development card may be played at any time during your turn, but not one bought that same turn (victory point cards are the exception).

**Production:** each settlement gets 1 card and each city 2 cards when a touching hex's number is rolled. If the bank can't pay everyone a resource, nobody gets it that turn, unless only one player is affected.

**Rolling a 7:** nobody produces. Everyone holding more than 7 cards discards half, rounded down. The roller moves the robber to a new hex and steals 1 random card from a player with a building there. The robber's hex produces nothing while it's there.

**Trading:** only with the player whose turn it is (other players can't trade among themselves). With the bank: 4:1 always; 3:1 with a generic harbor; 2:1 for the resource of a 2:1 harbor.

**Development cards (25):** 14 knights, 2 road building, 2 year of plenty, 2 monopoly, 5 victory points.
- Knight: move the robber and steal
- Road building: 2 free roads
- Year of plenty: take any 2 resources from the bank
- Monopoly: name a resource, and every other player gives you all of theirs
- Victory point: hidden 1 point, revealed only to win

**Special cards (2 points each):** Longest Road (at least 5 connected road segments, taken over by anyone who builds a longer one) and Largest Army (the first to play 3 knights, taken over by anyone who plays more).

**Winning:** 10 points on your own turn. Reaching 10 on someone else's turn means you win at the start of your next turn.

## 4. Colonist's settings

**Base game rules page** (Colonist): 10 points to win; holding 8 or more cards on a 7 means discarding half (the same as the official "more than 7"); Longest Road needs 5 roads, Largest Army 3 knights.

**Ranked modes** (Colonist FAQ, updated 6 Nov 2026):

| Mode | Points | Discard when holding more than | Friendly Robber | Turn timer |
|---|---|---|---|---|
| 4 players | 10 | 7 | not listed | 60 s |
| 1v1 | 15 | 9 | yes | 30 s |
| Cities & Knights | 13 | 7 | not listed | 60 s |
| Colonist Rush | 10 | 9 | not listed | 5 s |

Bank card counts are hidden in all modes.

**Friendly Robber** (Colonist, patch notes, described for 1v1): a player can't be blocked or robbed until they visibly have more than 2 points (hidden victory point cards don't count).

**Tournaments** (Colonist blog, Colonist Championship rules): 4 players, 10 points, 7-card discard limit, Friendly Robber off.

## 5. Still to find out
- ~~Which dice Eyal plays with~~ Answered 2026-12-09: Eyal plays with **random dice only**, so the simulations use random dice only
- Whether the spiral starts at all 6 corners (more screenshots)

## 6. Catanatron vs these rules (Evidence: its code, version 3.3.0, read 2026-12-07)

**Matches:** 10 points to win, discard half (rounded down) when holding more than 7 on a 7, no friendly robber (it's a setting, off by default), robber starts on the desert, bank of 19 of each resource, 25 development cards (14 knights, 2 road building, 2 year of plenty, 2 monopoly, 5 victory points), one development card per turn and not one bought that turn, Longest Road from 5 roads, Largest Army from 3 knights, snake setup with starting resources from the second settlement, the official spiral's number order.

**Differences:**

| Rule | Official / Colonist | Catanatron | How much it matters |
|---|---|---|---|
| Where the number spiral starts | Random corner, random direction (Colonist, seen on 5 screenshots) | Always the same corner and direction | Number layouts relative to the fixed harbor spots differ from Colonist's. Fix: build boards with our own generator and pass them in (Phase 2 translator) |
| Seating order | Set by the game | Shuffled at random every game | None, as long as we record it (our scripts do) |
| Bank runs out of a resource | Nobody gets it, unless only one player is owed it: then they get what's left | Nobody gets it, ever | Small: the bank rarely runs short |
| When you win | Only on your own turn | The moment anyone reaches 10, even on another player's turn (if two players reach 10 on the same move, the later seat) | Small, now measured: 15 of 4,000 F games (0.4%) ended on someone else's turn, all from Longest Road switching after a road was cut (`FINDINGS.md`, 2026-12-10) |
| Dice | Random, or balanced if Colonist's balanced dice are on (`RULES.md` section 2) | Random only | None: Eyal plays with random dice only (2026-12-09) |
| Player trading | Allowed | Possible in the engine, but its bots never offer, F never accepts, the search bots crash on offers, and the engine asks the offerer about its own offer (`TRADING.md` 7a) | Large: default simulations are bank-and-harbor only |

## Sources
- Official rules: https://www.catan.com/sites/default/files/2021-06/catan_base_rules_2020_200707.pdf
- Colonist rules page: https://colonist.io/catan-rules/
- Colonist FAQ: https://colonist.instantdocsbase.com/doc/faq
- Colonist store (maps): https://colonist.io/store
- Colonist engineering blog on dice: https://blog.colonist.io/designing-balanced-dice/
- Colonist patch notes: https://colonist.io/patch-notes
- Colonist Championship rules: https://blog.colonist.io/colonist-championship-4-rules-dates-more/
- Third-party note on 1v1 sevens: https://catantrainer.com/blog/colonist-io-ranked-tips
