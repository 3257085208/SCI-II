import numpy as np,zipfile,glob,csv,io
from pathlib import Path
from os import chdir
chdir(Path(__file__).resolve().parent)
f={n:z for path in glob.glob('raw*.zip') for z in [zipfile.ZipFile(path)] for n in z.namelist()}
with open('central.csv','w') as out:
 w=csv.writer(out);w.writerow('case run parent_count child_count parent_ms child_ms max_off_ms over35 median_count_interval_ms warm_parent_ms warm_child_ms'.split())
 for r in csv.DictReader(open('runs.csv')):
  b,i,c=r['batch'],r['run'],r['case']
  if not (b=='p10_quotas' or b=='p9_sweep' or c=='C_keep_all'):continue
  d=f'data/raw/{b}/{i}/'
  def get(n):return f[d+n].read(d+n)
  if d+'statmon.tsv' not in f:continue
  a=np.loadtxt(io.BytesIO(get('statmon.tsv')),skiprows=1); t=a[:,0]/1e6
  assert t[-1]>7550
  lo,hi=np.searchsorted(t,[3500,7500])
  delta=a[hi]-a[lo]
  x=np.frombuffer(get('load.bin'),'<i8').reshape(-1,2)
  u=(x[:,0]-x[0,0])/1e6
  off=np.diff(x[:,0]-x[:,1])/1e6
  v=off[(u[1:]>=500)&(u[1:]<4500)]
  row=[c,i,int(delta[2]),int(delta[5]),round(delta[3]/1000),round(delta[6]/1000),round(max(v),2),int(sum(v>35)),round(np.median(np.diff(t)),2)]
  pre=a[np.searchsorted(t,2500)]-a[np.searchsorted(t,500)]
  w.writerow(row+[round(pre[3]/1000),round(pre[6]/1000)])
  if b=='p10_quotas' and c=='child51pct':
   print(i,'per second parent/child ms',np.round(np.diff(a[np.searchsorted(t,np.arange(0,8000,1000)+1)][:,[3,6]],axis=0).T/1000).astype(int).tolist())
   print('max', [round(float(max(off[(u[1:]>=j)&(u[1:]<j+1000)])),1) for j in range(0,5000,1000)])
