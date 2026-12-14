"""Exploratory two periodic budgets, integer ns. No Linux-specific behavior."""
import csv
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parent
def simulate(q,d,initial=0):
    # parent first refills at zero. child first refills at (-d) mod 50ms
    M=1000000
    next_p=0
    next_c=(-round(d*M))%(50*M)
    quota=round(q*M)
    c=quota*initial
    t=last=0
    gaps=[]
    while t<13000*M:
        if t==next_p:
            p=50*M
            next_p+=100*M
        if t==next_c:
            c=quota
            next_c+=50*M
        end=min(next_c,next_p,13000*M)
        work=min(end-t,p,c)
        if work:
            if t>last>=3000*M:gaps.append((t-last)/M)
            last=t+work
            c-=work
            p-=work
        t=end
    return sum(g>35 for g in gaps)/10,max(gaps,default=0)
rows=[]
for r in csv.DictReader(open(base.parent/'q4audit/audit.csv')):
    g=r['group']
    if g not in 'ABCDE':continue
    q=dict(A=25,B=25.5,C=25.25,D=26,E=27.5)[g]
    for init in (0,1):
        rate,peak=simulate(q,float(r['logged_phase']),init)
        r['rate'+str(init)]=rate
        r['peak'+str(init)]=peak
    rows.append(r)
with open(base/'comparison.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for init in (0,1):
    for g in 'ABCDE':
        print(init,g,Counter((int(r['rate'+str(init)]>=6),int(r['truth'])) for r in rows if r['group']==g))
print([simulate(q,25) for q in (25,25.5)])
