"""Live single-guest dynamic experiment. Local mode is for integration tests only."""
import asyncio as aio,contextlib,csv,gzip,json,os,platform,random,shutil,statistics,subprocess,sys,tempfile,time
from pathlib import Path
from time import monotonic_ns as now
from policy import Selector
from adapter import CANDIDATES,PARENT
BASE=json.loads(Path('baseline.json').read_text())
assert BASE['advance'] and BASE['fixed']=='H5'
def plan():
    rng=random.Random(111229)
    starts=['burst','closed']*5
    rng.shuffle(starts)
    for b,first in enumerate(starts):
        arms=list(CANDIDATES)+['APC']
        rng.shuffle(arms)
        offset=rng.randrange(100000)
        for order,arm in enumerate(arms):
            yield dict(block=b,first=first,arm=arm,order=order,offset=offset)

def set_checked(path,value):
    path.write_text(value)
    if path.read_text().strip()!=value: raise RuntimeError('readback mismatch')

@contextlib.contextmanager
def groups(root):
    if root is None:
        yield None
        return
    root=Path(root).resolve()
    if Path('/sys/fs/cgroup') not in root.parents or 'cpu' not in (root/'cgroup.subtree_control').read_text().split():
        raise RuntimeError('dedicated subtree required')
    parent=root/'study11';child=parent/'service'
    parent.mkdir()
    try:
        set_checked(parent/'cpu.max',PARENT)
        (parent/'cgroup.subtree_control').write_text('+cpu')
        child.mkdir()
        try:
            set_checked(child/'cpu.max',CANDIDATES[BASE['fixed']])
            yield child
        finally:child.rmdir()
    finally:parent.rmdir()

def apply(child,arm):
    v=CANDIDATES[arm]
    if child is not None:
        if (child.parent/'cpu.max').read_text().strip()!=PARENT:raise RuntimeError('parent changed')
        set_checked(child/'cpu.max',v)

def resp(*args):
    return ('*%d\r\n'%len(args)+''.join('$%d\r\n%s\r\n'%(len(x),x) for x in args)).encode()

async def measure(sock,cfg,child,stage_s):
    pairs=[await aio.open_unix_connection(sock) for _ in range(16)]
    reader,w=pairs[0]
    w.write(resp('SCRIPT','LOAD','local t=0 for i=1,10000 do t=t+i end return t'))
    await w.drain()
    if await reader.readline()!=b'$40\r\n':raise ValueError('load')
    cmd=resp('EVALSHA',(await reader.readline()).strip().decode(),'0')
    async def sleep_until(t):
        while now()<t:await aio.sleep(max(0,t-now())/1e9)
    async def receive(r):
        if await r.readline()!=b':50005000\r\n':raise ValueError('reply')
    # Uniform burst warm-up on the same connections before enabling decisions.
    async def warm(k):
        r,w=pairs[k]
        for j in range(25):
            for i in range(k,600,16):
                await sleep_until(start+j*200000000+(2*i+1)*40000000//1200)
                w.write(cmd);await w.drain();await receive(r)
    start=now()+20000000
    await aio.gather(*(warm(k) for k in range(16)))
    ref=max(now(),start+5000000000)+200000000+cfg['offset']*1000
    duration=stage_s*10**9
    modes=([cfg['first'],'closed' if cfg['first']=='burst' else 'burst']*2)
    rows=[];events=[];interval=5000000000
    per_stage=stage_s//5
    initial='H5' if cfg['arm']=='APC' else cfg['arm']
    selector=Selector(BASE)
    windows=[[] for _ in range(4*per_stage)]
    def record(j,k,i,a,s):
        e=now()-ref
        rows.append((j,k,i,a,s,e))
        if e<duration*4 and e//duration==j:windows[e//interval].append(e-a)
    async def driver():
        for j,label in enumerate(modes):
            origin=duration*j
            if label=='burst':
                n=stage_s*3000
                sem=[aio.Semaphore(64) for _ in pairs]
                stamps=[None]*n
                async def read(k):
                    for i in range(k,n,16):
                        await receive(pairs[k][0])
                        record(j,k,i,*stamps[i])
                        sem[k].release()
                async def write():
                    for i in range(n):
                        a=origin+i//600*200000000+(2*(i%600)+1)*40000000//1200
                        await sleep_until(ref+a)
                        k=i%16
                        await sem[k].acquire()
                        w=pairs[k][1];w.write(cmd)
                        stamps[i]=(a,now()-ref);await w.drain()
                await aio.gather(write(),*(read(k) for k in range(16)))
            else:
                async def closed(k):
                    r,w=pairs[k]
                    await sleep_until(ref+origin)
                    i=k
                    while (s:=now()-ref)<origin+duration:
                        w.write(cmd);await w.drain();await receive(r)
                        record(j,k,i,s,s);i+=16
                await aio.gather(*(closed(k) for k in range(16)))
    async def control():
        current=initial
        slow=low=0
        for i,values in enumerate(windows):
            await sleep_until(ref+(i+1)*interval)
            label=modes[i//per_stage]
            if i%per_stage==0:slow=low=0
            count=len(values)
            q=sorted(values)[int(.99*count)]/1e6 if count else None
            reference=BASE['refs'][label]
            slow=slow+1 if q is None or q>2*reference['p99'] else 0
            low=low+1 if count/5<.9*reference['rps'] else 0
            unsafe=max(slow,low)>=2
            target=current
            if cfg['arm']=='APC' and i+1<len(windows):target=selector.step(label,unsafe)
            before=now()-ref
            if current!=target:apply(child,target)
            end=now()-ref
            events.append(dict(window=i,label=label,n=count,q99=q,unsafe=unsafe,previous=current,target=target,at_ns=end,cost_ns=end-before))
            current=target
    await aio.gather(driver(),control())
    for _,w in pairs:w.close()
    return rows,events,ref

def run(out,cfg,root,stage_s):
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)<2 or (root and cpus!=[0,1]):raise RuntimeError('topology')
    redis=shutil.which('redis-server')
    version=subprocess.check_output([redis,'--version'],text=True).split()[2]
    if root and version!='v=8.0.2':raise RuntimeError('Redis version')
    dest=out/('%02d_%s'%(cfg['block'],cfg['arm']))
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp,groups(root) as child:
        def pin():
            os.sched_setaffinity(0,{cpus[0]})
            if child:(child/'cgroup.procs').write_text(str(os.getpid()))
        apply(child,'H5' if cfg['arm']=='APC' else cfg['arm'])
        sock=Path(tmp)/'local.sock'
        proc=subprocess.Popen([redis,'--port','0','--unixsocket',str(sock),'--unixsocketperm','700','--save','','--appendonly','no','--dir',tmp],preexec_fn=pin,stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if sock.exists():break
                time.sleep(.05)
            if child and str(proc.pid) not in (child/'cgroup.procs').read_text().split():raise RuntimeError('placement')
            os.sched_setaffinity(0,{cpus[1]})
            def stats():return (child/'cpu.stat').read_text() if child else ''
            prior=stats()
            rows,events,ref=aio.run(aio.wait_for(measure(sock,cfg,child,stage_s),stage_s*4+35))
            final=stats()
        finally:
            os.sched_setaffinity(0,cpus)
            try:apply(child,'H5')
            finally:
                proc.terminate()
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
    with gzip.open(dest/'requests.csv.gz','wt') as f:
        w=csv.writer(f);w.writerow(['stage','conn','rid','scheduled_ns','send_ns','done_ns']);w.writerows(rows)
    (dest/'meta.json').write_text(json.dumps(dict(cfg=cfg,version=version,kernel=platform.release(),seconds=stage_s,mode=out.name,events=events,start=ref,prior=prior,final=final),indent=2))
    print(dest.name,len(rows),flush=True)

if __name__=='__main__':
    import fcntl
    lock=open(Path.home()/'.sci-ii-lec069.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if sys.argv[1:]==['local']:
        out=Path('local');out.mkdir()
        run(out,next(c for c in plan() if c['arm']=='APC'),None,15)
    elif len(sys.argv)==4 and sys.argv[1] in ('formal','pilot') and sys.argv[2]=='LEC-069':
        out=Path(sys.argv[1])
        if out.name=='formal' and not Path('pilot/PASS').exists():raise ValueError('pilot required')
        out.mkdir()
        for cfg in plan():
            if out.name=='pilot' and (cfg['block'] or cfg['arm'] not in ('APC','H5')):continue
            run(out,cfg,sys.argv[3],60 if out.name=='formal' else 15)
    else:raise SystemExit('local | pilot/formal LEC-069 SUBTREE')
