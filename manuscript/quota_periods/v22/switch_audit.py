from pathlib import Path
import sys,pandas as pd
base=Path(__file__).resolve().parent
dst=base/'evidence/events.csv.gz'
key=['node','block','order','arm','write_start_ns','write_end_ns','readback_ns','target','actual_setting']
if len(sys.argv)>1:
 frames=[]
 for node in ['LEC-069','LEC-058']:
  for log in ['controls','switches','windows']:
   path=Path(sys.argv[1])/node/'tracks/d_screen'/(log+'.csv')
   x=pd.read_csv(path)
   if log!='switches': x=x[x.switched==True]
   x=x[key].copy()
   for k in key[4:7]:x[k]=x[k].astype('int64')
   frames.append(x.assign(source=log))
 pd.concat(frames).to_csv(dst,index=False)
x=pd.read_csv(dst)
assert (x.target==x.actual_setting).all()
sets={k:set(map(tuple,g[key].values)) for k,g in x.groupby('source')}
assert sets['controls']==sets['switches'] and len(sets['controls'])==5701
assert not sets['windows'].intersection(sets['controls'])
assert not x.duplicated(key+['source']).any()
runs=pd.read_csv(base/'evidence/d_screen_block_metrics.csv')[key[:4]]
for label,t in [('before',x),('unique',x.drop_duplicates(key))]:
 runs=runs.merge(t.groupby(key[:4]).size().rename(label).reset_index(),how='left',validate='1:1').fillna(0)
assert len(runs)==80 and runs.unique.sum()==6102
s=runs.groupby(['node','arm'])[['before','unique']].median()
print(s)
s.to_csv(base/'switches.csv')
gate=pd.read_csv(base/'evidence/original_gate.csv')
for i,r in gate.iterrows():
 g=runs[(runs.node==r.node)&(runs.arm==r.candidate)]
 assert len(g)==4 and g.before.median()==r.switch_median and g.before.max()==r.switch_max
 gate.loc[i,['switch_median','switch_max']]=[g.unique.median(),g.unique.max()]
gate['c_switch_median_le_10']=gate.switch_median<=10
gate['all_checks_pass']=gate.filter(regex='^c_').all(axis=1)
assert not gate.all_checks_pass.any()
gate.to_csv(base/'corrected_gate.csv',index=False)
