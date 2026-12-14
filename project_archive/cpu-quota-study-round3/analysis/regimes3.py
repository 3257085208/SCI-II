#!/usr/bin/env python3
"""regimes3.py -- regime taxonomy, transition timing and warm-up prediction for round 3."""
import csv
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def share(pm, cm):
    t = pm + cm
    return pm / t if t > 0 else -1.0


def regime(s):
    if s < 0:
        return 'none'
    if s >= 0.85:
        return 'pure_parent'
    if s >= 0.60:
        return 'parent_leaning'
    if s >= 0.40:
        return 'balanced'
    return 'child_leaning'


def main():
    runs_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data/processed/runs3_all.csv')
    sec_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'data/processed/persecond3_all.csv')
    runs = [r for r in csv.DictReader(open(runs_path)) if r.get('status') == 'ok']
    sec = list(csv.DictReader(open(sec_path)))
    by = {}
    for s in sec:
        by.setdefault((s.get('period', ''), s['run_id']), []).append(s)
    rows = []
    for r in runs:
        v = by.get((r['period'], r['run_id']), [])
        if not v:
            continue
        meas = [x for x in v if x['phase'] == 'measure']
        last3 = meas[-3:] if len(meas) >= 3 else meas
        vals = [share(float(x['p_thr_ms']), float(x['c_thr_ms'])) for x in last3]
        vals = [v for v in vals if v >= 0]
        fin = statistics.mean(vals) if vals else -1.0
        warm = [x for x in v if x['phase'] == 'warmup']
        w_last = warm[-1] if warm else None
        w_share = share(float(w_last['p_thr_ms']), float(w_last['c_thr_ms'])) if w_last else -1
        t_switch = -1
        for x in v:
            s = share(float(x['p_thr_ms']), float(x['c_thr_ms']))
            if s >= 0 and abs(s - fin) <= 0.12:
                t_switch = int(x['second']); break
        stalls_s = statistics.mean([int(x['stalls']) for x in meas]) if meas else 0
        s35 = statistics.mean([int(x.get('stalls35', 0) or 0) for x in meas]) if meas else 0
        rows.append({'run_id': r['run_id'], 'period': r['period'], 'block': r['block'], 'case': r['case'],
                     'final_share': round(fin, 3), 'regime': regime(fin),
                     'warm_share': round(w_share, 3), 'warm_regime': regime(w_share),
                     'switch_sec': t_switch, 'stalls_per_s': round(stalls_s, 1), 'st35_per_s': round(s35, 1),
                     'rate35': float(r['rate35']), 'max_meas_ms': float(r['max_meas_ms']),
                     'p_thr_ms': float(r['p_thr_ms']), 'c_thr_ms': float(r['c_thr_ms']),
                     'p_thr': int(r['p_thr']), 'c_thr': int(r['c_thr'])})
    out = os.path.join(ROOT, 'data/processed/regimes3.csv')
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    summary = {}
    for per in ('P1', 'P2', 'ALL'):
        sub = [r for r in rows if per == 'ALL' or r['period'].lower().endswith(per.lower())]
        if not sub:
            continue
        d = {'n': len(sub), 'regimes': {}, 'by_case': {}, 'switch': {}, 'predict': {}}
        for reg in ('pure_parent', 'parent_leaning', 'balanced', 'child_leaning', 'none'):
            sel = [r for r in sub if r['regime'] == reg]
            if sel:
                d['regimes'][reg] = {'n': len(sel), 'rate35_mean': round(statistics.mean([r['rate35'] for r in sel]), 2),
                                     'max_mean': round(statistics.mean([r['max_meas_ms'] for r in sel]), 1),
                                     'stalls_mean': round(statistics.mean([r['stalls_per_s'] for r in sel]), 1)}
        for c in sorted(set(r['case'] for r in sub)):
            sel = [r for r in sub if r['case'] == c]
            d['by_case'][c] = {'n': len(sel),
                               'rate35_mean': round(statistics.mean([r['rate35'] for r in sel]), 2),
                               'rate35_median': round(statistics.median([r['rate35'] for r in sel]), 2),
                               'max_mean': round(statistics.mean([r['max_meas_ms'] for r in sel]), 1),
                               'regimes': {k: sum(1 for r in sel if r['regime'] == k) for k in ('pure_parent', 'parent_leaning', 'balanced', 'child_leaning')}}
        sw = [r['switch_sec'] for r in sub if r['switch_sec'] >= 0]
        d['switch'] = {'n': len(sw), 'in_warmup': sum(1 for x in sw if x < 3), 'in_measure': sum(1 for x in sw if x >= 3),
                       'never': len(sub) - len(sw)}
        # warm-up prediction: warm_regime >= parent_leaning  vs  severe (rate35 > 3)
        tp = sum(1 for r in sub if r['warm_regime'] in ('pure_parent', 'parent_leaning') and r['rate35'] > 3)
        fp = sum(1 for r in sub if r['warm_regime'] in ('pure_parent', 'parent_leaning') and r['rate35'] <= 3)
        fn = sum(1 for r in sub if r['warm_regime'] not in ('pure_parent', 'parent_leaning') and r['rate35'] > 3)
        tn = sum(1 for r in sub if r['warm_regime'] not in ('pure_parent', 'parent_leaning') and r['rate35'] <= 3)
        d['predict'] = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn,
                        'sensitivity': round(tp / (tp + fn), 3) if (tp + fn) else None,
                        'specificity': round(tn / (tn + fp), 3) if (tn + fp) else None}
        summary[per] = d
    with open(os.path.join(ROOT, 'data/processed/regimes3.json'), 'w') as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1)[:4000])


if __name__ == '__main__':
    main()
