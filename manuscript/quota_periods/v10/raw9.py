"""Independent validation from nested gzip CSVs. Run in v09."""
import csv,hashlib,gzip,json,zipfile,sys,time
from pathlib import Path
import numpy as np,pandas as pd
base=Path('../round9')
root=base/'results/LEC-069'
def check(p,h):
    if '--wait' in sys.argv:
        for _ in range(300):
            if p.exists():break
            time.sleep(1)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h,p
manifest=json.loads((root/'MANIFEST.json').read_text())
assert len(manifest)==19
with zipfile.ZipFile(next(root.glob('*meta.zip'))) as z:
    freeze=json.loads(z.read('freeze.json'))
    assert len(freeze['program_sha256'])==6
    for name,h in freeze['program_sha256'].items():check(base/name,h)
with (base/'blocks.csv').open() as f:
    plan=list(csv.DictReader(f))
rows=[]
for part in manifest:
    path=root/part['file']
    check(path,part['sha256'])
    if 'meta.zip' in path.name:continue
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.endswith('/meta.json'):continue
            m=json.loads(z.read(n))
            p=m['plan']
            assert m['mode']=='formal' and p in plan and m['redis']=='v=8.0.2'
            b=int(p['block']);s=p['schedule'];c=p['case']
            assert n==f'{b:02}_{s}_{c}/meta.json'
            with gzip.GzipFile(fileobj=z.open(n[:-9]+'requests.csv.gz')) as f:
                x=pd.read_csv(f,dtype='int64')
            i,a,t,e=x[['rid','scheduled_ns','send_ns','done_ns']].values.T
            assert np.array_equal(i,np.arange(120000)) and np.all((a<=t)&(t<=e))
            j=np.arange(200)
            # Cumulative displacement in ms, derived without starts.csv.
            offset={'fixed':j*0,'alternating':j%2,'sweep':np.minimum(j,200-j)}[s]
            start=(200*j+offset*int(p['direction']))*1000000
            assert np.array_equal(a,start[i//600]+(2*(i%600)+1)*40000000//1200)
            def quant(y):return np.partition(y,118800)[118800]/1e6
            def count(y):return np.median((y.reshape(200,600)<=start[:,None]+40000000).sum(axis=1))
            pending=600*j-np.searchsorted(np.sort(e),start,side='right')
            before,after=[[dict(v.split() for v in stat.splitlines()) for stat in m[k]] for k in ['before','after']]
            row=dict(block=b,schedule=s,case=c,requests=len(i),p99_ms=quant(e-a),dispatch99_ms=quant(t-a),response99_ms=quant(e-t),sent40=count(t),done40=count(e),backlog_cycles=sum(pending>0),max_outstanding=pending.max(),late_end=sum(e>40000000000),origin=m['origin_ns'],order=int(p['order']),direction=int(p['direction']))
            for k,label in enumerate(['parent','child']):
                for field in ['nr_throttled','throttled_usec','usage_usec']:
                    row[label+'_'+field]=int(after[k][field])-int(before[k][field])
            rows.append(row)
    print(path.name,len(rows),flush=True)
d=pd.DataFrame(rows).sort_values('origin')
assert len(d)==120 and not d.duplicated(['block','schedule','case']).any()
assert np.array_equal(d.block*6+d.order,np.arange(120))
print('min interval',d.origin.diff().min()/1e9)
d.drop(columns='origin').to_csv('data/r9_runs.csv',index=False)
