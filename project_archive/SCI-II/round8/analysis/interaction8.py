#!/usr/bin/env python3
"""interaction8.py -- log-ratio interaction between two paired experiments."""
import json, math, random, statistics, sys
def load(p): return json.load(open(p))
def block_logratios(raw_csv, a='T0', b='T6'):
    import csv
    by={}
    for r in csv.DictReader(open(raw_csv)):
        try: blk=int(r['run'].split('_')[1][:2])
        except Exception: continue
        by.setdefault(blk,{})[r['case']]=r
    out=[]
    for blk,v in sorted(by.items()):
        if a in v and b in v and float(v[a]['total_p99'])>0:
            out.append(math.log(float(v[b]['total_p99'])/float(v[a]['total_p99'])))
    return out
def boot(v,n=50000,seed=424242,lo=2.5,hi=97.5):
    rnd=random.Random(seed); bs=[]
    for _ in range(n):
        s=[v[rnd.randrange(len(v))] for _ in range(len(v))]; bs.append(sum(s)/len(s))
    bs.sort(); return bs[int(lo/100*n)], bs[int(hi/100*n)]
if __name__=='__main__':
    A=block_logratios(sys.argv[1]); B=block_logratios(sys.argv[2])
    if not A or not B:
        print(json.dumps({'error':'insufficient blocks'})); sys.exit(0)
    ta=statistics.mean(A); tb=statistics.mean(B); inter=ta-tb
    rnd=random.Random(7); bs=[]
    for _ in range(50000):
        sa=[A[rnd.randrange(len(A))] for _ in range(len(A))]
        sb=[B[rnd.randrange(len(B))] for _ in range(len(B))]
        bs.append(statistics.mean(sa)-statistics.mean(sb))
    bs.sort()
    print(json.dumps({'theta_A':ta,'theta_B':tb,'theta_A_exp':math.exp(ta),'theta_B_exp':math.exp(tb),
                      'interaction':inter,'exp_interaction':math.exp(inter),
                      'ci':[bs[int(.025*len(bs))], bs[int(.975*len(bs))]],
                      'exp_ci':[math.exp(bs[int(.025*len(bs))]), math.exp(bs[int(.975*len(bs))])],
                      'n_A':len(A),'n_B':len(B)}, indent=1))
