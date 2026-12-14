#!/usr/bin/env python3
"""build_tables8.py -- assemble round 8 data tables."""
import csv, glob, json, os, statistics
R='/Users/marknkx/Desktop/论文/SCI-II/round8'
def rows(p): return list(csv.DictReader(open(p))) if os.path.exists(p) else []
def dump(p, data):
    if not data: print('skip', p); return
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0].keys())); w.writeheader(); [w.writerow(r) for r in data]
    print(p, len(data))
allr=[]
for p,exp,node in ((R+'/data/f1.csv','F1','LEC-069'),(R+'/data/f2.csv','F2','LEC-069'),
                   (R+'/data/f3c1.csv','F3-c1','LEC-058'),(R+'/data/f3c4.csv','F3-c4','LEC-058'),
                   (R+'/data/f3c16.csv','F3-c16','LEC-058'),(R+'/data/f3c32.csv','F3-c32','LEC-058'),
                   (R+'/data/f4.csv','F4','LEC-069')):
    for r in rows(p):
        r=dict(r); r['experiment']=exp; r['node']=node; allr.append(r)
dump(R+'/data/all_runs.csv', allr)
blocks=[]
for exp in sorted({r['experiment'] for r in allr}):
    by={}
    for r in allr:
        if r['experiment']!=exp: continue
        try: b=int(r['run'].split('_')[1][:2])
        except Exception: continue
        by.setdefault(b,{})[r['case']]=r
    for b,d in sorted(by.items()):
        if 'T0' not in d or 'T6' not in d: continue
        blocks.append({'experiment':exp,'node':d['T0']['node'],'block':b,
                       't0_p99':d['T0']['total_p99'],'t6_p99':d['T6']['total_p99'],
                       'ratio':float(d['T6']['total_p99'])/float(d['T0']['total_p99']) if float(d['T0']['total_p99'])>0 else '',
                       't0_disp':d['T0']['disp_p99'],'t6_disp':d['T6']['disp_p99'],
                       't0_resp':d['T0']['resp_p99'],'t6_resp':d['T6']['resp_p99'],
                       't0_rps':d['T0']['rps'],'t6_rps':d['T6']['rps'],
                       't0_thr':d['T0']['child_thr'],'t6_thr':d['T6']['child_thr']})
dump(R+'/data/all_blocks.csv', blocks)
paired=[]
for exp,fn in (('F1','f1_paired.json'),('F2','f2_paired.json'),('F3-c16','f3c16_paired.json'),('F3-c32','f3c32_paired.json'),('F3-c1','f3c1_paired.json'),('F3-c4','f3c4_paired.json'),('F4','f4_paired.json')):
    p=os.path.join(R,'data',fn)
    if os.path.exists(p):
        d=json.load(open(p)); d=dict(d); d['experiment']=exp; paired.append(d)
dump(R+'/data/paired_results.csv', paired)
inter=[]
p=os.path.join(R,'data/interaction_client.json')
if os.path.exists(p):
    d=json.load(open(p)); d['comparison']='async vs serial'; inter.append(d)
dump(R+'/data/interaction_effects.csv', inter)
dump(R+'/data/throughput_results.csv', [{'experiment':x['experiment'],'rps_ratio':x['rps_ratio'],'ci_lo':x['rps_ratio_ci'][0],'ci_hi':x['rps_ratio_ci'][1],'p5':x['rps_ratio_p5'],'passes_0.98':x['rps_ratio_p5']>0.98} for x in paired])
decomp=[]
for x in paired:
    decomp.append({'experiment':x['experiment'],'d_p99':x['d_p99'],'d_dispatch':x['d_disp_p99'],'d_response':x['d_resp_p99']})
dump(R+'/data/latency_decomposition.csv', decomp)
