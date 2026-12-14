#!/usr/bin/env python3
# report_stats.py -- consolidated statistics used by the report.
# Reads data/processed/*_metrics.csv + model_results.json, writes
# data/processed/stats_summary.json and reports/statistical_results.md.
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stats import mean, median, bootstrap_ci, perm_test, diff_ci  # noqa: E402

ROOT = os.path.dirname(HERE)
PROC = os.path.join(ROOT, 'data', 'processed')


def load(name):
    path = os.path.join(PROC, name + '_metrics.csv')
    if not os.path.exists(path):
        return []
    return list(csv.DictReader(open(path)))


def fl(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def by_case(rows):
    g = {}
    for r in rows:
        g.setdefault(r['case'], []).append(r)
    return g


def describe(rs):
    v = [x for x in (fl(r['stall_max_ms']) for r in rs) if x is not None]
    lo, hi = bootstrap_ci(v)
    return {'n': len(v),
            'max_stall_mean_ms': round(mean(v), 3),
            'max_stall_ci95': [round(lo, 3), round(hi, 3)],
            'max_stall_min_ms': round(min(v), 3),
            'max_stall_max_ms': round(max(v), 3),
            'max_stall_median_ms': round(median(v), 3),
            'util_mean': round(mean([fl(r['util']) for r in rs if fl(r['util'])]), 6),
            'stalls_per_run': round(mean([fl(r['n_stall']) for r in rs if fl(r['n_stall'])]), 1)}


def main():
    out = {'phases': {}, 'comparisons': {}, 'orbits': {}, 'model': {}}
    phases = {'base_b1': load('base_b1'), 'phase4_h1': load('phase4_h1'),
              'phase5_c1': load('phase5_c1'), 'phase6_probe': load('phase6_probe'),
              'phase6_verify': load('phase6_verify')}
    for name, rows in phases.items():
        if not rows:
            continue
        out['phases'][name] = {c: describe(rs) for c, rs in sorted(by_case(rows).items())}

    ver = by_case(phases.get('phase6_verify', []))
    for a, b in (('D_idle000', 'D_idle025'), ('D_idle000', 'D_idle050')):
        if a in ver and b in ver:
            va = [fl(r['stall_max_ms']) for r in ver[a]]
            vb = [fl(r['stall_max_ms']) for r in ver[b]]
            d, pv = perm_test(va, vb)
            lo, hi = diff_ci(va, vb)
            out['comparisons'][a + ' vs ' + b] = {'diff_mean_ms': round(d, 3),
                                                    'perm_p': round(pv, 4),
                                                    'diff_ci95': [round(lo, 3), round(hi, 3)]}

    all_d = []
    for name in ('base_b1', 'phase4_h1', 'phase6_probe', 'phase6_verify'):
        for r in phases.get(name, []):
            c = r['case']
            if c == 'D' or c.startswith(('idle', 'H', 'w', 'D_idle')):
                all_d.append(r)
    good = [fl(r['stall_max_ms']) for r in all_d if fl(r['stall_max_ms']) <= 30]
    bad = [r for r in all_d if fl(r['stall_max_ms']) > 30]
    sd = (sum((x - mean(good)) ** 2 for x in good) / len(good)) ** 0.5 if good else None
    out['orbits'] = {'n_runs': len(all_d), 'n_long_orbit': len(bad),
                     'long_orbit_fraction': round(len(bad) / len(all_d), 4) if all_d else 0,
                     'common_mean_ms': round(mean(good), 3) if good else None,
                     'common_sd_ms': round(sd, 3) if sd is not None else None,
                     'long_orbit_runs': [{'case': r['case'], 'run': r['run_id'],
                                          'max_stall_ms': fl(r['stall_max_ms'])} for r in bad]}

    mp = os.path.join(PROC, 'model_results.json')
    if os.path.exists(mp):
        m = json.load(open(mp))
        for k in ('stated_params_run_25ms', 'stated_params_idle_25ms',
                  'cold_start_empty_budgets', 'reanchor_child_aligned',
                  'reanchor_child_offset_25'):
            if k in m:
                out['model'][k] = {'max_stall_ms': m[k]['max_stall_ms'],
                                   'utilisation': m[k]['utilisation']}

    json.dump(out, open(os.path.join(PROC, 'stats_summary.json'), 'w'), indent=1)

    L = ['# 统计结果汇总', '', '由 analysis/report_stats.py 从 data/processed/*_metrics.csv 生成。', '']
    L += ['## 各阶段分组统计（最大停顿）', '',
          '| 阶段 | 条件 | n | 均值 ms | 95% CI | 范围 | 使用率 |',
          '|---|---|---|---|---|---|---|']
    for name, cases in out['phases'].items():
        for c, d in cases.items():
            L.append('| %s | %s | %d | %.2f | %.2f-%.2f | %.2f-%.2f | %.4f |'
                     % (name, c, d['n'], d['max_stall_mean_ms'], d['max_stall_ci95'][0],
                        d['max_stall_ci95'][1], d['max_stall_min_ms'],
                        d['max_stall_max_ms'], d['util_mean']))
    L += ['', '## 复核批次对比（置换检验 20000 次）', '',
          '| 对比 | 均值差 ms | 95% CI | p |', '|---|---|---|---|']
    for k, d in out['comparisons'].items():
        L.append('| %s | %.3f | %.2f-%.2f | %.3f |'
                 % (k, d['diff_mean_ms'], d['diff_ci95'][0], d['diff_ci95'][1], d['perm_p']))
    o = out['orbits']
    L += ['', '## 配置 D 的轨道统计', '',
          '- 总轮数：%d' % o['n_runs'],
          '- 长停顿轨道（>30 ms）：%d 轮（%.1f%%）' % (o['n_long_orbit'], 100 * o['long_orbit_fraction']),
          '- 常见轨道：%.2f ± %.2f ms' % (o['common_mean_ms'], o['common_sd_ms']), '']
    if o['long_orbit_runs']:
        L.append('| 轮次 | 条件 | 最大停顿 ms |')
        L.append('|---|---|---|')
        for r in o['long_orbit_runs']:
            L.append('| %s | %s | %.2f |' % (r['run'], r['case'], r['max_stall_ms']))
    L += ['', '## 理论模型重建', '', '| 变体 | 最长停顿 | 使用率 |', '|---|---|---|']
    for k, d in out['model'].items():
        L.append('| %s | %s ms | %.1f%% |' % (k, d['max_stall_ms'], 100 * d['utilisation']))
    open(os.path.join(ROOT, 'reports', 'statistical_results.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote stats_summary.json and reports/statistical_results.md')


if __name__ == '__main__':
    main()
