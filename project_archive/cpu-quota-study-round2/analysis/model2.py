#!/usr/bin/env python3
"""model2.py -- discrete model with runtime banking and a parent/child phase offset.

Kernel behaviour modelled (see reports for evidence levels):
  * a refill adds quota and caps the budget at quota+burst (burst=0 here),
    so leftovers are banked up to one quota;
  * the parent period starts at phase phi relative to the child period.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'data', 'processed')


def sim(phi, pq=50, pp=100, cq=25, cp=50, bank=True, warmup=2000, measure=2000):
    P = C = 0
    ev = []
    for t in range(-warmup, measure):
        if (t - phi) % pp == 0:
            P = min(P + pq, pq * 2) if bank else pq
        if t % cp == 0:
            C = min(C + cq, cq * 2) if bank else cq
        if P > 0 and C > 0:
            P -= 1; C -= 1; ev.append(True)
        else:
            ev.append(False)
    stalls, cur = [], 0
    for x in ev[warmup:]:
        if not x:
            cur += 1
        elif cur:
            stalls.append(cur); cur = 0
    if cur:
        stalls.append(cur)
    return stalls


def main():
    rows = []
    for phi in range(0, 100):
        s = sim(phi)
        if not s:
            continue
        pair = sorted(s[:4], reverse=True)
        rows.append({'phi_ms': phi, 'max_stall_ms': max(s), 'min_stall_ms': min(s),
                     'mean_stall_ms': round(sum(s) / len(s), 2),
                     'long_ms': pair[0] if pair else '', 'short_ms': pair[-1] if pair else ''})
    with open(os.path.join(OUT, 'model2_phase.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print('wrote model2_phase.csv for phi=0..99')


if __name__ == '__main__':
    main()
