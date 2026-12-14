from pathlib import Path
import csv,hashlib,zipfile,json
import pandas as pd
root=Path('../evidence/round8/raw/058')
with (root/'MANIFEST_REPLICATION2.csv').open() as f:
 parts=list(csv.DictReader(f))
assert sorted(int(r['block']) for r in parts)==list(range(6,20))
for r in parts:
 p=root/r['part']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  names=[n for n in z.namelist() if n.endswith('/requests.csv')]
  assert sorted(n.split('/')[-2] for n in names)==['f1r_%02dT%d'%(int(r['block']),j) for j in [0,6]]
  for name in names:
   for k in ['trial.json','statmon.tsv','client_meta.json']:
    assert z.getinfo(name[:-12]+k).file_size>0
   meta=json.loads(z.read(name[:-12]+'client_meta.json'))
   assert meta['seed']==9900+int(r['block'])
print('14 SHA256, CRC, run pairs and seeds verified')
runs=[]
for pattern in ['058/raw_replication*.zip','069/raw_async*.zip']:
 for path in sorted(root.parent.glob(pattern)):
  with zipfile.ZipFile(path) as z:
   for name in z.namelist():
    if not name.endswith('/requests.csv'):continue
    run=name.split('/')[-2]
    trial=json.loads(z.read(name[:-12]+'trial.json'))
    meta=json.loads(z.read(name[:-12]+'client_meta.json'))
    case=run[-2:]
    assert trial['case']==case and trial['parent']=='50000 100000'
    assert trial['child']=={'T0':'25500 50000','T6':'2550 5000'}[case]
    assert [meta[k] for k in ['rate_avg','period_ms','active_ms','warm','duration','conns','lua_iters']]==[3000,200,40,5,30,16,10000]
    runs.append([run,run[:-2],case,meta['t0_ns'],meta['seed']])
d=pd.DataFrame(runs,columns='run block case start seed'.split())
assert len(d)==120 and d.run.is_unique and d.groupby('block').seed.nunique().eq(1).all()
first=d.sort_values('start').drop_duplicates('block').set_index('block').case
for label in ['f1','f1r']:
 p=d[d.run.str.startswith(label+'_')].sort_values('start')
 print(label,p.start.diff().min()/1e9,p.start.diff().max()/1e9)
print('actual vs planned',sum(first.loc['f1_'+str(k).zfill(2)]!=v for k,v in enumerate(pd.read_csv('data/block.csv')['first'])))
