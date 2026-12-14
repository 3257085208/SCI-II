"""Round 9. Run only on a dedicated idle guest with a delegated CPU subtree."""
import asyncio as aio, csv, gzip, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as clock

here=Path(__file__).resolve().parent
def table(name):
    with (here/name).open() as f: return list(csv.DictReader(f))
plan=table('blocks.csv')
starts=table('starts.csv')
def schedule(row):
    b=[int(s['start_ms'])*1000000 for s in starts if (s['schedule'],s['direction'])==(row['schedule'],row['direction'])]
    if len(b)!=200 or b!=sorted(set(b)): raise ValueError('invalid plan')
    return [x+(2*j+1)*40000000//1200 for x in b for j in range(600)]

def resp(*args):
    return ('*%d\r\n'%len(args)+''.join('$%d\r\n%s\r\n'%(len(x),x) for x in args)).encode()

async def bench(sock,row):
    pairs=[await aio.open_unix_connection(sock) for _ in range(16)]
    reader,writer=pairs[0]
    writer.write(resp('SCRIPT','LOAD','local t=0 for i=1,10000 do t=t+i end return t'))
    await writer.drain()
    if await reader.readline()!=b'$40\r\n': raise ValueError('load')
    cmd=resp('EVALSHA',(await reader.readline()).strip().decode(),'0')
    async def play(times,base):
        sent=[0]*len(times); done=[0]*len(times)
        limits=[aio.Semaphore(64) for _ in pairs]
        async def recv(k):
            for i in range(k,len(times),16):
                reply=await pairs[k][0].readline()
                done[i]=clock()-base
                if reply!=b':50005000\r\n': raise ValueError('unexpected Lua result')
                limits[k].release()
        async def send():
            for i,t in enumerate(times):
                delay=base+t-clock()
                if delay>0: await aio.sleep(delay/1e9)
                k=i%16
                await limits[k].acquire()
                w=pairs[k][1]; w.write(cmd); sent[i]=clock()-base
                await w.drain()
        await aio.gather(send(),*(recv(k) for k in range(16)))
        if not all(t<=s<=e for t,s,e in zip(times,sent,done)): raise ValueError('clock')
        return list(zip(range(len(times)),times,sent,done))
    times=schedule(row)
    warm=[b*200000000+(2*j+1)*40000000//1200 for b in range(25) for j in range(600)]
    start=clock()
    await play(warm,start)
    base=max(clock(),start+5000000000)+200000000+int(row['offset_us'])*1000
    data=await play(times,base)
    await aio.sleep(max(0,(base+40000000000-clock())/1e9))
    for _,w in pairs: w.close()
    return data,base

@contextmanager
def groups(root,row):
    if root is None:
        yield []
        return
    root=Path(root).resolve()
    if root==Path('/sys/fs/cgroup') or Path('/sys/fs/cgroup') not in root.parents or 'cpu' not in (root/'cgroup.subtree_control').read_text().split():
        raise ValueError('dedicated delegated subtree required')
    created=[]
    try:
        for name,key in [('study9','parent_cpu_max'),('service','child_cpu_max')]:
            root=root/name
            root.mkdir(); created.append(root)
            (root/'cpu.max').write_text(row[key])
            if (root/'cpu.max').read_text().strip()!=row[key]: raise ValueError('quota')
            if name=='study9': (root/'cgroup.subtree_control').write_text('+cpu')
        yield created
    finally:
        for p in reversed(created): p.rmdir()

def trial(row,out,root):
    redis=shutil.which('redis-server')
    version=subprocess.check_output([redis,'--version'],text=True).split()[2]
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)<2 or (root and (cpus!=[0,1] or version!='v=8.0.2')): raise ValueError('CPU topology or Redis version')
    def launch():
        os.sched_setaffinity(0,{cpus[0]})
        if dirs: (dirs[-1]/'cgroup.procs').write_text(str(os.getpid()))
    with tempfile.TemporaryDirectory() as tmp,groups(root,row) as dirs:
        sock=Path(tmp)/'local.sock'
        proc=subprocess.Popen([redis,'--port','0','--unixsocket',str(sock),'--unixsocketperm','700','--save','','--appendonly','no','--dir',tmp],preexec_fn=launch,stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if sock.exists(): break
                time.sleep(.05)
            os.sched_setaffinity(0,{cpus[1]})
            def stats():return [(p/'cpu.stat').read_text() for p in dirs]
            before=stats()
            data,origin=aio.run(aio.wait_for(bench(str(sock),row),65))
            after=stats()
        finally:
            os.sched_setaffinity(0,cpus)
            proc.terminate()
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
    target=out/('%02d_%s_%s'%(int(row['block']),row['schedule'],row['case'] if root else 'unlimited'))
    target.mkdir()
    with gzip.open(target/'requests.csv.gz','wt') as f:
        w=csv.writer(f);w.writerow(['rid','scheduled_ns','send_ns','done_ns']);w.writerows(data)
    meta=dict(mode='formal' if root else 'smoke',redis=version,kernel=platform.release(),origin_ns=origin,plan=row if root else {k:row[k] for k in ['block','schedule','offset_us','direction']},before=before,after=after)
    (target/'meta.json').write_text(json.dumps(meta,indent=2))
    print(target.name,len(data),flush=True)

if __name__=='__main__':
    if sys.argv[1:]==['smoke']:
        out=Path('smoke');out.mkdir()
        for row in plan[:6]:
            if row['case']=='T0':trial(row,out,None)
    elif len(sys.argv)==4 and sys.argv[1]=='formal' and sys.argv[2]=='LEC-069':
        out=Path('formal');out.mkdir()
        for row in plan: trial(row,out,sys.argv[3])
    else: raise SystemExit('smoke | formal LEC-069 DELEGATED_SUBTREE')
