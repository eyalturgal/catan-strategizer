"""Where do red numbers land: official spiral vs fully random token placement?

Backs the 2026-11-29 entry in docs/FINDINGS.md. Run from the project folder:

    .venv\\Scripts\\python scripts/spiral_vs_random.py

1) The official spiral (rulebook: start at a corner of the island, place tokens
   A to R counterclockwise toward the center, skip the desert). Every start
   corner, both directions, every desert spot: 6 x 2 x 19 = 228 setups.
2) The rulebook's fully random alternative: deal tokens at random, redeal until
   no red numbers touch. 200,000 random boards (fixed seed, so it's repeatable).

The spiral itself comes from the board generator (src/catan/board/generate.py).
"""

import random
from collections import Counter

from catan.board.generate import SPIRAL_TOKENS, spiral_path
from catan.board.grid import HEX_COORDS, HEX_NEIGHBORS

RED = {6, 8}
HEX = {coord: h for h, coord in enumerate(HEX_COORDS)}


def ring_of(h):
    q, r = HEX_COORDS[h]
    return max(abs(q), abs(r), abs(q + r))  # 2 = outer ring (coast), 1 = inner ring, 0 = center


def describe(numbers):
    reds = [h for h, n in enumerate(numbers) if n in RED]
    rings = Counter(ring_of(h) for h in reds)
    red_pattern = (rings[2], rings[1], rings[0])  # (outer, inner, center)
    reds_touch = any(b in HEX_NEIGHBORS[a] for a in reds for b in reds if a < b)
    two_and_twelve_on_coast = all(ring_of(h) == 2 for h, n in enumerate(numbers) if n in (2, 12))
    center = numbers[HEX[(0, 0)]]
    return red_pattern, reds_touch, two_and_twelve_on_coast, center


def spiral_setups():
    patterns, touching, coast, centers = Counter(), 0, 0, Counter()
    for corner in range(6):
        for clockwise in (False, True):
            path = spiral_path(corner, clockwise)
            for desert in range(19):
                tokens = iter(SPIRAL_TOKENS)
                numbers = [None if h == desert else 0 for h in range(19)]
                for h in path:
                    if h != desert:
                        numbers[h] = next(tokens)
                pattern, touch, c, center = describe(numbers)
                patterns[pattern] += 1
                touching += touch
                coast += c
                centers["desert" if center is None else center] += 1
    return patterns, touching, coast, centers


def random_boards(n, seed=2026):
    rng = random.Random(seed)
    patterns, coast, center_ok, deals = Counter(), 0, 0, 0
    for _ in range(n):
        desert = rng.randrange(19)
        others = [h for h in range(19) if h != desert]
        while True:
            deals += 1
            tokens = list(SPIRAL_TOKENS)
            rng.shuffle(tokens)
            numbers = [None] * 19
            for h, t in zip(others, tokens):
                numbers[h] = t
            pattern, touch, c, center = describe(numbers)
            if not touch:
                break
        patterns[pattern] += 1
        coast += c
        center_ok += center in (None, 11)
    return patterns, coast, center_ok, deals


if __name__ == "__main__":
    patterns, touching, coast, centers = spiral_setups()
    print("OFFICIAL SPIRAL: 228 setups (6 corners x 2 directions x 19 desert spots)")
    print("  red numbers (outer, inner, center):", dict(patterns))
    print("  setups where red numbers touch:", touching)
    print("  setups with the 2 and 12 both on the coast:", coast)
    print("  center hex:", dict(centers))

    n = 200_000
    patterns, coast, center_ok, deals = random_boards(n)
    p_red = patterns[(3, 1, 0)] / n
    print(f"\nFULLY RANDOM, red numbers not touching: {n:,} boards ({deals / n:.1f} deals per board)")
    print(f"  3 reds outer, 1 inner, 0 center: {p_red:.1%}")
    print(f"  2 and 12 both on the coast:      {coast / n:.1%}")
    print(f"  center is the desert or an 11:   {center_ok / n:.1%}")
    print("  most common red patterns:", [(k, f"{v / n:.1%}") for k, v in patterns.most_common(5)])
    for k in (5, 10):
        print(f"  chance of the 3+1 red pattern {k} boards in a row: {p_red ** k:.1e}")
