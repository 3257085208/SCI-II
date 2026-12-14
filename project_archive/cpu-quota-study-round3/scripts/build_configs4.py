#!/usr/bin/env python3
"""build_configs4.py -- conditional Phase 4 plans: quota sweep and period sweep."""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, '..', 'configs')
P = '50000 100000'
QUOTAS = {
    'Q50': '25000 50000',
    'Q50p5': '25250 50000',
    'Q51': '25500 50000',
    'Q52': '26000 50000',
    'Q55': '27500 50000',
}
PERIODS = {
    'T49p9': ('24950 49900', 49900),
    'T50': ('25000 50000', 50000),
    'T50p1': ('25050 50100', 50100),
}


def quotas():
    rnd = random.Random(4001)
    runs = []
    for b in range(20):
        order = list(QUOTAS); rnd.shuffle(order)
        for pos, case in enumerate(order):
            runs.append({'case': case, 'block': b, 'pos': pos, 'warmup_ms': 3000, 'measure_ms': 10000,
                         'parent_max': P, 'child_max': QUOTAS[case]})
    json.dump({'period': 'P4Q', 'seed': 4001, 'monitor_cpu': 1, 'runs': runs},
              open(os.path.join(CFG, 'phase4_quotas.json'), 'w'), indent=1)
    print('phase4_quotas', len(runs))


def periods():
    rnd = random.Random(4002)
    runs = []
    for rep in range(1):
        order = list(PERIODS); rnd.shuffle(order)
        for pos, case in enumerate(order):
            child_max, _ = PERIODS[case]
            runs.append({'case': case, 'block': rep, 'pos': pos, 'warmup_ms': 3000, 'measure_ms': 120000,
                         'parent_max': P, 'child_max': child_max})
    json.dump({'period': 'P4T', 'seed': 4002, 'monitor_cpu': 1, 'runs': runs},
              open(os.path.join(CFG, 'phase4_periods.json'), 'w'), indent=1)
    print('phase4_periods', len(runs))


if __name__ == '__main__':
    quotas()
    periods()
