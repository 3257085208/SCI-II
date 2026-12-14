#!/usr/bin/env python3
"""analyze3.py -- per-run and per-second analysis for round 3 (dominant throttle layer).

Regime is defined from throttled *time* (usec), not from event counts: the parent
throttles briefly every period even in the 25/25 pattern, so counts alone mislead.
Parent and child throttled_usec are never added into a single stall time; the share
is only an attribution of counter time.
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from patterns import load, stalls_of, quant  # noqa: E402

ROOT = os.path.dirname(HERE)


def share_layer(pu, cu):
    if pu <= 0 and cu <= 0:
        return 'none'
    if cu <= 0:
        return 'parent'
    if pu <= 0:
        return 'child'
    s = pu / (pu + cu)
    if s >= 0.8:
        return 'parent'
    if s <= 0.2:
        return 'child'
    return 'balanced'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--runs-out', required=True)
    ap.add_argument('--sec-out', required=True)
    args = ap.parse_args()
    run_rows, sec_rows = [], []
    for rid in sorted(os.listdir(args.raw)):
        rd = os.path.join(args.raw, rid)
        mp = os.path.join(rd, 'run.json')
        if not os.path.exists(mp):
            continue
        meta = json.load(open(mp))
        spec = meta['spec']
        base = {'run_id': rid, 'period': os.path.basename(args.raw), 'block': spec.get('block'),
                'pos': spec.get('pos'), 'case': spec.get('case'), 'status': meta.get('status')}
        if meta.get('status') != 'ok':
            run_rows.append(base)
            continue
        m, tr, tc, mk = load(rd)
        wall = (tr[-1] - tr[0]) / 1e6
        util_meas = (tc[-1] - tc[0]) / (tr[-1] - tr[0]) if len(tr) > 1 else 0.0
        iters = int(m.get('samples', 0)) * int(m.get('iters_per_sample', 65536))
        thr = iters / (wall / 1000.0) if wall > 0 else 0.0
        ev = stalls_of(tr, tc)
        d = [e['dur'] for e in ev]
        warm = spec.get('warmup_ms', 3000)
        secs = spec.get('measure_ms', 10000) / 1000.0
        meas = [e['dur'] for e in ev if e['start'] >= warm]
        st = [l.split('\t') for l in open(os.path.join(rd, 'statmon.tsv')).read().strip().split('\n')[1:] if l.strip()]
        T = [int(r[0]) / 1e9 for r in st]
        PT = [int(r[4]) for r in st]; PU = [int(r[5]) for r in st]
        CT = [int(r[7]) for r in st]; CU = [int(r[8]) for r in st]
        secs_list = []
        for s in range(int(T[-1]) + 1):
            idx = [i for i in range(len(T)) if s <= T[i] < s + 1]
            if len(idx) < 2:
                continue
            i0, i1 = idx[0], idx[-1]
            dp = PT[i1] - PT[i0]; dc = CT[i1] - CT[i0]
            dpu = PU[i1] - PU[i0]; dcu = CU[i1] - CU[i0]
            nst = sum(1 for e in ev if s <= e['start'] / 1000.0 < s + 1)
            nst35 = sum(1 for e in ev if s <= e['start'] / 1000.0 < s + 1 and e['dur'] > 35)
            phase = 'warmup' if s < warm / 1000.0 else 'measure'
            sec_rows.append({'run_id': rid, 'period': os.path.basename(args.raw), 'case': spec.get('case'), 'block': spec.get('block'),
                             'second': s, 'phase': phase, 'p_thr': dp, 'c_thr': dc,
                             'p_thr_ms': round(dpu / 1000.0, 2), 'c_thr_ms': round(dcu / 1000.0, 2),
                             'stalls': nst, 'stalls35': nst35, 'layer': share_layer(dpu, dcu)})
            secs_list.append((s, dp, dc, dpu, dcu))
        ms_ = [x for x in secs_list if x[0] >= warm / 1000.0]
        wm_ = [x for x in secs_list if x[0] < warm / 1000.0]
        mp_ = sum(x[1] for x in ms_); mc_ = sum(x[2] for x in ms_)
        mpu = sum(x[3] for x in ms_); mcu = sum(x[4] for x in ms_)
        wpu = sum(x[3] for x in wm_); wcu = sum(x[4] for x in wm_)
        last3 = [x for x in ms_ if x[0] >= warm / 1000.0 + secs - 3]
        l3p = sum(x[1] for x in last3); l3c = sum(x[2] for x in last3)
        l3pu = sum(x[3] for x in last3); l3cu = sum(x[4] for x in last3)
        n35 = sum(1 for x in meas if x > 35)
        sec_35 = [sum(1 for e in ev if s <= e['start'] / 1000.0 < s + 1 and e['dur'] > 35) for s in range(int(T[-1]) + 1) if s >= warm / 1000.0]
        run_rows.append(dict(base, **{
            'parent_max': spec.get('parent_max'), 'child_max': spec.get('child_max'),
            'n': len(d), 'n_meas': len(meas), 'max_ms': round(max(d), 2) if d else 0,
            'max_meas_ms': round(max(meas), 2) if meas else 0,
            'p10': round(quant(d, 0.1), 2) if d else 0, 'p50': round(quant(d, 0.5), 2) if d else 0,
            'p90': round(quant(d, 0.9), 2) if d else 0,
            'n30': sum(1 for x in meas if x > 30), 'n35': n35,
            'n40': sum(1 for x in meas if x > 40), 'n45': sum(1 for x in meas if x > 45),
            'rate35': round(n35 / secs, 3), 'max_sec35': max([x for x in sec_35] or [0]),
            'util': round(util_meas, 5), 'iters_per_s': round(thr, 1),
            'ns_per_iter': m.get('ns_per_iter', ''),
            'wall_ms': round(wall, 1), 'first_ms': round(ev[0]['start'], 1) if ev else '',
            'p_thr': mp_, 'c_thr': mc_, 'p_thr_ms': round(mpu / 1000.0, 1), 'c_thr_ms': round(mcu / 1000.0, 1),
            'p_share': round(mpu / (mpu + mcu), 3) if (mpu + mcu) > 0 else '',
            'layer': share_layer(mpu, mcu), 'layer_last3': share_layer(l3pu, l3cu),
            'p_thr_last3': l3p, 'c_thr_last3': l3c, 'c_thr_rate_last3': round(l3c / 3.0, 2),
            'warm_p_share': round(wpu / (wpu + wcu), 3) if (wpu + wcu) > 0 else '',
            'warm_layer_last1': share_layer(wm_[-1][3], wm_[-1][4]) if wm_ else '',
            'warm_c_thr_rate': round(wm_[-1][2], 2) if wm_ else '',
            'p_thr_all': meta['parent_stat']['after']['nr_throttled'] - meta['parent_stat']['before']['nr_throttled'],
            'c_thr_all': meta['child_stat']['after']['nr_throttled'] - meta['child_stat']['before']['nr_throttled'],
            'burst_parent': meta['effective'].get('parent_burst'), 'burst_child': meta['effective'].get('child_burst'),
            'affinity': (meta.get('affinity') or '').strip(),
        }))
    with open(args.runs_out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(run_rows[0].keys()))
        w.writeheader(); w.writerows(run_rows)
    with open(args.sec_out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sec_rows[0].keys()))
        w.writeheader(); w.writerows(sec_rows)
    print('runs', len(run_rows), 'seconds', len(sec_rows))


if __name__ == '__main__':
    main()