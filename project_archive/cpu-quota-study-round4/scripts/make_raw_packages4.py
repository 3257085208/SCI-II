#!/usr/bin/env python3
"""make_raw_packages4.py -- split round-4 raw data into independent ZIPs (<=25 MB)."""
import hashlib
import os
import zipfile

ROOT = '/root/cpu-quota-study-round4'
os.chdir(ROOT)
D = 'packages'
os.makedirs(D, exist_ok=True)
MAX_UNCOMPRESSED = 55 * 1024 * 1024


def dir_size(path):
    total = 0
    for b, _, fs in os.walk(path):
        for f in fs:
            total += os.path.getsize(os.path.join(b, f))
    return total


def add_tree(z, path):
    for b, _, fs in os.walk(path):
        for f in sorted(fs):
            full = os.path.join(b, f)
            z.write(full, full)


batches = ['data/raw/p1', 'data/raw/p2', 'data/raw/p3', 'data/raw/stab_keep_all',
           'data/raw/stab_keep_parent', 'data/raw/stab_fresh', 'data/pilot_pre_freeze', 'data/invalid_p1']
for batch in batches:
    if not os.path.isdir(batch):
        continue
    tag = batch.replace('data/', '').replace('/', '_')
    runs = sorted(d for d in os.listdir(batch) if os.path.isdir(os.path.join(batch, d)))
    if not runs:
        continue
    part = 1; i = 0
    while i < len(runs):
        name = 'raw_%s_part%02d.zip' % (tag, part)
        out = os.path.join(D, name)
        cur = 0
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            while i < len(runs):
                path = os.path.join(batch, runs[i])
                sz = dir_size(path)
                if cur + sz > MAX_UNCOMPRESSED and cur > 0:
                    break
                add_tree(z, path)
                cur += sz; i += 1
        print('%-34s %7.1f MB  %6.1f MB raw' % (name, os.path.getsize(out) / 1048576, cur / 1048576))
        part += 1

for extra in ('predictions',):
    if os.path.isdir(extra):
        name = 'raw_%s.zip' % extra
        with zipfile.ZipFile(os.path.join(D, name), 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            add_tree(z, extra)
        print('%-34s %7.1f MB' % (name, os.path.getsize(os.path.join(D, name)) / 1048576))

with open('data/MANIFEST.csv', 'w') as f:
    f.write('path,bytes,sha256\n')
    for base in ('data/raw', 'data/pilot_pre_freeze', 'data/invalid_p1', 'predictions'):
        for b, _, fs in os.walk(base):
            for name in sorted(fs):
                path = os.path.join(b, name)
                hh = hashlib.sha256()
                with open(path, 'rb') as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b''):
                        hh.update(chunk)
                f.write('%s,%d,%s\n' % (path, os.path.getsize(path), hh.hexdigest()))
print('manifest rows:', sum(1 for _ in open('data/MANIFEST.csv')) - 1)
with open(os.path.join(D, 'SHA256SUMS.txt'), 'w') as f:
    for name in sorted(os.listdir(D)):
        if name.endswith('.zip'):
            hh = hashlib.sha256()
            with open(os.path.join(D, name), 'rb') as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b''):
                    hh.update(chunk)
            f.write('%s  %s\n' % (hh.hexdigest(), name))
print('checksums written')
