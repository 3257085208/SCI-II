#!/usr/bin/env python3
"""errata_stats.py -- corrected statistics for round 5B (95% CI, two-sided)."""
import math

def cp_ci(k, n, alpha=0.05):
    """Two-sided Clopper-Pearson interval at confidence 1-alpha (default 95%)."""
    if n == 0:
        return (0.0, 1.0)
    def cdf(p, kk):
        return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(0, kk+1))
    def root(f):
        lo, hi = 1e-12, 1-1e-12
        if f(lo) < 0: return 1.0
        if f(hi) > 0: return 0.0
        for _ in range(100):
            mid = (lo+hi)/2
            if f(mid) > 0: lo = mid
            else: hi = mid
        return (lo+hi)/2
    a2 = alpha/2
    lo = 0.0 if k == 0 else root(lambda p: cdf(p, k-1) - (1-a2))
    hi = 1.0 if k == n else root(lambda p: cdf(p, k) - a2)
    return (lo, hi)

if __name__ == '__main__':
    for k,n in ((3,3),(0,2),(1,2),(41,44),(2,3)):
        lo,hi = cp_ci(k,n)
        print('%d/%d -> [%.3f, %.3f]' % (k,n,lo,hi))
    # old (wrong) 90% variant for comparison
    def cp90(k,n):
        # original code used alpha=0.05 for the lower and 1-alpha for the upper
        import math as m
        def cdf(p,kk): return sum(m.comb(n,i)*p**i*(1-p)**(n-i) for i in range(0,kk+1))
        def root(f):
            lo,hi=1e-12,1-1e-12
            if f(lo)<0: return 1.0
            if f(hi)>0: return 0.0
            for _ in range(100):
                mid=(lo+hi)/2
                if f(mid)>0: lo=mid
                else: hi=mid
            return (lo+hi)/2
        lo = 0.0 if k==0 else root(lambda p: cdf(p,k-1)-0.95)
        hi = 1.0 if k==n else root(lambda p: cdf(p,k)-0.05)
        return (lo,hi)
    print('--- old (90%) ---')
    for k,n in ((3,3),(0,2),(1,2)):
        lo,hi=cp90(k,n); print('%d/%d -> [%.3f, %.3f]' % (k,n,lo,hi))
