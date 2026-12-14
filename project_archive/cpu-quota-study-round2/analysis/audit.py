#!/usr/bin/env python3
"""audit.py -- Phase 7 independent re-analysis of round-1 raw samples.

Reads the original binary sample files (16-byte records: t_raw, t_cpu) and
recomputes everything from scratch.  It does NOT trust the round-1 summary
CSV: only run.json metadata (cpu.stat deltas etc.) is reused, and those are
labelled as such.
"""
import array
import csv
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stats import mean, median  # noqa: E402

R1 = '/Users/marknkx/Desktop/论文/cpu-quota-study'
OUT = os.path.join(os.path.dirname(HERE), 'data', 'processed')
os.makedirs(OUT, exist_ok=True)

ANOMALIES = [('phase4_h1', 'r0006'), ('phase4_h1', 'r0012'), ('phase6_verify', 'r0053')]


def load_bin(path):
    a = array.array('Q')
    n = os.path.getsize(path) // 8
    with open(path, 'rb') as f:
        a.fromfile(f, n)
    return a[0::2], a[1::2]


def meta_of(phase, run):
    d = {}
    path = os.path.join(R1, 'data', 'raw', phase, run, 'load.meta')
    for line in open(path):
        line = line.strip()
        if '=' in line:
            k, v = line.split('=', 1)
            d[k] = v
    return d


def run_json(phase, run):
    path = os.path.join(R1, 'data', 'raw', phase, run, 'run.json')
    return json.load(open(path)) if os.path.exists(path) else {}


def fft(a):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        ang = -2 * math.pi / length
        wl = complex(math.cos(ang), math.sin(ang))
        for i in range(0, n, length):
            w = 1 + 0j
            for k in range(i, i + length // 2):
                u = a[k]
                v = a[k + length // 2] * w
                a[k] = u + v
                a[k + length // 2] = u - v
                w *= wl
        length <<= 1
    return a


def spectrum(series, bin_ms=1.0):
    n = 1
    while n < len(series):
        n <<= 1
    a = [complex(x, 0) for x in series] + [0j] * (n - len(series))
    fft(a)
    half = n // 2
    power = [abs(a[i]) ** 2 for i in range(half)]
    freqs = [i / (n * bin_ms / 1000.0) for i in range(half)]  # Hz
    peaks = sorted(range(2, half), key=lambda i: -power[i])[:6]
    return [{'freq_hz': round(freqs[i], 4), 'period_ms': round(1000.0 / freqs[i], 2) if freqs[i] > 0 else None,
             'power_rel': round(power[i] / max(power[2:half] or [1]), 4)} for i in peaks]


def autocorr(series, max_lag=250):
    n = len(series)
    m = mean(series)
    var = sum((x - m) ** 2 for x in series)
    out = []
    if var <= 0:
        return out
    for lag in range(1, max_lag + 1):
        s = 0.0
        for i in range(n - lag):
            s += (series[i] - m) * (series[i + lag] - m)
        out.append((lag, s / var))
    return out


def analyse(phase, run):
    m = meta_of(phase, run)
    rj = run_json(phase, run)
    tr, tc = load_bin(os.path.join(R1, 'data', 'raw', phase, run, 'load.bin'))
    n = len(tr)
    wall = tr[-1] - tr[0]
    cpu = tc[-1] - tc[0]
    iters = int(m['iters_per_sample'])
    stalls = []
    # gap between sample i-1 and i is the interval [tr[i-1], tr[i]]
    for i in range(1, n):
        dw = tr[i] - tr[i - 1]
        dc = tc[i] - tc[i - 1]
        o = dw - dc
        if o > 1_000_000:
            stalls.append({'start_ms': (tr[i - 1] - tr[0]) / 1e6,
                           'end_ms': (tr[i] - tr[0]) / 1e6,
                           'dur_ms': o / 1e6,
                           'gap_ms': dw / 1e6})
    durs = [s['dur_ms'] for s in stalls]
    starts = [s['start_ms'] for s in stalls]
    arrivals = [starts[i] - starts[i - 1] for i in range(1, len(starts))]
    # 1 ms off-CPU occupancy series for periodicity analysis
    nb = int(wall / 1e6) + 1
    series = [0.0] * nb
    for s in stalls:
        a = int(s['start_ms'])
        b = int(s['end_ms'])
        for k in range(max(0, a), min(nb - 1, b) + 1):
            series[k] += 1.0
    ac = autocorr(series, 250)
    peaks = [i for i in range(1, len(ac) - 1) if ac[i][1] > ac[i - 1][1] and ac[i][1] >= ac[i + 1][1] and ac[i][1] > 0.2]
    ac_peaks = [{'lag_ms': ac[i][0], 'acf': round(ac[i][1], 3)} for i in peaks[:8]]
    phase_mod100 = [round(s['start_ms'] % 100.0, 1) for s in stalls]
    phase_mod50 = [round(s['start_ms'] % 50.0, 1) for s in stalls]
    # per-100ms bucket distribution (aligned to the measurement start)
    bucket_off = {}
    for s in stalls:
        b = int(s['start_ms'] // 100)
        bucket_off[b] = bucket_off.get(b, 0.0) + s['dur_ms']
    buckets = [round(bucket_off.get(b, 0.0), 1) for b in range(int(wall / 1e6 / 100) + 1)]
    # drift: slope of stall start phase vs time (least squares, circular-safe on durations)
    drift = None
    if len(durs) > 10:
        xs = list(range(len(durs)))
        mx, my = mean(xs), mean(durs)
        den = sum((x - mx) ** 2 for x in xs)
        drift = sum((xs[i] - mx) * (durs[i] - my) for i in range(len(xs))) / den if den else None
    # relation between long stalls and their neighbours
    pairs = []
    for i, s in enumerate(stalls):
        if s['dur_ms'] > 35:
            pairs.append({'i': i, 'dur': round(s['dur_ms'], 2),
                          'prev': round(stalls[i - 1]['dur_ms'], 2) if i else None,
                          'next': round(stalls[i + 1]['dur_ms'], 2) if i + 1 < len(stalls) else None})
    rec = {'phase': phase, 'run': run, 'case': rj.get('spec', {}).get('case'),
           'idle_ms': float(m.get('idle_ms', 0)), 'warmup_ms': float(m.get('warmup_ms', 0)),
           'samples': n, 'wall_ms': round(wall / 1e6, 1), 'cpu_ms': round(cpu / 1e6, 1),
           'util': round(cpu / wall, 6), 'iter_per_cpu_s': round(n * iters / (cpu / 1e9), 1),
           'n_stalls': len(stalls), 'max_stall_ms': round(max(durs), 3) if durs else 0,
           'mean_stall_ms': round(mean(durs), 3) if durs else 0,
           'median_stall_ms': round(median(durs), 3) if durs else 0,
           'total_off_ms': round(sum(durs), 1),
           'arrival_mean_ms': round(mean(arrivals), 2) if arrivals else None,
           'arrival_median_ms': round(median(arrivals), 2) if arrivals else None,
           'first_stall_ms': round(starts[0], 2) if starts else None,
           'last_stall_end_ms': round(stalls[-1]['end_ms'], 2) if stalls else None,
           'drift_ms_per_stall': round(drift, 4) if drift is not None else None,
           'ac_peaks': ac_peaks, 'spectrum_peaks': spectrum(series),
           'phase_mod100_mean': round(mean(phase_mod100), 2) if phase_mod100 else None,
           'phase_mod100_sd': round((sum((x - mean(phase_mod100)) ** 2 for x in phase_mod100) / len(phase_mod100)) ** 0.5, 2) if phase_mod100 else None,
           'buckets_off_ms': buckets, 'long_stall_pairs': pairs[:12],
           'parent_stat': rj.get('parent_stat'), 'child_stat': rj.get('child_stat'),
           'sys_steal': (rj.get('proc_stat') or {}).get('before', {}).get('steal'),
           'ctxt': ((rj.get('proc_stat') or {}).get('after') or {}).get('ctxt')}
    for t in (5, 10, 20, 25, 30, 35, 40, 45, 50, 55):
        rec['n_gt_%dms' % t] = sum(1 for d in durs if d > t)
    return rec, stalls


def main():
    # pick 12 control runs from good D-config runs, deterministic seed
    good = []
    for phase in ('base_b1', 'phase4_h1', 'phase6_verify'):
        base = os.path.join(R1, 'data', 'raw', phase)
        for run in sorted(os.listdir(base)):
            p = os.path.join(base, run, 'load.meta')
            if not os.path.exists(p):
                continue
            meta = meta_of(phase, run)
            lbl = meta.get('label', '')
            if phase == 'base_b1':
                ok = (lbl == 'D')
            elif phase == 'phase4_h1':
                ok = lbl.startswith('idle')
            else:
                ok = lbl.startswith('D_idle')
            if ok:
                good.append((phase, run))
    rnd = random.Random(20261213)
    controls = rnd.sample(good, 12)
    runs = ANOMALIES + controls
    rows, all_stalls = [], []
    for phase, run in runs:
        rec, stalls = analyse(phase, run)
        rec['is_anomaly'] = (phase, run) in ANOMALIES
        rows.append(rec)
        for s in stalls:
            all_stalls.append({'phase': phase, 'run': run, 'is_anomaly': rec['is_anomaly'],
                               'start_ms': round(s['start_ms'], 3), 'end_ms': round(s['end_ms'], 3),
                               'dur_ms': round(s['dur_ms'], 3), 'gap_ms': round(s['gap_ms'], 3)})
    with open(os.path.join(OUT, 'audit_runs.csv'), 'w', newline='') as f:
        keys = [k for k in rows[0] if k not in ('buckets_off_ms', 'ac_peaks', 'spectrum_peaks', 'long_stall_pairs', 'parent_stat', 'child_stat')]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(OUT, 'audit_stalls.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(all_stalls[0].keys()))
        w.writeheader()
        w.writerows(all_stalls)
    json.dump(rows, open(os.path.join(OUT, 'audit_runs.json'), 'w'), indent=1)
    print('audited %d runs, %d stall events' % (len(rows), len(all_stalls)))
    for r in rows:
        print('%-14s %-5s %-8s max=%6.2f n=%3d ac=%s spec=%s' % (
            r['phase'], r['run'], 'ANOM' if r['is_anomaly'] else 'ctrl', r['max_stall_ms'],
            r['n_stalls'], r['ac_peaks'][:2], r['spectrum_peaks'][:2]))


if __name__ == '__main__':
    main()
