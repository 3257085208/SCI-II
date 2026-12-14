#!/usr/bin/env python3
"""fill_report.py -- render the results sections of the round-4 report from the JSON outputs."""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data/processed')
m = json.load(open(os.path.join(D, 'metrics4.json')))
x = json.load(open(os.path.join(D, 'metrics_extra.json')))
rows = [r for r in csv.DictReader(open(os.path.join(D, 'runs4.csv'))) if r.get('status') == 'ok']
usable = [r for r in rows if r.get('prediction_status') == 'early' and r.get('pred_bin') not in ('', None)]
b = [r for r in usable if r['case'] == 'B_51']
def f(v, n=3):
    return 'n/a' if v is None else ('%.*f' % (n, v))
prop = m['proposed']['B_51']
w = x['window']
L = []
L.append('## 5. 结果（主实验）')
L.append('')
L.append('### 5.1 数据与覆盖率')
L.append('')
L.append('| 项目 | 数值 |')
L.append('|------|------|')
L.append('| 计划轮数 | 260 |')
L.append('| 成功轮数（status=ok） | %d |' % len(rows))
L.append('| 可用轮数（early + 有相位预测） | %d |' % len(usable))
L.append('| 相位预测覆盖率（A–E） | %s |' % f(m.get('coverage')))
L.append('| 预测提前量最小值 | %s ms |' % f(min(float(r['prediction_lead_ms']) for r in usable), 1))
L.append('')
L.append('### 5.2 主要结果：B 组（51%%，n=%d）' % len(b))
L.append('')
L.append('| 指标 | 数值 |')
L.append('|------|------|')
L.append('| TP / FP / FN / TN | %d / %d / %d / %d |' % (prop['tp'], prop['fp'], prop['fn'], prop['tn']))
L.append('| Accuracy（95%% CI） | %s [%s, %s] |' % (f(prop['accuracy']), f(prop['accuracy_ci'][0]), f(prop['accuracy_ci'][1])))
L.append('| Balanced accuracy | %s |' % f(prop['balanced_accuracy']))
L.append('| Precision / Recall | %s / %s |' % (f(prop['precision']), f(prop['recall'])))
L.append('| Specificity | %s |' % f(prop['specificity']))
L.append('| F1 / MCC | %s / %s |' % (f(prop['f1']), f(prop['mcc'])))
L.append('')
L.append('### 5.3 相位窗口内外的长停顿比例')
L.append('')
L.append('| 分组 | 轮数 | HIGH 轮数 | 比例 |')
L.append('|------|------|-----------|------|')
L.append('| 窗口内 10–30 ms | %d | %d | %s |' % (w['inside_n'], w['inside_high'], f(w['inside_rate'])))
L.append('| 窗口外 | %d | %d | %s |' % (w['outside_n'], w['outside_high'], f(w['outside_rate'])))
L.append('')
rr_txt = '∞（窗口外 HIGH = 0，未校正 RR 无有限区间）' if w['rr'] == float('inf') else f(w['rr'])
L.append('比例差 %s；风险比 %s；Fisher 精确检验 p = %.2e。' % (f(w['diff']), rr_txt, w['fisher_p']))
if w['outside_high'] == 0:
    rr_c = ((w['inside_high'] + 0.5) / (w['inside_n'] + 1)) / ((w['outside_high'] + 0.5) / (w['outside_n'] + 1))
    L.append('')
    L.append('窗口外 0 例 HIGH，未校正风险比无有限置信区间；Haldane–Anscombe 校正（各加 0.5）后 RR ≈ %.0f。' % rr_c)
L.append('')
L.append('（注：此表覆盖 A–E 全部可用轮次；B 组单独的混淆矩阵见 5.2。）')
L.append('')
L.append('### 5.4 分时段（B 组）')
L.append('')
L.append('| 时段 | 轮数 | HIGH 轮数 | 准确率 |')
L.append('|------|------|-----------|--------|')
for k, v in sorted(x['periods_B'].items()):
    L.append('| %s | %d | %d | %s |' % (k, v['n'], v['high'], f(v['accuracy'])))
L.append('')
bad = [r for r in b if int(r['y']) != int(r['pred_bin'])]
L.append('### 5.5 失败案例（B 组，%d 轮）' % len(bad))
L.append('')
L.append('| run | delta (ms) | rate35 | 真实 | 预测 | 父限流(次) | 子限流(次) |')
L.append('|-----|------------|--------|------|------|------------|------------|')
for r in bad:
    L.append('| %s | %s | %s | %s | %s | %s | %s |' % (r['run_id'], f(float(r['delta_phase_ms']), 1) if r['delta_phase_ms'] else 'n/a',
        f(float(r['rate35']), 2), 'HIGH' if int(r['y']) else 'LOW', r['prediction'], r['p_thr'], r['c_thr']))
L.append('')
L.append('### 5.6 判定阈值的敏感性（B 组，仅描述）')
L.append('')
L.append('| 阈值 | 与 35 ms 标签一致的轮次 |')
L.append('|------|--------------------------|')
for k, v in sorted(x['threshold_label_flips_B'].items()):
    L.append('| %s ms | %d/%d（%s） |' % (k, v['agree'], v['n'], f(v['rate'])))
L.append('')
L.append('## 6. 预测基线比较（B 组）')
L.append('')
L.append('| 方法 | Accuracy | Balanced acc. | MCC | TP/FP/FN/TN |')
L.append('|------|----------|---------------|-----|-------------|')
names = [('proposed', '相位规则（10–30 ms）'), ('b1_always_low', 'B1 永远 LOW'), ('b2_always_high', 'B2 永远 HIGH'),
         ('b3_quota_ratio', 'B3 配额比例'), ('b4_parent_dominance', 'B4 预热父级主导'),
         ('b5_warm_stall', 'B5 预热长停顿'), ('b6_child_throttle', 'B6 预热子级限流<200ms/s')]
for k, lab in names:
    v = (m.get(k) or {}).get('B_51')
    if not v:
        continue
    L.append('| %s | %s | %s | %s | %d/%d/%d/%d |' % (lab, f(v['accuracy']), f(v['balanced_accuracy']), f(v['mcc']),
        v['tp'], v['fp'], v['fn'], v['tn']))
L.append('')
L.append('**McNemar（相对相位规则）**')
L.append('')
L.append('| 基线 | 仅相位正确 | 仅基线正确 | p |')
L.append('|------|------------|------------|---|')
for k, lab in names[1:]:
    v = x['mcnemar_B'].get(k)
    if v:
        L.append('| %s | %d | %d | %s |' % (lab, v['proposed_only_correct'], v['baseline_only_correct'], f(v['p'], 4)))
L.append('')
stab_path = os.path.join(D, 'stability.csv')
if os.path.exists(stab_path):
    st = list(csv.DictReader(open(stab_path)))
    L.append('## 8. 稳定性实验（附加，不混入主验证集）')
    L.append('')
    L.append('| 条件 | 轮数 | 相位 delta 范围 (ms) | HIGH 轮数 | 平均 rate35 |')
    L.append('|------|------|----------------------|-----------|-------------|')
    for cond in ('keep_all', 'keep_parent', 'fresh'):
        v = [r for r in st if r['condition'] == cond]
        if not v:
            continue
        ds = [float(r['delta_phase_ms']) for r in v if r.get('delta_phase_ms')]
        rates = [float(r['rate35']) for r in v]
        L.append('| %s | %d | %s | %d | %s |' % (cond, len(v),
                 ('%.1f-%.1f' % (min(ds), max(ds))) if ds else 'n/a',
                 sum(1 for x_ in rates if x_ >= 6.0), '%.2f' % (sum(rates) / len(rates))))
    L.append('')
open(os.path.join(ROOT, 'reports/_results_sections.md'), 'w').write('\n'.join(L) + '\n')
print('wrote reports/_results_sections.md', len(L), 'lines')