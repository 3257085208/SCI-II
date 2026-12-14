#!/usr/bin/env python3
"""merge3.py -- concatenate per-period run/second CSVs into *_all.csv."""
import os
import sys
ROOT = '/root/cpu-quota-study-round3'
def merge(names, out):
    rows = []
    head = None
    for n in names:
        p = os.path.join(ROOT, 'data/processed', n)
        if not os.path.exists(p):
            continue
        lines = [l for l in open(p).read().strip().split('\n') if l]
        if head is None:
            head = lines[0]
        rows += lines[1:]
    with open(os.path.join(ROOT, 'data/processed', out), 'w') as f:
        f.write(head + '\n')
        f.write('\n'.join(rows) + '\n')
    print(out, len(rows))
merge(['runs3_p1.csv', 'runs3_p2.csv'], 'runs3_all.csv')
merge(['persecond3_p1.csv', 'persecond3_p2.csv'], 'persecond3_all.csv')