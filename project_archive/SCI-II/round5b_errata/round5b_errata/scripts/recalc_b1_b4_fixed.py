#!/usr/bin/env python3
"""recalc_b1_b4_fixed.py -- corrected B1 CI table, fixed B4 CSV fields, findings CSVs."""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from errata_stats import cp_ci
R5 = '/Users/marknkx/Desktop/论文/SCI-II/round5b'
OUT = '/Users/marknkx/Desktop/论文/SCI-II/round5b_errata/data'
os.makedirs(OUT, exist_ok=True)

# --- B1 bins with true 95% CI
import importlib.util
spec = importlib.util.spec_from_file_location('m5', os.path.join(R5,'analysis','metrics5b.py'))
m5 = importlib.util.module_from_spec(spec); spec.loader.exec_module(m5)
runs = m5.collect(os.path.join(R5,'data/raw/b1'))
BINS = [('S1',8,10),('S2',10,12),('S3',20,23),('S4',23,25),('S5',25,25.5),('S6',25.5,26),
        ('S7',26,27),('S8',27,28),('S9',28,28.5),('S10',28.5,29),('S11',29,30),('S12',30,32)]
b1=[]
for name,lo,hi in BINS:
    sel=[r for r in runs if r['phase'] is not None and lo<=r['phase']<hi]
    n=len(sel); k=sum(1 for r in sel if r['rate35']>=6)
    lo95,hi95 = cp_ci(k,n)
    b1.append({'bin':name,'lo':lo,'hi':hi,'n':n,'high':k,
               'cp95_lo':round(lo95,3),'cp95_hi':round(hi95,3),
               'rate35_mean':round(sum(r['rate35'] for r in sel)/n,3) if n else '',
               'max_ms':round(max(r['max_ms'] for r in sel),2) if n else ''})
with open(os.path.join(OUT,'b1_bins_cp95.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(b1[0].keys())); w.writeheader(); w.writerows(b1)
print('B1 bins (true 95% CP):')
for r in b1:
    print(' %-4s n=%d k=%d CI=[%.3f,%.3f]' % (r['bin'],r['n'],r['high'],r['cp95_lo'],r['cp95_hi']))

# --- B4 fixed CSV: preseed p_holm and child_max
by=list(csv.DictReader(open(os.path.join(R5,'data/processed/b4_by_case.csv'))))
pa=list(csv.DictReader(open(os.path.join(R5,'data/processed/b4_paired.csv'))))
child={'T0':'25500 50000','T1':'25000 50000','T2':'51000 100000','T3':'12750 25000','T4':'10200 20000','T5':'5100 10000','T6':'2550 5000','T7':'max 100000'}
for r in by: r['child_max']=child.get(r['case'],'')
with open(os.path.join(OUT,'b4_by_case_fixed.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(by[0].keys())); w.writeheader(); w.writerows(by)
fields=['case','n_blocks','d_rate35','d_rate35_lo','d_rate35_hi','p_perm','p_holm','ratio_work','d_rate45']
for r in pa:
    r.setdefault('p_holm','')
with open(os.path.join(OUT,'b4_paired_fixed.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(pa)
print('B4 fixed csv written, p_holm present:', all('p_holm' in r for r in pa))

# --- findings from errata_check.json
chk=json.load(open('/Users/marknkx/Desktop/论文/SCI-II/round6/data/errata_check.json'))
with open(os.path.join(OUT,'b5_t1_runs.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['run','phase_ms','rate35','max_ms'])
    for r in chk['b5_t1']['high_runs']:
        w.writerow([r['run'], r['phase'], r['rate35'], r['max']])
with open(os.path.join(OUT,'t0_60_phases.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['batch','run','phase_ms','rate35','max_ms'])
    for r in chk['t0_by_phase']:
        w.writerow([r['batch'],r['run'],r['phase'],r['rate35'],r['max']])
print('findings csv written')
