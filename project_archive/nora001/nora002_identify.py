#!/usr/bin/env python3
"""NORA-002 identifiability check (fixed). Two worlds, identical passive observables."""
import numpy as np
rng = np.random.default_rng(7)
Q, NVM, NOM = 2.0, 2, 8.0
SIGMA = 0.08

def passive(C, demand):
    used = np.minimum(demand, Q)
    alloc = Q * len(demand)
    steal = max(0.0, 1.0 - C / alloc) if alloc > C else 0.0
    runq = max(0.0, alloc - C)
    return dict(usage=tuple(np.round(used,6)), steal=round(steal,6), runqueue=round(runq,6))

A = dict(C=8.0, demand=np.array([2.0,2.0]))
B = dict(C=4.0, demand=np.array([2.0,2.0]))
pa, pb = passive(A['C'],A['demand']), passive(B['C'],B['demand'])
print("world A passive:", pa)
print("world B passive:", pb)
print("IDENTICAL PASSIVE OBSERVATIONS:", pa == pb)
print()

def probe(C, lam, l):
    return float(np.mean(np.minimum(lam, C) + rng.normal(0, SIGMA, l)))

def reliability(lam, l, trials=600):
    return np.mean([probe(A['C'],lam,l) > probe(B['C'],lam,l) for _ in range(trials)])

print("lam  l    P(separate)   service_gap   probe_cost(core-epochs)")
for lam in (2.0, 4.0, 5.0, 6.0, 8.0):
    gap = min(lam, A['C']) - min(lam, B['C'])
    for l in (1, 4, 16):
        r = reliability(lam, l)
        cost = lam * l / A['C']
        print(f"{lam:4.1f} {l:3d}   {r:8.3f}      {gap:5.2f}        {cost:6.3f}")
    if gap > 0:
        l95 = (1.96*SIGMA*np.sqrt(2)/gap)**2
        print(f"      -> analytic l95={l95:.2f} epochs, cost={lam*l95/A['C']:.3f} core-epochs")
    else:
        print("      -> service gap = 0: UNIDENTIFIABLE at any duration")
    print()
