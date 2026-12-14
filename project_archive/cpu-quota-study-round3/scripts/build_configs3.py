#!/usr/bin/env python3
"""build_configs3.py -- round-3 plans: 15 blocks x 4 configs per period."""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, '..', 'configs')
P = '50000 100000'
CONFIGS = {
    'A_50': {'parent_max': P, 'child_max': '25000 50000'},
    'B_51': {'parent_max': P, 'child_max': '25500 50000'},
    'C_parent_only': {'parent_max': P, 'child_max': 'max 100000'},
    'D_child_only': {'parent_max': 'max 100000', 'child_max': '25000 50000'},
}


def build(period, seed):
    rnd = random.Random(seed)
    runs = []
    for b in range(15):
        order = list(CONFIGS); rnd.shuffle(order)
        for pos, case in enumerate(order):
            spec = {'case': case, 'block': b, 'pos': pos, 'warmup_ms': 3000, 'measure_ms': 10000}
            spec.update(CONFIGS[case])
            runs.append(spec)
    plan = {'period': period, 'seed': seed, 'monitor_cpu': 1, 'runs': runs}
    path = os.path.join(CFG, 'phase2_%s.json' % period.lower())
    json.dump(plan, open(path, 'w'), indent=1)
    print('wrote', path, len(runs), 'runs')


if __name__ == '__main__':
    build('P1', 3001)
    build('P2', 3002)
