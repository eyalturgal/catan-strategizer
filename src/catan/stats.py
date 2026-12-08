"""Small statistics helpers used by the analysis scripts.

wilson:  a 95% range for a win rate (or any share) from k successes in n tries.
         Better than "plus or minus 2 standard errors" when n is small or the
         share is near 0% or 100%.
chi2_sf: how often a spread at least this big would happen by luck alone
         (the "p-value" of a chi-square test), e.g. for "do seats win equally?".
two_sided_p: the same "by luck alone" chance for a result measured in standard
         errors (z), e.g. for "do earlier seats win more?".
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
