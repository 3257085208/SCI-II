#!/usr/bin/env python3
"""build_aggregates.py -- assemble all_runs / all_blocks / summaries for round 7."""
import csv, glob, json, os, statistics
R7='/Users/marknkx/Desktop/论文/SCI-II/round7'
X='/Users/marknkx/Desktop/论文/SCI-II/round7plus_extension'
def rows(p):
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []
def dump(p, data, fields=None):
    if not data: return
    fields = fields or list(data[0].keys())
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); [w.writerow({k:r.get(k,'') for k in fields}) for r in data]
    print(p, len(data))
allruns=[]
for p,exp,node in ((R7+'/data/d1_runs.csv','D1','LEC-069'),(R7+'/data/d2_runs.csv','D2','LEC-069'),
                   (R7+'/data/d3k1.csv','D3-K1','LEC-058'),(R7+'/data/d3k2.csv','D3-K2','LEC-058'),(R7+'/data/d3k3.csv','D3-K3','LEC-058'),
                   (R7+'/data/d4.csv','D4','LEC-058'),
                   (X+'/data/e1.csv','E1','LEC-005'),(X+'/data/e1_039.csv','E1','LEC-039'),(X+'/data/e1_018.csv','E1','LEC-018'),
                   (X+'/data/e3b.csv','E3b','LEC-018'),(X+'/data/e4.csv','E4','LEC-039'),(X+'/data/e5.csv','E5','LEC-039')):
    for r in rows(p):
        r=dict(r); r['experiment']=exp; r['node']=node; allruns.append(r)
dump(R7+'/data/all_runs.csv', allruns)
# per-experiment summary
summ=[]
for exp in sorted({r['experiment'] for r in allruns}):
    cases={}
    for r in allruns:
        if r['experiment']!=exp: continue
        cases.setdefault(r.get('case',''),[]).append(r)
    for c,v in sorted(cases.items()):
        def m(k):
            xs=[float(x[k]) for x in v if x.get(k) not in ('',None)]
            return round(statistics.mean(xs),4) if xs else ''
        summ.append({'experiment':exp,'node':v[0]['node'],'case':c,'n':len(v),'rate35':m('rate35'),'max_ms':m('max'),
                    'work_per_s':m('work'),'util':m('util'),'p99_ms':m('p99'),'p50_ms':m('p50'),'frac35':m('frac35')})
dump(R7+'/data/all_blocks.csv', summ)
# quota x period matrix (E3b)
mat=[]
for r in rows(X+'/data/e3b.csv'):
    mat.append({'parent_pct':r['case'].split('c')[0].replace('P',''),'child_period_ms':int(r['case'].split('c')[1])//1000,
                'rate35':r['rate35'],'max_ms':r['max'],'work':r['work'],'util':r['util'],'block':r['block']})
dump(R7+'/data/quota_period_matrix.csv', mat)
dump(X+'/data/quota_period_matrix.csv', mat)
# cross-platform summary (E1 + D5 + 6B)
cp=[{'node':'LEC-005','kernel':'6.18.37-xanmod','T0':4.93,'T1':0.0,'T3':0.0,'T6':0.0,'T7':9.98,'source':'E1'},
    {'node':'LEC-039','kernel':'6.1.0-50','T0':0.025,'T1':0.02,'T3':0.0,'T6':0.005,'T7':9.94,'source':'E1'},
    {'node':'LEC-018','kernel':'6.1.0-47-arm64','T0':0.005,'T1':0.0,'T3':0.0,'T6':0.0,'T7':9.99,'source':'E1'},
    {'node':'LEC-069','kernel':'6.12.107','T0':4.25,'T1':0.45,'T3':0.0,'T6':0.0,'T7':'','source':'6B-C4'},
    {'node':'LEC-058','kernel':'6.12.105','T0':4.26,'T1':0.52,'T3':0.015,'T6':0.02,'T7':'','source':'6B-C4'}]
dump(R7+'/data/cross_platform_summary.csv', cp); dump(X+'/data/cross_platform_summary.csv', cp)
# long term
lt=[]
for r in rows(X+'/data/e5.csv'):
    lt.append({'case':r['case'],'duration_s':300,'rate35':r['rate35'],'max_ms':r['max'],'work':r['work'],'run':r['run']})
dump(R7+'/data/long_term_stability.csv', lt); dump(X+'/data/long_term_stability.csv', lt)
# intermittent
it=[]
for r in rows(X+'/data/e4.csv'):
    parts=r['run'].split('_'); it.append({'pattern':parts[1]+'/'+parts[2],'case':r['case'],'rate35':r['rate35'],'max_ms':r['max'],'util':r['util'],'run':r['run']})
dump(R7+'/data/intermittent_workloads.csv', it); dump(X+'/data/intermittent_workloads.csv', it)
# platform summary
plat=[{'node':'LEC-005','arch':'x86_64','cpu':'Xeon 8168','kernel':'6.18.37-xanmod','vcpu':2,'experiments':'5A/5B/6/E1/E2'},
      {'node':'LEC-069','arch':'x86_64','cpu':'AMD','kernel':'6.12.107','vcpu':2,'experiments':'6B-C4/D1/D2'},
      {'node':'LEC-058','arch':'x86_64','cpu':'Intel','kernel':'6.12.105','vcpu':2,'experiments':'6B-C4/D3/D4'},
      {'node':'LEC-039','arch':'x86_64','cpu':'QEMU','kernel':'6.1.0-50','vcpu':1,'experiments':'6B-C4/E1/E4/E5'},
      {'node':'LEC-018','arch':'aarch64','cpu':'Neoverse-N1','kernel':'6.1.0-47','vcpu':1,'experiments':'6B-C4/E1/E3b'}]
dump(R7+'/data/platform_summary.csv', plat); dump(R7+'/data/all_nodes_summary.csv', plat)
# exclusions
exc=[{'experiment':'D1','run':'d1_?T6','reason':'trial 缺失（1/20）','action':'保留 19 个区组，未插补'},
     {'experiment':'E3','run':'全部','reason':'子级配额计算错误（未按周期缩放），周期维度无效','action':'作废，改用 E3b'},
     {'experiment':'C1-b','run':'c1b_00P40base','reason':'缺 run.json（INCOMPLETE_METADATA）','action':'不参与分析'}]
dump(R7+'/data/exclusions.csv', exc)
dev=[{'item':'D2S 泊松','planned':'10 区组','actual':'未执行','reason':'时间预算优先 D1/D2/D3/D4'},
     {'item':'D1 第二/第三到达率','planned':'0.60/0.85 x C_ref','actual':'仅 0.75','reason':'时间'},
     {'item':'C1-b','planned':'60 runs','actual':'1 run','reason':'Round 6 预算'},
     {'item':'D2 其他并发度','planned':'1/4/32','actual':'仅 16','reason':'时间'},
     {'item':'E5 长时间','planned':'5/config','actual':'1-2/config','reason':'300 s x 15 不可行'},
     {'item':'K4 affinity 单核','planned':'执行','actual':'未执行','reason':'需 1 vCPU 6.12 节点'}]
dump(R7+'/data/protocol_deviations.csv', dev)
