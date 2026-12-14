#!/usr/bin/env python3
"""freeze.py -- write frozen_config.json and SHA256SUMS_PRE.txt from the current files."""
import hashlib
import json
import os
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
files = ['predictor.py', 'scripts/controller4.py', 'src/cpu_load4.elf',
         'configs/plan_p1.json', 'configs/plan_p2.json', 'configs/plan_p3.json',
         'scripts/build_plan4.py', 'analysis/eval4.py']
cfg = {
    'round': 4,
    'created_wall': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    'rule': {'period_ms': 50.0, 'lo_ms': 10.0, 'hi_ms': 30.0, 'window_ms': [500.0, 2800.0],
             'min_events': 8, 'high_rate35': 6.0, 'stall_ms': 35.0,
             'label': 'HIGH if rate35 >= 6 else LOW',
             'prediction': 'HIGH_STALL if 10 <= delta_phase_ms <= 30 else LOW_STALL'},
    'counts': {'A_50': 50, 'B_51': 100, 'C_50p5': 30, 'D_52': 30, 'E_55': 30, 'F_parent_only': 10, 'G_child_only': 10,
               'total': 260, 'periods': [90, 90, 80]},
    'seeds': {'plan': 5001},
    'baselines': {
        'B1_always_low': 'predict LOW for every run',
        'B2_always_high': 'predict HIGH for every run',
        'B3_quota_ratio': 'HIGH if child_quota/parent_quota > 1 else LOW (unbounded counts as infinite)',
        'B4_warm_parent_dominance': 'HIGH if parent throttled_usec in the last warm-up second >= 1.5 x child throttled_usec, else LOW',
        'B5_warm_long_stall': 'HIGH if any warm-up off-CPU interval > 35 ms, else LOW',
        'B6_warm_child_throttle': 'HIGH if child throttled time per warm-up second < 200 ms, else LOW'},
    'exclusions': ['failed runs', 'predictions written after measurement start', 'UNAVAILABLE predictions'],
    'files': {}
}
for f in files:
    p = os.path.join(ROOT, f)
    if os.path.exists(p):
        cfg['files'][f] = sha(p)
cfg['predictor_sha256'] = cfg['files'].get('predictor.py')
out = os.path.join(ROOT, 'frozen_config.json')
json.dump(cfg, open(out, 'w'), indent=1)
lines = []
for f, h in sorted(cfg['files'].items()):
    lines.append('%s  %s' % (h, f))
lines.append('%s  preregistration.md' % sha(os.path.join(ROOT, 'preregistration.md')));
open(os.path.join(ROOT, 'SHA256SUMS_PRE.txt'), 'w').write('\n'.join(lines) + '\n')
print(json.dumps({'frozen_config_sha256': sha(out), 'files': cfg['files']}, indent=1))
