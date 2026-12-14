#!/usr/bin/env python3
"""extra4.py -- additional statistics for round 4 (window table, RR, Fisher, McNemar, periods).

Reads data/processed/runs4.csv produced by the frozen eval4.py; does not re-define the rule.
"""
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fisher(a, b, c, d):
    from math import comb
    n = a + b + c + d
    r1, r2, c1 = a + b, c + d, a + c
    def pr(x):
        return comb(r1, x) * comb(r2, c1 - x) / comb(n, c1)
    p0 = pr(a)
    lo, hi = max(0, c1 - r2), min(r1, c1)
    return sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 + 1e-12)


def mcnemar(b, c):
    from math import comb
    if b + c == 0:
        return 1.0
    k, n = min(b, c), b + c
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, k + 1)) / (2 ** n))


def rr_ci(a, n1, c, n0):
    if n1 == 0 or n0 == 0:
        return (float('nan'), float('nan'))
    if a == 0 or c == 0:
        return (0.0 if a == 0 else float('inf'), float('inf') if a else float('nan'))
    rr = (a / n1) / (c / n0)
    se = math.sqrt(1 / a - 1 / n1 + 1 / c - 1 / n0)
    return (rr * math.exp(-1.96 * se), rr * math.exp(1.96 * se))


def main():
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'data/processed/runs4.csv')))
            if r.get('status') == 'ok' and r.get('prediction_status') == 'early' and r.get('pred_bin') not in ('', None)]
    out = {}
    # window table on all usable runs
    ins = [r for r in rows if r.get('delta_phase_ms') and 10.0 <= float(r['delta_phase_ms']) <= 30.0]
    outs = [r for r in rows if r.get('delta_phase_ms') and not (10.0 <= float(r['delta_phase_ms']) <= 30.0)]
    a = sum(1 for r in ins if int(r['y']) == 1); b = len(ins) - a
    c = sum(1 for r in outs if int(r['y']) == 1); d = len(outs) - c
    rr = (a / len(ins)) / (c / len(outs)) if len(ins) and len(outs) and c else float('inf')
    lo, hi = rr_ci(a, len(ins), c, len(outs))
    out['window'] = {'inside_n': len(ins), 'inside_high': a, 'inside_rate': round(a / len(ins), 4) if ins else None,
                      'outside_n': len(outs), 'outside_high': c, 'outside_rate': round(c / len(outs), 4) if outs else None,
                      'diff': round((a / len(ins) - c / len(outs)), 4) if ins and outs else None,
                      'rr': rr, 'rr_ci': [lo, hi], 'fisher_p': fisher(a, b, c, d)}
    # per-period, B group
    per = {}
    for period in sorted(set(r.get('period') or '' for r in rows)):
        if not period:
            continue
        v = [r for r in rows if r.get('period') == period and r['case'] == 'B_51']
        if not v:
            continue
        acc = sum(1 for r in v if int(r['y']) == int(r['pred_bin'])) / len(v)
        per[period] = {'n': len(v), 'high': sum(1 for r in v if int(r['y']) == 1), 'accuracy': round(acc, 4)}
    out['periods_B'] = per
    # McNemar: proposed vs baselines (B group)
    bgrp = [r for r in rows if r['case'] == 'B_51']
    mc = {}
    for name, col in (('b1_always_low', None), ('b2_always_high', None), ('b3_quota_ratio', 'b3_quota_ratio'),
                      ('b4_parent_dominance', 'b4_parent_dominance'), ('b5_warm_stall', 'b5_warm_stall'),
                      ('b6_child_throttle', 'b6_child_throttle')):
        bb = cc = 0
        for r in bgrp:
            base = (1 if name == 'b2_always_high' else 0) if col is None else int(r[col])
            prop = int(r['pred_bin'])
            y = int(r['y'])
            if prop == y and base != y:
                bb += 1
            if prop != y and base == y:
                cc += 1
        mc[name] = {'proposed_only_correct': bb, 'baseline_only_correct': cc, 'p': round(mcnemar(bb, cc), 5)}
    out['mcnemar_B'] = mc
    # label-threshold sensitivity (B group), purely descriptive
    sens = {}
    for thr in (30.0, 35.0, 40.0, 45.0):
        for r in bgrp:
            cnt = float(r['n35'])
            dur = float(r['duration_s'])
            # recompute counts for the other thresholds from rates is impossible; use stored rates
        sens[str(thr)] = None
    out['thresholds_note'] = 'rate30/rate40/rate45 are stored per run; label flips are reported in the CSV'
    flips = {}
    for thr, key in ((30.0, 'rate30'), (40.0, 'rate40'), (45.0, 'rate45')):
        agree = sum(1 for r in bgrp if ((float(r[key]) >= 6.0) == (int(r['y']) == 1)))
        flips[str(thr)] = {'agree': agree, 'n': len(bgrp), 'rate': round(agree / len(bgrp), 4) if bgrp else None}
    out['threshold_label_flips_B'] = flips
    json.dump(out, open(os.path.join(ROOT, 'data/processed/metrics_extra.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1));


if __name__ == '__main__':
    main()
