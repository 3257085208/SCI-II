#!/usr/bin/env python3
"""make_raw_packages3.py -- split round-3 raw data into independent ZIPs (<=25 MB each)."""
import hashlib
import os
import zipfile

ROOT = '/root/cpu-quota-study-round3'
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


batches = ['data/raw/p2_p1', 'data/raw/p2_p2', 'data/raw/p4_quotas', 'data/raw/p4_periods']
for batch in batches:
    if not os.path.isdir(batch):
        continue
    tag = os.path.basename(batch)
    runs = sorted(d for d in os.listdir(batch) if os.path.isdir(os.path.join(batch, d)))
    part = 1
    i = 0
    while i < len(runs):
        name = 'raw_%s_part%02d.zip' % (tag, part)
        out = os.path.join(D, name)
        cur = 0
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for extra in ('plan_executed.json', 'summary.json', 'controller.log'):
                path = os.path.join(batch, extra)
                if i == 0 and os.path.exists(path):
                    z.write(path, path)
            while i < len(runs):
                path = os.path.join(batch, runs[i])
                sz = dir_size(path)
                if cur + sz > MAX_UNCOMPRESSED and cur > 0:
                    break
                add_tree(z, path)
                cur += sz
                i += 1
        mb = os.path.getsize(out) / 1048576
        print('%-28s %7.1f MB  %6.1f MB raw' % (name, mb, cur / 1048576))
        part += 1

for fixed in ('data/raw/motivating', 'traces3'):
    if not os.path.isdir(fixed):
        continue
    name = 'raw_%s.zip' % os.path.basename(fixed)
    out = os.path.join(D, name)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        add_tree(z, fixed)
    print('%-28s %7.1f MB' % (name, os.path.getsize(out) / 1048576))

with open('data/MANIFEST.csv', 'w') as f:
    f.write('path,bytes,sha256\n')
    for base in ('data/raw', 'traces3'):
        for b, _, fs in os.walk(base):
            for name in sorted(fs):
                path = os.path.join(b, name)
                hh = hashlib.sha256()
                with open(path, 'rb') as fh:
                    for chunk in iter(lambda: fh.read(1 << 20), b''):
                        hh.update(chunk)
                f.write('%s,%d,%s\n' % (path, os.path.getsize(path), hh.hexdigest()))
print('manifest rows:', sum(1 for _ in open('data/MANIFEST.csv')) - 1)

sums = os.path.join(D, 'SHA256SUMS.txt')
with open(sums, 'w') as f:
    for name in sorted(os.listdir(D)):
        if not name.endswith('.zip'):
            continue
        hh = hashlib.sha256()
        with open(os.path.join(D, name), 'rb') as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b''):
                hh.update(chunk)
        f.write('%s  %s\n' % (hh.hexdigest(), name))
print('checksums written')
