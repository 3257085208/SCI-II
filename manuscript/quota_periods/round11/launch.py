"""Run only on the authorized idle guest, from a clean copy of this kit."""
import datetime,hashlib,json,os,platform,shutil,subprocess,sys
from pathlib import Path
import numpy,pandas
from replay import plan
from evaluate import check

def verify():
    subprocess.run(['sha256sum','--quiet','-c','KIT.sha256'],check=True)

def invoke(*args):
    subprocess.run([sys.executable,*args],check=True)

def main():
    check(sys.argv[1:]==['LEC-069','exclusive-idle'])
    root=Path(os.environ['DELEGATED_SUBTREE']).resolve(strict=True)
    check(Path('/sys/fs/cgroup') in root.parents and os.access(root,os.W_OK))
    check(not (root/'cgroup.procs').read_text().strip() and not any(p.is_dir() for p in root.iterdir()))
    check('cpu' in (root/'cgroup.subtree_control').read_text().split())
    check(platform.release().startswith('6.12.107') and os.sched_getaffinity(0)=={0,1})
    check(shutil.disk_usage('.').free>6*1024**3)
    version=subprocess.check_output(['redis-server','--version'],text=True).split()[2]
    check(version=='v=8.0.2')
    check(not any(Path(n).exists() for n in ['pilot','formal','freeze.json','RESULTS.sha256']))
    verify()
    invoke('test_replay.py')
    with open('freeze.json','x') as f:
        json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),node='LEC-069',
            kernel=platform.release(),python=platform.python_version(),numpy=numpy.__version__,
            pandas=pandas.__version__,redis=version,kit=Path('KIT.sha256').read_text(),plan=list(plan())),f,indent=2)
    for phase in ['pilot','formal']:
        verify()
        invoke('replay.py',phase,'LEC-069',str(root))
        verify()
        invoke('evaluate.py',phase)
    files=[Path('freeze.json'),Path('KIT.sha256')]
    for name in ['pilot','formal']:
        files.extend(sorted(p for p in Path(name).rglob('*') if p.is_file()))
    with open('RESULTS.sha256','x') as f:
        for p in files:print(hashlib.sha256(p.read_bytes()).hexdigest(),p,sep='  ',file=f)
    subprocess.run(['sha256sum','--quiet','-c','RESULTS.sha256'],check=True)

if __name__=='__main__':main()
