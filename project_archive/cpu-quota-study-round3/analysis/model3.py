#!/usr/bin/env python3
"""model3.py -- two-level bandwidth model with per-quota global cap and CPU-local budgets.

Corrected relative to model2:
  * the global pool is capped at quota + burst (burst = 0 here), i.e. one quota;
  * the CPU-local remainder is modelled separately: execution consumes local budget,
    and a slice is pulled from the global pool only when the local remainder runs out;
  * a level throttles only when its local remainder is exhausted and its global pool
    cannot provide another slice.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'data', 'processed')
SLICE = 5


class Level:
    def __init__(self, quota, period, cap_bank=True):
        self.quota = quota; self.period = period; self.cap = quota
        self.glob = quota
        self.local = 0
        self.throttled = False
        self.thr_ms = 0
        self.thr_events = 0

    def refill(self):
        self.glob = min(self.glob + self.quota, self.cap)
        self.throttled = False

    def want_run(self):
        return self.local > 0 or self.take_slice()

    def take_slice(self):
        if self.glob >= SLICE:
            self.glob -= SLICE
            self.local += SLICE
            return True
        if self.glob > 0:
            self.local += self.glob
            self.glob = 0
            return True
        return False


def sim(phi, pq=50, pp=100, cq=25.5, cp=50, warmup=2000, measure=2000, bank_cap=True):
    P = Level(pq, pp); C = Level(cq, cp)
    P.glob = pq; C.glob = cq
    ev = []
    p_block = c_block = 0
    p_events = c_events = 0
    for t in range(-warmup, measure):
        if (t - phi) % pp == 0:
            P.refill()
        if t % cp == 0:
            C.refill()
        okp = P.want_run(); okc = C.want_run()
        if okp and okc:
            P.local -= 1; C.local -= 1; ev.append(1)
        else:
            ev.append(0)
            bp = (P.local <= 0 and P.glob <= 0)
            bc = (C.local <= 0 and C.glob <= 0)
            if bp:
                p_block += 1
            if bc:
                c_block += 1
            if bp and not P.throttled:
                P.throttled = True; p_events += 1
            if bc and not C.throttled:
                C.throttled = True; c_events += 1
    # attribute only seconds where the level is the unique blocker
    stalls, cur = [], 0
    for x in ev[warmup:]:
        if not x:
            cur += 1
        elif cur:
            stalls.append(cur); cur = 0
    if cur:
        stalls.append(cur)
    P.thr_ms = p_block; C.thr_ms = c_block
    P.thr_events = p_events; C.thr_events = c_events
    return stalls, P, C

def main():
    rows = []
    for q in (25, 25.5):
        for phi in range(0, 100, 1):
            stalls, P, C = sim(phi, cq=q)
            if not stalls:
                continue
            rows.append({'child_quota': q, 'phi': phi, 'max_stall': max(stalls),
                         'mean_stall': round(sum(stalls) / len(stalls), 2), 'n_stalls': len(stalls),
                         'parent_thr_ms': P.thr_ms, 'child_thr_ms': C.thr_ms,
                         'parent_thr_ev': P.thr_events, 'child_thr_ev': C.thr_events,
                         'regime': 'parent' if C.thr_ms == 0 else ('child' if P.thr_ms == 0 else 'mixed')})
    out = os.path.join(OUT, 'model3_phi.csv')
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    for q in (25, 25.5):
        rs = [r for r in rows if r['child_quota'] == q]
        import collections
        c = collections.Counter(r['regime'] for r in rs)
        print('child=%.1f' % q, dict(c), 'max stall range',
              min(r['max_stall'] for r in rs), max(r['max_stall'] for r in rs))
    print('wrote', out)


if __name__ == '__main__':
    main()