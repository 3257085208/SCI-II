#!/usr/bin/env python3
"""build_configs2.py -- generate round-2 experiment plans."""
import json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, '..', 'configs')
D = {'parent_max': '50000 100000', 'child_max': '25000 50000'}


def write(name, obj):
    with open(os.path.join(CFG, name), 'w') as f:
        json.dump(obj, f, indent=1); f.write('\n')
    print('wrote', name, len(obj['cases']))


def base(case, strategy='A', warmup=3000, measure=5000, repeat=5, **kw):
    d = {'case': case, 'strategy': strategy, 'parent_max': D['parent_max'],
         'child_max': D['child_max'], 'warmup_ms': warmup, 'idle_ms': 0,
         'measure_ms': measure, 'repeat': repeat}
    d.update(kw); return d


def phase9_sweep():
    cases = []
    for late in range(0, 50, 5):
        cases.append(base('late%02dms' % late, strategy='G', repeat=6, late_ms=late))
    write('phase9_sweep.json', {'name': 'p9_sweep', 'seed': 9001, 'cpu': 0, 'monitor_cpu': 1, 'cases': cases})


def phase10_periods():
    cases = []
    for per in (40, 45, 48, 49, 49.5, 49.9, 50, 50.1, 50.5, 51, 52, 55, 60):
        us = int(round(per * 1000)); q = int(us // 2)
        cases.append(base('cyc%s' % str(per).replace('.', 'p'), strategy='A', repeat=3,
                          child_max='%d %d' % (q, us)))
    write('phase10_periods.json', {'name': 'p10_periods', 'seed': 10001, 'cpu': 0, 'monitor_cpu': 1, 'cases': cases})


def phase10_quotas():
    cases = []
    for pct in (45, 48, 49, 49.5, 50, 50.5, 51, 52, 55):
        q = int(round(50000 * pct / 100.0))
        cases.append(base('child%spct' % str(pct).replace('.', 'p'), repeat=3,
                          child_max='%d 50000' % q))
    for pct in (50, 50.5, 51, 52, 55, 60, 75, 100):
        q = int(round(100000 * pct / 100.0))
        cases.append(base('parent%spct' % str(pct).replace('.', 'p'), repeat=3,
                          parent_max='%d 100000' % q))
    write('phase10_quotas.json', {'name': 'p10_quotas', 'seed': 10002, 'cpu': 0, 'monitor_cpu': 1, 'cases': cases})


def phase10_layers():
    cases = []
    cases.append(base('single_50_100', repeat=5, parent_max='max 100000', child_max='50000 100000'))
    cases.append(base('single_25_50', repeat=5, parent_max='max 100000', child_max='25000 50000'))
    cases.append(base('single_10_20', repeat=5, parent_max='max 100000', child_max='10000 20000'))
    cases.append(base('single_5_10', repeat=5, parent_max='max 100000', child_max='5000 10000'))
    cases.append(base('double_50_100__25_50', repeat=5))
    cases.append(base('double_50_100__10_20', repeat=5, child_max='10000 20000'))
    cases.append(base('double_50_100__5_10', repeat=5, child_max='5000 10000'))
    write('phase10_layers.json', {'name': 'p10_layers', 'seed': 10003, 'cpu': 0, 'monitor_cpu': 1, 'cases': cases})


def phase10_long():
    cases = []
    for sec in (30, 60):
        cases.append(base('long%d' % sec, strategy='D', warmup=3000, measure=sec * 1000, repeat=1, cycles=1))
    write('phase10_long.json', {'name': 'p10_long', 'seed': 10004, 'cpu': 0, 'monitor_cpu': 1, 'cases': cases})


if __name__ == '__main__':
    phase9_sweep()
    phase10_periods()
    phase10_quotas()
    phase10_layers()
    phase10_long()
