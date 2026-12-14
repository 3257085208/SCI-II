#!/usr/bin/env python3
"""reanalyze_round4.py -- independent re-analysis of the round-4 raw data.

Reads load.bin / warm.bin / statmon.tsv / run.json directly (no processed CSV),
recomputes off-CPU intervals, the true label, and the phase from nr_periods events
with a fresh implementation of the frozen rule, plus a bootstrap uncertainty.
"""
import csv
import json
import math
import os
import random
import sys

R5 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(R5, 'data/historical/raw4/data/raw')
OUT = os.path.join(R5, 'data/historical/round4_reanalysis.csv')
PRED = os.path.join(R5, 'data/historical/raw4/predictions/predictions.jsonl')

STALL_MS = 35.0
HIGH_RATE = 6.0
W0, W1 = 500.0, 2800.0
PERIOD = 50.0


def read_bin(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, 'rb') as f:
        b = f.read()
    for i in range(len(b) // 16):
        out.append((int.from_bytes(b[16*i:16*i+8], 'little'), int.from_bytes(b[16*i+8:16*i+16], 'little')))
    return out


def intervals(samples):
    return [((samples[i][0]-samples[i-1][0]) - (samples[i][1]-samples[i-1][1])) / 1e6 for i in range(1, len(samples))]


def circ(times, period=PERIOD):
    if not times:
        return None, 0.0
    tw = 2*math.pi
    s = sum(math.sin(tw*t/period) for t in times)
    c = sum(math.cos(tw*t/period) for t in times)
    r = math.hypot(s, c)/len(times)
    a = math.atan2(s, c)
    if a < 0: a += tw
    return a*period/tw, r


def phase_events(samples):
    pe, ce = [], []
    prev = None
    for s in samples:
        tb, tp, tc = s['tb'], s['tp'], s['tc']
        if prev is not None:
            if s['p'] - prev['p'] == 1:
                t = (prev['tb'] + tp) / 2.0
                half = (tp - prev['tb']) / 2.0
                if W0 <= t/1e6 <= W1: pe.append((t/1e6, half/1e6))
            if s['c'] - prev['c'] == 1:
                t = (prev['tp'] + tc) / 2.0
                half = (tc - prev['tp']) / 2.0
                if W0 <= t/1e6 <= W1: ce.append((t/1e6, half/1e6))
        prev = s
    return pe, ce


def bootstrap_delta(pe, ce, n=300, seed=5):
    if not pe or not ce:
        return None, None, 0.0, 0.0
    rnd = random.Random(seed)
    ds = []
    for _ in range(n):
        pt = [t + rnd.uniform(-h, h) for t, h in pe]
        ct = [t + rnd.uniform(-h, h) for t, h in ce]
        pp, _ = circ(pt); cp, _ = circ(ct)
        ds.append((pp - cp) % PERIOD)
    ds.sort()
    mid = ds[len(ds)//2]
    sd = (ds[int(0.84*len(ds))] - ds[int(0.16*len(ds))]) / 2.0
    return mid, sd, min(ds), max(ds)


def main():
    preds = {}
    if os.path.exists(PRED):
        for line in open(PRED):
            line = line.strip()
            if line:
                r = json.loads(line); preds[r['run_id']] = r
    rows = []
    for batch in ('p1', 'p2', 'p3'):
        d = os.path.join(RAW, batch)
        if not os.path.isdir(d): continue
        for rid in sorted(os.listdir(d)):
            rd = os.path.join(d, rid)
            rp = os.path.join(rd, 'run.json')
            if not os.path.exists(rp): continue
            meta = json.load(open(rp))
            if meta.get('status') != 'ok': continue
            spec = meta['spec']
            meas = read_bin(os.path.join(rd, 'load.bin'))
            warm = read_bin(os.path.join(rd, 'warm.bin'))
            if len(meas) < 100: continue
            iv = intervals(meas); wiv = intervals(warm)
            dur = (meas[-1][0] - meas[0][0]) / 1e9
            cpu = (meas[-1][1] - meas[0][1]) / 1e9
            n35 = sum(1 for x in iv if x > STALL_MS)
            rate35 = n35 / dur
            y = 1 if rate35 >= HIGH_RATE else 0
            # statmon -> phase
            st = [l.split('\t') for l in open(os.path.join(rd, 'statmon.tsv')).read().strip().split('\n')[1:] if l.strip()]
            samples = [{'tb': int(r[0]), 'tp': int(r[1]), 'tc': int(r[2]), 'p': int(r[3]), 'c': int(r[6])} for r in st]
            pe, ce = phase_events(samples)
            pp, rp_ = circ([t for t, h in pe]); cp, rc_ = circ([t for t, h in ce])
            delta = ((pp - cp) % PERIOD) if (pp is not None and cp is not None) else None
            bmid, bsd, blo, bhi = bootstrap_delta(pe, ce)
            rec = preds.get(rid, {})
            rows.append({'run_id': rid, 'batch': batch, 'period': spec.get('period'), 'case': spec.get('case'),
                         'parent_max': spec.get('parent_max'), 'child_max': spec.get('child_max'),
                         'samples': len(meas), 'duration_s': round(dur, 4), 'util': round(cpu/dur, 5),
                         'n35': n35, 'rate35': round(rate35, 4), 'y': y,
                         'max_ms': round(max(iv), 3), 'mean_ms': round(sum(iv)/len(iv), 3),
                         'n_events_p': len(pe), 'n_events_c': len(ce),
                         'phase_p': round(pp, 4) if pp is not None else '',
                         'phase_c': round(cp, 4) if cp is not None else '',
                         'delta_phase': round(delta, 4) if delta is not None else '',
                         'delta_boot_med': round(bmid, 4) if bmid is not None else '',
                         'delta_boot_sd': round(bsd, 4) if bsd is not None else '',
                         'R_p': round(rp_, 4), 'R_c': round(rc_, 4),
                         'pred_delta': rec.get('delta_phase_ms'), 'pred': rec.get('prediction'),
                         'pred_lead_ms': (meta.get('prediction_lead_ns') or 0)/1e6,
                         'warm_max_ms': round(max(wiv), 3) if wiv else 0,
                         'steal': (meta['proc_stat']['after']['steal'] - meta['proc_stat']['before']['steal']) if meta.get('proc_stat') else '',
                         'migrations': meta.get('nr_migrations')})
    with open(OUT, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print('runs', len(rows), '->', OUT)
    diff = [abs(float(r['delta_phase']) - float(r['pred_delta'])) for r in rows if r['delta_phase'] != '' and r['pred_delta'] is not None]
    if diff:
        print('delta vs recorded: max %.4f mean %.4f ms' % (max(diff), sum(diff)/len(diff)))
    print('phase coverage', sum(1 for r in rows if r['delta_phase'] != ''), '/', len(rows))


if __name__ == '__main__':
    main()
