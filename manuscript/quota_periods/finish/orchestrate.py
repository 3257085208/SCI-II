"""Run from a fresh extracted Round10-kit directory on the verified idle guest."""
from pathlib import Path
import argparse,datetime,fcntl,hashlib,json,os,subprocess,sys

def route(folder):
    meta=json.loads((folder/'formal/analysis.json').read_text())
    s=meta['screen']
    if type(s['advance']) is not bool:raise ValueError('invalid advance flag')
    return 'PROTOTYPE_AND_VALIDATE' if s['advance'] else 'MEASUREMENT_PAPER'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--verified-idle-node',choices=['LEC-069'],required=True)
    p.add_argument('--subtree',required=True,type=Path)
    args=p.parse_args()
    root=args.subtree.resolve()
    if Path('/sys/fs/cgroup') not in root.parents or 'cpu' not in (root/'cgroup.subtree_control').read_text().split():
        raise SystemExit('No dedicated CPU subtree')
    if sys.flags.optimize or os.environ.get('PYTHONOPTIMIZE'):raise SystemExit('Disable optimization')
    lock=open(Path.home()/'.sci-ii-lec069.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    base=Path.cwd()
    if (base/'formal/analysis.json').exists():
        print(route(base));return
    if any(Path(x).exists() for x in ['preflight','pilot','formal','freeze.json','workflow.jsonl']) or (root/'study10').exists():
        raise SystemExit('Existing activity or records. Check progress, do not restart.')
    def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
    def log(stage,status):
        with open('workflow.jsonl','a') as f:
            print(json.dumps(dict(stage=stage,status=status,utc=utc())),file=f)
    def call(*cmd):
        subprocess.run(cmd,check=True)
    call('sha256sum','-c','KIT.sha256')
    call(sys.executable,'test.py')
    for stage in ['preflight','pilot','formal']:
        if stage=='formal':
            call('sha256sum','-c','KIT.sha256')
            Path('freeze.json').write_text(json.dumps(dict(time=utc(),kit=Path('KIT.sha256').read_text(),driver=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2))
        log(stage,'started')
        try:
            suffix=[] if stage=='preflight' else [args.verified_idle_node,str(root)]
            call(sys.executable,'run.py',stage,*suffix)
            call(sys.executable,'analyze.py',stage)
            if stage=='pilot':
                for path in Path('pilot').glob('*/meta.json'):
                    m=json.loads(path.read_text())
                    if len(m['before'])!=2 or len(m['after'])!=2:raise ValueError('pilot CPU counters')
                    if m['plan']['work']!='nginx' and m['version']!='v=8.0.2':raise ValueError('Redis version')
                import csv
                with open('pilot/summary.csv') as f:
                    if any(r['work']!='closed' and int(r['late'])>0 for r in csv.DictReader(f)):raise ValueError('pilot unfinished requests')
        except BaseException:
            log(stage,'interrupted');raise
        log(stage,'completed')
    print(route(base))
if __name__=='__main__':main()
