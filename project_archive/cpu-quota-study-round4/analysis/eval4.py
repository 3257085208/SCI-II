#!/usr/bin/env python3
"""eval4.py -- post-hoc evaluation of the frozen round-4 predictions.

The measurement window is the FULL load.bin file (which contains only the 10 s
measurement); no warm-up samples are removed and the duration is the actual span.
"""
import csv
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STALL_MS = 35.0
HIGH_RATE = 6.0


def read_bin(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, 'rb') as f:
        data = f.read()
    n = len(data) // 16
    for i in range(n):
        t_raw = int.from_bytes(data[i*16:i*16+8], 'little')
        t_cpu = int.from_bytes(data[i*16+8:i*16+16], 'little')
        out.append((t_raw, t_cpu))
    return out


def intervals(samples):
    d = []
    for i in range(1, len(samples)):
        w = samples[i][0] - samples[i-1][0]
        c = samples[i][1] - samples[i-1][1]
        d.append((w - c) / 1e6)
    return d


def pct(v, q):
    if not v:
        return 0.0
    s = sorted(v)
    k = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[k]


def quota_ratio(pm, cm):
    def num(x):
        q = x.split()[0]
        return float('inf') if q == 'max' else float(q)
    a, b = num(pm), num(cm)
    if a == float('inf'):
        return float('inf') if b != float('inf') else 1.0
    if b == float('inf'):
        return float('inf')
    return b / a


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    ph = k / n
    d = 1 + z*z/n
    c = (ph + z*z/(2*n)) / d
    h = z * math.sqrt(ph*(1-ph)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))


def fisher(a, b, c, d):
    # two-sided Fisher exact for [[a,b],[c,d]]
    from math import comb
    n = a + b + c + d
    r1, r2, c1 = a + b, c + d, a + c
    def pr(x):
        return comb(r1, x) * comb(r2, c1 - x) / comb(n, c1)
    p0 = pr(a)
    lo = max(0, c1 - r2); hi = min(r1, c1)
    return sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 + 1e-12)


def mcnemar(b, c):
    if b + c == 0:
        return 1.0
    from math import comb
    k = min(b, c); n = b + c
    p = sum(comb(n, i) for i in range(0, k + 1)) / (2 ** n) * 2
    return min(1.0, p)


def metrics(y, pred):
    tp = sum(1 for a, b in zip(y, pred) if a == 1 and b == 1)
    tn = sum(1 for a, b in zip(y, pred) if a == 0 and b == 0)
    fp = sum(1 for a, b in zip(y, pred) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y, pred) if a == 1 and b == 0)
    n = tp + tn + fp + fn
    acc = (tp + tn) / n if n else 0
    sens = tp / (tp + fn) if (tp + fn) else float('nan')
    spec = tn / (tn + fp) if (tn + fp) else float('nan')
    prec = tp / (tp + fp) if (tp + fp) else float('nan')
    f1 = (2 * prec * sens / (prec + sens)) if (prec == prec and sens == sens and (prec + sens)) else float('nan')
    den = math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
    mcc = ((tp*tn - fp*fn) / den) if den else 0.0
    bal = (sens + spec) / 2 if (sens == sens and spec == spec) else float('nan')
    return {'tp': tp, 'tn': tn, 'fp': fp, 'fn': fn, 'n': n, 'accuracy': round(acc, 4),
            'balanced_accuracy': round(bal, 4) if bal == bal else None,
            'precision': round(prec, 4) if prec == prec else None,
            'recall': round(sens, 4) if sens == sens else None,
            'specificity': round(spec, 4) if spec == spec else None,
            'f1': round(f1, 4) if f1 == f1 else None, 'mcc': round(mcc, 4),
            'accuracy_ci': [round(x, 4) for x in wilson(tp + tn, n)]}


def main():
    raw_root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'data/raw')
    pred_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'predictions/predictions.jsonl')
    preds = {}
    if os.path.exists(pred_path):
        for line in open(pred_path):
            line = line.strip()
            if line:
                r = json.loads(line)
                preds[r['run_id']] = r
    rows = []
    for batch in sorted(os.listdir(raw_root)):
        bpath = os.path.join(raw_root, batch)
        if not os.path.isdir(bpath):
            continue
        for rid in sorted(os.listdir(bpath)):
            d = os.path.join(bpath, rid)
            rp = os.path.join(d, 'run.json')
            if not os.path.exists(rp):
                continue
            meta = json.load(open(rp))
            spec = meta.get('spec', {})
            if meta.get('status') != 'ok':
                rows.append({'run_id': rid, 'batch': batch, 'case': spec.get('case'), 'status': 'error'});
                continue
            meas = read_bin(os.path.join(d, 'load.bin'))
            warm = read_bin(os.path.join(d, 'warm.bin'))
            if len(meas) < 100:
                rows.append({'run_id': rid, 'batch': batch, 'case': spec.get('case'), 'status': 'short'});
                continue
            dur = (meas[-1][0] - meas[0][0]) / 1e9
            iv = intervals(meas)
            cpu_s = (meas[-1][1] - meas[0][1]) / 1e9
            wiv = intervals(warm)
            n35 = sum(1 for x in iv if x > STALL_MS)
            rate35 = n35 / dur if dur > 0 else 0.0
            y = 1 if rate35 >= HIGH_RATE else 0
            # warm-up counters (last warm-up second and whole warm-up)
            secs = []
            stp = os.path.join(d, 'statmon.tsv')
            if os.path.exists(stp):
                st = [l.split('\t') for l in open(stp).read().strip().split('\n')[1:] if l.strip()]
                T = [int(r[0]) / 1e9 for r in st]
                PU = [int(r[5]) for r in st]; CU = [int(r[8]) for r in st]
                for s in range(int(T[-1]) + 1):
                    idx = [i for i in range(len(T)) if s <= T[i] < s + 1]
                    if len(idx) < 2:
                        continue
                    secs.append((s, PU[idx[-1]] - PU[idx[0]], CU[idx[-1]] - CU[idx[0]]))
            wsecs = [x for x in secs if x[0] < 3]
            last_w = [x for x in wsecs if x[0] == 2]
            p_last = last_w[0][1] if last_w else 0
            c_last = last_w[0][2] if last_w else 0
            w_child_per_s = (sum(x[2] for x in wsecs) / len(wsecs) / 1000.0) if wsecs else 0.0
            w_parent_per_s = (sum(x[1] for x in wsecs) / len(wsecs) / 1000.0) if wsecs else 0.0
            pr = preds.get(rid, {})
            pred = pr.get('prediction', 'MISSING')
            pred_bin = 1 if pred == 'HIGH_STALL' else (0 if pred == 'LOW_STALL' else None)
            ratio = quota_ratio(spec.get('parent_max', 'max 100000'), spec.get('child_max', 'max 100000'))
            b3 = 1 if ratio > 1 else 0
            b4 = 1 if (c_last > 0 and p_last >= 1.5 * c_last) or (c_last == 0 and p_last > 0) else 0
            b5 = 1 if any(x > STALL_MS for x in wiv) else 0
            b6 = 1 if (wsecs and w_child_per_s < 200.0) else 0
            rows.append({
                'run_id': rid, 'batch': batch, 'period': spec.get('period'), 'block': spec.get('block'),
                'case': spec.get('case'), 'status': 'ok',
                'samples': len(meas), 'warm_samples': len(warm), 'duration_s': round(dur, 4),
                'rate35': round(rate35, 4), 'n35': n35,
                'rate30': round(sum(1 for x in iv if x > 30) / dur, 4),
                'rate40': round(sum(1 for x in iv if x > 40) / dur, 4),
                'rate45': round(sum(1 for x in iv if x > 45) / dur, 4),
                'max_ms': round(max(iv), 3), 'mean_ms': round(statistics.mean(iv), 3),
                'p95_ms': round(pct(iv, 0.95), 3), 'p99_ms': round(pct(iv, 0.99), 3), 'p999_ms': round(pct(iv, 0.999), 3),
                'util': round(cpu_s / dur, 5) if dur > 0 else 0,
                'work': int(meta.get('stdout', '{}') and json.loads(meta.get('stdout', '{}')).get('work', 0)),
                'ns_per_iter': json.loads(meta.get('stdout', '{}')).get('ns_per_iter') if meta.get('stdout') else None,
                'p_thr': (meta['parent_stat']['after']['nr_throttled'] - meta['parent_stat']['before']['nr_throttled']) if meta.get('parent_stat') else None,
                'c_thr': (meta['child_stat']['after']['nr_throttled'] - meta['child_stat']['before']['nr_throttled']) if meta.get('child_stat') else None,
                'p_thr_ms': round((meta['parent_stat']['after']['throttled_usec'] - meta['parent_stat']['before']['throttled_usec']) / 1000.0, 1) if meta.get('parent_stat') else None,
                'c_thr_ms': round((meta['child_stat']['after']['throttled_usec'] - meta['child_stat']['before']['throttled_usec']) / 1000.0, 1) if meta.get('child_stat') else None,
                'steal': (meta['proc_stat']['after']['steal'] - meta['proc_stat']['before']['steal']) if meta.get('proc_stat') else None,
                'ctxt': (meta['proc_stat']['after']['ctxt'] - meta['proc_stat']['before']['ctxt']) if meta.get('proc_stat') else None,
                'migrations': meta.get('nr_migrations'),
                'warm_parent_ms_last': round(p_last / 1000.0, 1), 'warm_child_ms_last': round(c_last / 1000.0, 1),
                'warm_parent_ms_per_s': round(w_parent_per_s, 1), 'warm_child_ms_per_s': round(w_child_per_s, 1),
                'warm_max_ms': round(max(wiv), 2) if wiv else 0, 'warm_n35': sum(1 for x in wiv if x > STALL_MS),
                'delta_phase_ms': pr.get('delta_phase_ms'),
                'parent_phase_ms': pr.get('parent_phase_ms'), 'child_phase_ms': pr.get('child_phase_ms'),
                'concentration_parent': pr.get('concentration_parent'), 'concentration_child': pr.get('concentration_child'),
                'n_events_parent': pr.get('n_events_parent'), 'n_events_child': pr.get('n_events_child'),
                'prediction': pred, 'pred_bin': pred_bin,
                'prediction_mono_ns': pr.get('prediction_mono_ns'),
                'prediction_lead_ms': round((meta.get('prediction_lead_ns') or 0) / 1e6, 1),
                'prediction_status': meta.get('prediction_status'),
                'b3_quota_ratio': b3, 'b4_parent_dominance': b4, 'b5_warm_stall': b5, 'b6_child_throttle': b6,
                'ratio': round(ratio, 3) if ratio != float('inf') else 'inf',
                'y': y,
            })
    out = os.path.join(ROOT, 'data/processed/runs4.csv')
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    ok = [r for r in rows if r.get('status') == 'ok']
    usable = [r for r in ok if r.get('pred_bin') is not None and r.get('prediction_status') == 'early']
    res = {'n_total': len(rows), 'n_ok': len(ok), 'n_usable': len(usable),
           'coverage': round(len(usable) / len(ok), 4) if ok else 0}
    methods = {'proposed': 'pred_bin', 'b1_always_low': None, 'b2_always_high': None,
               'b3_quota_ratio': 'b3_quota_ratio', 'b4_parent_dominance': 'b4_parent_dominance',
               'b5_warm_stall': 'b5_warm_stall', 'b6_child_throttle': 'b6_child_throttle'}
    for name, col in methods.items():
        sub = [r for r in usable if r.get('case') in ('A_50', 'B_51', 'C_50p5', 'D_52', 'E_55', 'F_parent_only', 'G_child_only')]
        y = [r['y'] for r in sub]
        if col is None:
            pred = [0 if name == 'b1_always_low' else 1 for _ in sub]
        else:
            pred = [r[col] for r in sub]
        allm = metrics(y, pred)
        bsub = [(r['y'], r[col] if col else (0 if name == 'b1_always_low' else 1)) for r in sub if r.get('case') == 'B_51']
        by = [a for a, _ in bsub]; bp = [b for _, b in bsub]
        res[name] = {'all': allm, 'B_51': metrics(by, bp) if bsub else None}
    json.dump(res, open(os.path.join(ROOT, 'data/processed/metrics4.json'), 'w'), indent=1)
    print(json.dumps({k: (v['B_51'] if isinstance(v, dict) and 'B_51' in v else v) for k, v in res.items()}, indent=1)[:3000])


if __name__ == '__main__':
    main()
