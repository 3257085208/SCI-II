#!/usr/bin/env python3
"""make_raw_packages.py -- split round-2 raw data into independent ZIPs (<=25 MB)."""
import hashlib
import os
import zipfile

ROOT = '/root/cpu-quota-study-round2'
os.chdir(ROOT)
D = 'packages'
os.makedirs(D, exist_ok=True)


def ls(prefix, lo=None, hi=None):
    out = []
    for d in sorted(os.listdir(prefix)):
        if not d.startswith('r'):
            continue
        n = int(d[1:])
        if (lo is None or n >= lo) and (hi is None or n <= hi):
            out.append(os.path.join(prefix, d))
    return out


groups = [
    ('raw_phase8_part01.zip', ['data/raw/p8_screen/plan_executed.json', 'data/raw/p8_screen/summary.json',
                              'data/raw/p8_screen/controller.log'] + ls('data/raw/p8_screen', 0, 44)),
    ('raw_phase8_part02.zip', ls('data/raw/p8_screen', 45, 89)),
    ('raw_phase9_part01.zip', ['data/raw/p9_sweep/plan_executed.json', 'data/raw/p9_sweep/summary.json',
                              'data/raw/p9_sweep/controller.log'] + ls('data/raw/p9_sweep', 0, 29)),
    ('raw_phase9_part02.zip', ls('data/raw/p9_sweep', 30, 59)),
    ('raw_phase10_periods.zip', ['data/raw/p10_periods']),
    ('raw_phase10_quotas.zip', ['data/raw/p10_quotas']),
    ('raw_phase10_layers.zip', ['data/raw/p10_layers']),
    ('raw_phase10_long.zip', ['data/raw/p10_long']),
    ('raw_phase11_app.zip', ['data/raw/p11_app', 'data/raw/p11b_app', 'data/raw/smoke1']),
    ('raw_traces.zip', ['traces']),
]


def files_of(path):
    if os.path.isfile(path):
        yield path
        return
    for base, _, fs in os.walk(path):
        for f in sorted(fs):
            yield os.path.join(base, f)


for name, paths in groups:
    out = os.path.join(D, name)
    n = 0
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in paths:
            for f in files_of(path):
                z.write(f, f)
                n += 1
    print('%-30s %7.1f MB  %5d files' % (name, os.path.getsize(out) / 1048576, n))

h = hashlib.sha256()
with open(os.path.join(D, 'SHA256SUMS.txt'), 'w') as f:
    for name, _ in groups:
        path = os.path.join(D, name)
        hh = hashlib.sha256()
        with open(path, 'rb') as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b''):
                hh.update(chunk)
        f.write('%s  %s\n' % (hh.hexdigest(), name))

with open('data/MANIFEST.csv', 'w') as f:
    f.write('path,bytes,sha256\n')
    for base in ('data/raw', 'traces'):
        for b, _, fs in os.walk(base):
            for name in sorted(fs):
                path = os.path.join(b, name)
                hh = hashlib.sha256()
                with open(path, 'rb') as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b''):
                        hh.update(chunk)
                f.write('%s,%d,%s\n' % (path, os.path.getsize(path), hh.hexdigest()))
print('manifest rows:', sum(1 for _ in open('data/MANIFEST.csv')) - 1)
