from pathlib import Path
import numpy as np,pandas as pd,sys,subprocess,tempfile
root=Path('../round18')
sys.path.insert(0,str(root/'analysis'))
from r18_audit import load_lib,decode_raw
with tempfile.TemporaryDirectory() as tmp:
 so=tmp+'/decode.so'
 subprocess.run(['g++','-O3','-fPIC','-shared',str(root/'analysis/r18decode.cpp'),'-o',so],check=True)
 lib=load_lib(so)
out=[]; summaries=[]; total=0
for node in ('LEC-069','LEC-058'):
 p=root/'results'/node/'tracks/main'
 st=pd.read_csv(p/'stages.csv')
 runs=pd.read_csv(p/'runs.csv')
 rec=pd.read_csv(root/'data'/node/'recovery_stage_rows.csv').query("arm=='busy_only'").set_index(['block','stage'])
 for r in runs.query("arm in ['H5','busy_only']").itertuples():
  hdr,stages,sha,size=decode_raw(lib,root/'raw'/node/r.raw_file,r.raw_records)
  assert sha==r.raw_sha256 and size==r.raw_bytes
  total+=r.raw_records
  for z in st[(st.block==r.block)&(st.arm==r.arm)&(st['mode']=='Closed16')].itertuples():
   a,s,d=stages[z.stage].T
   t=(a-z.stage_start_rel_ns//1000)/1e6
   assert t.min()>=0 and t.max()<56 and (s==a).all()
   row=dict(node=node,block=r.block,arm=r.arm,stage=z.stage,entry=rec.loc[(r.block,z.stage),'entry_setting'])
   for k,l,h in [('full',0,56),('initial',0,.4),('first',0,1),('after',1,56),('late',28,56)]:
    row[k]=np.quantile((d-a)[(t>=l)&(t<h)],.99)/1000
   assert max(abs(row[k]-v) for k,v in zip(('full','first','after'),(z.lat_p99,z.first1s_p99,z.steady_p99)))<.003
   out.append(row)
 x=pd.DataFrame(out).query('node==@node')
 for k in ['full','initial','first','after','late']:
  y=x.pivot(index=['block','stage','entry'],columns='arm',values=k)
  assert len(y)==40
  for entry in ['all','H5','H100']:
   g=y if entry=='all' else y.query('entry==@entry')
   v=np.log(g.busy_only/g.H5).groupby(level=0).mean().values
   boots=np.random.default_rng(17018).choice(v,(20000,len(v))).mean(1)
   summaries.append([node,k,entry,len(g),len(v),np.exp(v.mean()),*np.exp(np.quantile(boots,[.025,.975,.95]))])
pd.DataFrame(out).to_csv('stage.csv',index=False)
s=pd.DataFrame(summaries,columns='node period candidate_entry stages blocks ratio lo hi upper95'.split())
s.to_csv('summary.csv',index=False)
print(total,s.query("candidate_entry=='all'").round(4).to_string(index=False))
