import numpy as np,pandas as pd,zipfile,json,io,hashlib
from pathlib import Path
f={}
for l in Path('SHA256SUMS.txt').read_text().splitlines():
 h,p=l.split();assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 z=zipfile.ZipFile(p)
 for n in z.namelist():f[n]=z
data=[]
for k,z in sorted(f.items()):
 if not k.startswith(('data/raw/p2_','data/raw/p4_')) or not k.endswith('/load.bin'):continue
 _,_,batch,r,_=k.split('/')
 get=lambda s:z.read(k[:-8]+s)
 j=json.loads(get('run.json'));s=j['spec']
 a=np.frombuffer(get('load.bin'),'<i8').reshape(-1,2)
 _,t,u,c,e=map(int,get('load.marks').split())
 assert t<=a[0,0]<a[-1,0]<=u
 m=dict(x.split('=',1) for x in get('load.meta').decode().splitlines() if '=' in x)
 assert int(m['samples'])==len(a) and int(m['truncated'])==0
 d=np.diff(a[:,0]-a[:,1])/1e6
 sec=(u-t)/1e9;time=(a[:-1,0]-t)/1e9
 v=np.loadtxt(io.BytesIO(get('statmon.tsv')),skiprows=1)
 def diff(l,h):
  b=v[np.searchsorted(v[:,0],np.array([l,h])*1e9)-1]
  return (b[1]-b[0])[[-4,-1]]/1000
 w,y=diff(2,3);p,q=diff(3.5,12.5)
 data.append([batch,r,s.get('block'),s['case'],j['started_wall'],sec,(e-c)/(u-t),len(a)*int(m['iters_per_sample'])/sec/1e6,*[(d>x).sum()/sec for x in (30,35,40,45)],d.max(),sum((d>35)&(time>=3)),w,y,p/9,q/9])
df=pd.DataFrame(data,columns='batch run block case start sec cpu Miter r30 r35 r40 r45 peak after3 warmP warmC P C'.split());df.to_csv('verified.csv',index=False)
rng=np.random.default_rng(1213)
for key,g in df.groupby('case'):
 print(key,len(g),round(g.r35.mean(),3),sum(g.r35>0),sum(g.r35>3),round(g.peak.median(),1),round(g.cpu.mean(),4),round(g.Miter.mean(),1))
for b,a in [('B_51','A_50'),('Q51','Q50')]:
 g=df[df.case.isin([a,b])]
 for key,t in [*g.groupby('batch'),('all',g)]:
  for col in ['r35','r30','r40','r45','Miter']:
   if key!='all' and col!='r35':continue
   z=t.pivot(index=['batch','block'],columns='case',values=col)
   x=(z[b]-z[a]).values
   print(key,col,len(x),np.round([x.mean(),np.median(x),*np.percentile(rng.choice(x,(30000,len(x))).mean(1),[2.5,97.5])],3))
for key,g in df[df['case'].str.startswith(('B','Q'))].groupby('batch'):
 print(key,pd.crosstab(g.warmP>=1.5*g.warmC,g.r35>3).values,g.start.min(),g.start.max())
 print(g.groupby(g.r35>3)[['Miter','P','C']].mean().round(2))
for name in ['runs3_all','runs4_quotas']:
 a=pd.read_csv(io.BytesIO(zipfile.ZipFile('review.zip').read('data/processed/'+name+'.csv')))
 t=a.merge(df,left_on=['period','run_id'],right_on=['batch','run'])
 assert len(t)==len(a) and (t.n35==t.after3).all()
 print(t.groupby('case_x').r35.agg(['mean','size']))
