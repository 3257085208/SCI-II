from pathlib import Path
import json, numpy as np,pandas as pd
root=Path(__file__).resolve().parent
def read(file):return pd.read_csv(root/'evidence'/file)
def gm(a):return np.exp(np.log(a).mean())
out=[]
def test(key,actual,ref,tol=.000501):
 if not np.isfinite(actual) or abs(actual-ref)>tol:raise ValueError((key,actual,ref))
 out.append((key,actual,ref,tol))
f=read('formal.csv')
for k,count,ratio,higher in [('f1',40,1.333,36),('f1r',20,1.237,15),('f4',20,.926,13)]:
 g=f[f.run.str.startswith(k+'_')].copy()
 assert (g.formal>0).all() and (k=='f4' or (g.formal==90000).all())
 v=g.pivot_table(index=g.run.str[:-2],columns=g.run.str[-2:],values='total_ms')
 assert len(g)==2*count and len(v)==count and not v.isna().any().any()
 test(k+' ratio',gm(v.T6/v.T0),ratio)
 test(k+' higher',(v.T6>v.T0).sum(),higher,0)
x=read('r10_runs.csv')
for w,p,r in [('burst','H',1.691),('closed','H',.269),('burst','S',1.977),('get','H',1.006),('nginx','H',.967)]:
 y=x[x.work==w].pivot(index='block',columns='case',values='p99')
 assert len(y)==20
 test('R10 '+w+p,gm(y[p+'5']/y[p+'50']),r)
j=json.loads((root/'data/global_trace_audit.json').read_text())
for key in ['generated_requests','warmup_or_pilot_excluded','formally_analyzed_requests']:
 test('R5-14 '+key,sum(z[key] for z in j['rounds']),j['total_'+key+('_accounted' if key=='generated_requests' else '')],0)
test('R5-14 runs',sum(z['runs'] for z in j['rounds']),1927,0)
for k,n in zip(['runs','stages','windows','requests'],[256,784,89600,142314799]):
 test('R16 '+k,pd.read_csv(root/'data/counts.csv')[k].sum(),n,0)
test('through R16',295026417+86292000+142314799,523633216,0)
ep=pd.read_csv(root/'data/episodes.csv')
a=read('arm_block_metrics.csv')
rec=read('recovery_stage_rows.csv')
test('R18 requests',read('r18counts.csv').raw_records.sum(),183621857,0)
for node,miss,orig,sp,sw in [('LEC-069',7,23,6,[163,600.5]),('LEC-058',4,24,4,[162,464.5])]:
 z=ep.query("host==@node and arm=='Sparse'")
 assert len(z)==28
 test(node+' R16 trapped',sum(z.seconds_H100==56),miss,0)
 for arm,n,fail in [('busy_only',30,0),('Sparse',30,sp),('Original',orig,0)]:
  g=rec.query('node==@node and arm==@arm and entered_H100==True')
  test(node+arm+' entered',len(g),n,0)
  test(node+arm+' unrecovered',sum(g.recovered_entry!=True),fail,0)
 g=a.query('node==@node')
 assert np.allclose(g.G4_p99,np.exp(np.log(g[['p99_s'+str(i) for i in range(4)]]).mean(axis=1)))
 for row in read('r18formal.csv').query('node==@node').itertuples():
  v=g.pivot(index='block',columns='arm',values=row.endpoint.replace('_primary',''))
  log=np.log(v.busy_only/v[row.baseline]).values
  assert len(log)==20
  q=np.random.default_rng(17018).choice(log,(20000,20)).mean(axis=1)
  for k,val in zip(['ratio','lo','hi','lower95','upper95'],np.exp([log.mean(),*np.quantile(q,[.025,.975,.05,.95])])):
   test(node+row.endpoint+k,val,getattr(row,k),1e-9)
 v=read('b1_aa_block_metrics.csv').query('node==@node').pivot(index='block',columns='arm',values='Gc_closed_p99')
 log=np.log(v['H5-A']/v['H5-B']).values
 b=np.random.default_rng(19100).choice(log,(20000,20)).mean(axis=1)
 for k,val,ref in zip(['AA','q05','q95'],np.exp([log.mean(),*np.quantile(b,[.05,.95])]),([.9622,.9012,1.0236] if miss==7 else [.9987,.9468,1.0517])):
  test(node+k,val,ref,.000051)
 v=read('b3_switch_slice_stage_metrics.csv').query('node==@node')
 for span,ratio in [('0-400ms',4.950),('full56s',1.017)]:
  t=v.query('slice==@span').pivot(index='block',columns='arm',values='p99')
  u=(t.S3/t.S2).dropna()
  test(node+span+' defined',len(u),6 if miss==4 and span=='0-400ms' else 20,0)
  if miss==7:test(node+span,gm(u),ratio)
 g=read('d_screen_block_metrics.csv').query('node==@node')
 t=g.pivot(index='block',columns='arm',values='Gc_closed_p99')
 assert t.shape==(4,10)
 test(node+' alternatives failing closed gate',sum(gm(t['P'+str(i)]/t.H5)>1.05 for i in range(1,8)),7,0)
 w=read('r19switch.csv.gz').query('node==@node').groupby(['arm','block']).switched.sum()
 for i,n in zip(['P4','P5'],sw):test(node+i,w.loc[i].median(),n,0)
t=read('r19counts.csv')
for flag,n,m in [(False,560,318192339),(True,20,6238289)]:
 g=t[t.track.str.startswith('mechanism')==flag]
 test('R19 runs '+str(flag),g.runs.sum(),n,0)
 test('R19 requests '+str(flag),g.requests.sum(),m,0)
st=read('r15stage.csv')
test('R15 requests',st.n.sum(),86292000,0)
blocks=[]
for r in pd.read_csv(root/'data/paired.csv').itertuples():
 v=st[st.host==r.host]
 if r.mode!='both':v=v[v['mode']==r.mode]
 z=np.log(v.pivot(index=['block','stage'],columns='arm',values='lat_p99')).groupby(level=0).mean()
 for b,k in np.exp(z.APC_sparse-z[r.baseline]).items():blocks.append([r.host,r.mode,r.baseline,b,k])
blocks=pd.DataFrame(blocks,columns='host mode reference block ratio'.split())
st=read('r16stage.csv')
for r in pd.read_csv(root/'data/effects.csv').query("track=='transition' and metric!='throughput'").itertuples():
 v=st[st.host==r.host]
 if r.metric!='joint':v=v[v['mode']==r.metric]
 z=np.log(v.pivot(index=['block','mode','stage'],columns='arm',values='lat_p99')).groupby(level=[0,1]).mean().groupby(level=0).mean()
 test(r.host+r.metric+r.reference,np.exp((z.Sparse-z[r.reference]).mean()),r.ratio,1e-8)
for r in pd.read_csv(root/'data/paired.csv').itertuples():
 g=blocks[(blocks.host==r.host)&(blocks['mode']==r.mode)&(blocks.reference==r.baseline)]
 test(r.host+r.mode+r.baseline,gm(g.ratio),r.ratio,1e-9)
for w,expected in [('burst',1.691),('closed',.269)]:
 y=x[x.work==w].pivot(index='block',columns='case',values='p99')
 test('abstract '+w,gm(y.H5/y.H50),expected)
for k,v in [('M0',31.01),('M1',33.66)]:
 test('thread '+k,read('b2_monitor_block_metrics.csv').query("node=='LEC-069' and arm==@k").thread_cpu_s.mean(),v,.005)
paper=(root/'paper.tex').read_text().split('begin{abstract}')[1].split('end{abstract}')[0]
for value in ['1.333','1.237','1.691','0.269','11 of 56','all 60','4.95','1.017']:assert value in paper
pd.DataFrame(out,columns=['comparison','computed','expected','tolerance']).to_csv(root/'checks.csv',index=False,float_format='%.12g')
print(len(out),'checks passed')
