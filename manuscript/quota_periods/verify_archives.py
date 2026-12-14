"""Verify the original delivery manifest against the checked-out raw archives."""
import csv
import hashlib
from pathlib import Path
from zipfile import ZipFile
from collections import Counter

base = Path(__file__).resolve().parent
with (base/'missing.csv').open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({row['path'] for row in rows}) == 177
stats = Counter()
paths = []
for row in rows:
    path = Path('evidence') / row['path'].replace('_dist/', '/')
    file = base / path
    if hashlib.sha256(file.read_bytes()).hexdigest() != row['sha256']:
        raise ValueError(f'Hash mismatch for {path}')
    with ZipFile(file) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise ValueError(f'CRC failure in {path}')
    stats[row['group']] += 1
    paths.append(f"{row['sha256']}  {path}\n")
print(stats)
(base/'ROUND78_SHA256SUMS.txt').write_text(''.join(paths))
