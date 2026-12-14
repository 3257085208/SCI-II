"""Read only Lua burst samples. Preserve the original position in each batch."""
from window import schedule
import numpy as np,pandas as pd,io,json,sys,zipfile
a=zipfile.ZipFile(sys.argv[1]); z=zipfile.ZipFile(io.BytesIO(a.read('audit069.zip')))
rows=[];batch=[];formal=pd.read_csv('data/formal.csv').set_index('run')
for name in z.namelist():
 if '/f1/' not in name or not name.endswith('requests.csv'): continue
 run=name.split('/')[-2]; m=json.loads(z.read(name[:-12]+'client_meta.json'))
 x=pd.read_csv(z.open(name));t=np.array([int(v*1e9) for v in schedule(m)])
 assert np.array_equal(x.rid,np.arange(len(t))) and (x.status==':').all()
 x['a']=t+m['t0_ns'];x['lat']=(x.done_ns-x.a)/1e6
 x=x[(t>=5e9)&(t<35e9)].copy()
 assert len(x)==90000 and abs(np.sort(x.lat)[89100]-formal.loc[run,'total_ms'])<.00001
 x['burst']=x.rid//600
 x=x[x.groupby('burst').rid.transform('count')==600]
 for j,g in x.groupby('burst'):
  start=g.a.min()-40000000/1200
  batch.append([run,j,(g.done_ns.max()-start)/1e6,(g.done_ns<=start+40000000).sum(),(g.send_ns<=start+40000000).sum(),(g.lat>35).mean()])
 for j,g in x.groupby((x.rid%600)//30):
  rows.append([run,int(j)*30+1,len(g),g.lat.median(),g.lat.quantile(.1),g.lat.quantile(.9),(g.lat>35).mean()])
d=pd.DataFrame(batch,columns='run burst finish_ms done40 sent40 over35'.split())
d.to_csv('data/bursts.csv',index=False)
pd.DataFrame(rows,columns='run first_rank n median p10 p90 over35'.split()).to_csv('data/position.csv',index=False)
print(d.groupby('run').agg({'burst':'size','finish_ms':['median','max'],'done40':'median','sent40':'median'}))
for g in ['00','20']:
 u=d[d.run.str.contains(g+'T')].pivot(index='burst',columns='run',values='finish_ms')
 print(len(u),(u.iloc[:,1]>u.iloc[:,0]).sum())
