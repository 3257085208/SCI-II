#!/usr/bin/env python3
"""build_plan4.py -- 260-run block-randomised plan split into three periods."""
import json
import os
import random
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, '..', 'configs')
P = '50000 100000'
CONFIGS = {
    'A_50': (P, '25000 50000', 50),
    'B_51': (P, '25500 50000', 100),
    'C_50p5': (P, '25250 50000', 30),
    'D_52': (P, '26000 50000', 30),
    'E_55': (P, '27500 50000', 30),
    'F_parent_only': (P, 'max 100000', 10),
    'G_child_only': ('max 100000', '25000 50000', 10),
}
SEED = 5001


def main():
    rnd = random.Random(SEED)
    pool = []
    for case, (pm, cm, n) in CONFIGS.items():
        pool += [{'case': case, 'parent_max': pm, 'child_max': cm} for _ in range(n)]
    rnd.shuffle(pool)
    blocks = [pool[i:i + 10] for i in range(0, len(pool), 10)]
    for b in blocks:
        rnd.shuffle(b)
    periods = {'P1': blocks[0:9], 'P2': blocks[9:18], 'P3': blocks[18:]}
    n = 0
    for name, bl in periods.items():
        runs = []
        for bi, block in enumerate(bl):
            for pos, spec in enumerate(block):
                rec = dict(spec)
                rec.update({'run_id': 'r%03d' % n, 'block': bi, 'pos': pos, 'period': name,
                            'warmup_ms': 3000, 'measure_ms': 10000})
                runs.append(rec); n += 1
        plan = {'period': name, 'seed': SEED, 'monitor_cpu': 1, 'runs': runs}
        path = os.path.join(CFG, 'plan_%s.json' % name.lower())
        json.dump(plan, open(path, 'w'), indent=1)
        print(name, len(runs), 'runs ->', path)
    print('total', n)


if __name__ == '__main__':
    main()
