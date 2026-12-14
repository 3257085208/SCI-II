#!/usr/bin/env python3
"""analyze.py -- turn raw run directories into metrics / per-second CSVs."""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cqstudy import run_row, per_second  # noqa: E402


def run_dirs(raw):
    out = []
    for d in sorted(os.listdir(raw)):
        rd = os.path.join(raw, d)
        if os.path.isdir(rd) and os.path.exists(os.path.join(rd, "load.meta")):
            out.append(rd)
    return out


def main():
    if len(sys.argv) < 3:
        print("usage: analyze.py RAW_DIR OUT_PREFIX", file=sys.stderr)
        return 2
    raw, prefix = sys.argv[1], sys.argv[2]
    rows, series = [], []
    for rd in run_dirs(raw):
        try:
            rows.append(run_row(rd))
            for s in per_second(rd):
                s["run_id"] = os.path.basename(rd)
                series.append(s)
        except Exception as e:  # keep going, report the bad run
            print("ERROR %s: %r" % (rd, e), file=sys.stderr)
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)
    if rows:
        keys = list(rows[0].keys())
        with open(prefix + "_metrics.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in keys})
    if series:
        with open(prefix + "_series.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(series[0].keys()))
            w.writeheader()
            w.writerows(series)
    print("runs=%d series_rows=%d -> %s_metrics.csv" % (len(rows), len(series), prefix))
    return 0


if __name__ == "__main__":
    sys.exit(main())
