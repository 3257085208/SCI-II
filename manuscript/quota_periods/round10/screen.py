"""Retrospective only. These metrics were inspected before choosing this comparison."""
import csv, math,statistics as st
from pathlib import Path
def ratios(name,prefix):
    with (Path('../v10')/name).open() as f:
        vals={r['run']:float(r['total_ms']) for r in csv.DictReader(f)
              if r['run'].startswith(prefix+'_') and r.get('invalid','') in ('','0','0.0')}
    return {int(k.split('_')[-1][:-2]):vals[k[:-2]+'T6']/v for k,v in vals.items()
            if k.endswith('T0') and k[:-2]+'T6' in vals}
def score(data):
    return st.geometric_mean(data)
with open('historical.csv','w') as f:
    w=csv.writer(f);w.writerow(['guest','protocol','split','n','p99_ratio_5_over_50','short_wins'])
    for guest,mode,src,prefix,n in [('LEC-058','burst','data/formal.csv','f1r',20),('LEC-058','closed16','extra.csv','f3c16',40),('LEC-069','burst','data/formal.csv','f1',40),('LEC-069','poisson','data/formal.csv','f4',20)]:
        d=ratios(src,prefix)
        for half in range(2):
            y=[v for k,v in d.items() if k//(n//2)==half]
            w.writerow([guest,mode,half,len(y),score(y),sum(v<1 for v in y)])
