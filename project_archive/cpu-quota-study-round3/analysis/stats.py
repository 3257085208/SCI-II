#!/usr/bin/env python3
"""stats.py -- small, dependency-free resampling statistics."""
import random


def mean(v):
    return sum(v) / len(v) if v else float("nan")


def median(v):
    s = sorted(v)
    n = len(s)
    if not n:
        return float("nan")
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def bootstrap_ci(v, stat=mean, n=4000, seed=12345, alpha=0.05):
    rnd = random.Random(seed)
    k = len(v)
    if k == 0:
        return (float("nan"), float("nan"))
    vals = []
    for _ in range(n):
        vals.append(stat([v[rnd.randrange(k)] for _ in range(k)]))
    vals.sort()
    lo = vals[int((alpha / 2) * n)]
    hi = vals[int((1 - alpha / 2) * n) - 1]
    return (lo, hi)


def perm_test(a, b, n=20000, seed=999):
    """two-sided permutation test on the difference of means"""
    rnd = random.Random(seed)
    obs = mean(a) - mean(b)
    pool = list(a) + list(b)
    na = len(a)
    cnt = 0
    for _ in range(n):
        rnd.shuffle(pool)
        d = mean(pool[:na]) - mean(pool[na:])
        if abs(d) >= abs(obs) - 1e-12:
            cnt += 1
    return obs, (cnt + 1) / (n + 1)


def diff_ci(a, b, n=4000, seed=777):
    rnd = random.Random(seed)
    vals = []
    for _ in range(n):
        sa = [a[rnd.randrange(len(a))] for _ in range(len(a))]
        sb = [b[rnd.randrange(len(b))] for _ in range(len(b))]
        vals.append(mean(sa) - mean(sb))
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]
