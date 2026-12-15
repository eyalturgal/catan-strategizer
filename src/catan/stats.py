"""Small statistics helpers used by the analysis scripts.

wilson:  a 95% range for a win rate (or any share) from k successes in n tries.
         Better than "plus or minus 2 standard errors" when n is small or the
         share is near 0% or 100%.
chi2_sf: how often a spread at least this big would happen by luck alone
         (the "p-value" of a chi-square test), e.g. for "do seats win equally?".
two_sided_p: the same "by luck alone" chance for a result measured in standard
         errors (z), e.g. for "do earlier seats win more?".
paired_diff: the average difference between two versions played on the same
         games (same boards, seats and dice), with its 95% range. Pairing
         cancels most of the luck, so fewer games give a clear answer.
ratio_range: a 95% range for one win rate divided by another, e.g. "players
         with a mistake win 0.6 times as often as players without it". Lets
         groups with different average win rates (strong users, bots) be
         compared on the same scale.
"""

import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% range (Wilson method) for a share of k out of n."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def chi2_sf(x: float, df: int) -> float:
    """Chance of a chi-square value at least x if nothing is going on (series formula)."""
    s, z = df / 2, x / 2
    term = total = 1 / s
    for n in range(1, 500):
        term *= z / (s + n)
        total += term
    lower = math.exp(-z + s * math.log(z) - math.lgamma(s)) * total
    return max(0.0, 1 - lower)


def two_sided_p(z: float) -> float:
    """Chance of a result at least |z| standard errors from zero, either way, by luck alone."""
    return math.erfc(abs(z) / math.sqrt(2))


def paired_diff(a: list[int], b: list[int]) -> tuple[float, float, float]:
    """Mean of a - b game by game, with a 95% range (normal approximation)."""
    if len(a) != len(b) or not a:
        raise ValueError("paired_diff needs two equally long, non-empty lists")
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean = sum(d) / n
    var = sum((x - mean) ** 2 for x in d) / (n - 1) if n > 1 else 0.0
    half = 1.96 * math.sqrt(var / n)
    return mean, mean - half, mean + half


def ratio_range(k1: int, n1: int, k2: int, n2: int, z: float = 1.96) -> tuple[float, float]:
    """95% range for (k1/n1) / (k2/n2), by the usual log method (Katz). nan if either side has no wins."""
    if k1 == 0 or k2 == 0:
        return math.nan, math.nan
    ratio = (k1 / n1) / (k2 / n2)
    spread = math.sqrt(1 / k1 - 1 / n1 + 1 / k2 - 1 / n2)
    return ratio * math.exp(-z * spread), ratio * math.exp(z * spread)
