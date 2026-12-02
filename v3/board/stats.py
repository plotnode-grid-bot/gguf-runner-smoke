"""Small statistics for the board, in plain Python.

wilson(x, n): Wilson score interval for a binomial proportion.
mcnemar_exact(b, c): two-sided exact McNemar test on the discordant pairs.
"""
from math import comb, sqrt

Z95 = 1.959963984540054


def wilson(successes, n, z=Z95):
    """(low, high) of the Wilson score interval. (0.0, 1.0) when n is 0."""
    if n <= 0:
        return 0.0, 1.0
    if not 0 <= successes <= n:
        raise ValueError("successes must be between 0 and n")
    p = successes / n
    z2 = z * z
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    half = z * sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def mcnemar_exact(b, c):
    """Two-sided exact p-value. b: A passes and B fails; c: A fails and B passes.

    Under the null hypothesis each discordant pair goes either way with
    probability 1/2, so min(b, c) is binomial(b + c, 1/2).
    """
    if b < 0 or c < 0:
        raise ValueError("counts must not be negative")
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)
