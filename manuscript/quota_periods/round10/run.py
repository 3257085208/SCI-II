"""Round 10 isolated service measurement on a delegated idle guest."""
import asyncio as aio, csv, gzip, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path
from time import monotonic_ns as clock

here=Path(__file__).resolve().parent
def resp(*args):
    return ('*%d\r\n'%len(args)+''.join('$%d\r\n%s\r\n'%(len(x),x) for x in args)).encode()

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
        for name,key in [('study10','parent_cpu_max'),('service','child_cpu_max')]:
            root=root/name
            root.mkdir(); created.append(root)
            (root/'cpu.max').write_text(row[key])
            if (root/'cpu.max').read_text().strip()!=row[key]: raise ValueError('quota')
            if name=='study10': (root/'cgroup.subtree_control').write_text('+cpu')
        yield created
    finally:
        for p in reversed(created): p.rmdir()

from plan import design,config
payload=b'x'*1024
async def receive(reader,work):
    line=await reader.readline()
    if work=='nginx':
        if not line.startswith(b'HTTP/1.1 200 '):raise ValueError('HTTP status')
        headers={}
        while True:
            h=await reader.readline()
            if h==b'\r\n':break
            k,v=h.split(b':',1);headers[k.lower()]=v.strip()
        if headers.get(b'content-length')!=b'1024' or await reader.readexactly(1024)!=payload:raise ValueError('HTTP body')
    elif work=='get':
        if line!=b'$1024\r\n' or await reader.readexactly(1026)!=payload+b'\r\n':raise ValueError('GET body')
    elif line!=b':50005000\r\n':raise ValueError('Lua reply')

async def bench(sock,row,seconds,warm):
    work=row['work']
    pairs=[await aio.open_unix_connection(sock) for _ in range(16)]
    reader,w=pairs[0]
    if work=='nginx':
        cmd=b'GET /x HTTP/1.1\r\nHost: localhost\r\nConnection: keep-alive\r\n\r\n'
    elif work=='get':
        w.write(resp('SET','k',payload.decode()));await w.drain()
        if await reader.readline()!=b'+OK\r\n':raise ValueError('SET')
        cmd=resp('GET','k')
    else:
        w.write(resp('SCRIPT','LOAD','local t=0 for i=1,10000 do t=t+i end return t'));await w.drain()
        if await reader.readline()!=b'$40\r\n':raise ValueError('script')
        cmd=resp('EVALSHA',(await reader.readline()).strip().decode(),'0')
    async def play(base,dur):
        end=base+dur*10**9
        async def wait(t):
            while t>clock():await aio.sleep(max(0,t-clock())/1e9)
        if work=='closed':
            async def loop(k):
                data=[];reader,w=pairs[k]
                await wait(base)
                while (s:=clock())<end:
                    w.write(cmd);await w.drain();await receive(reader,work)
                    data.append((k+len(data)*16,s-base,s-base,clock()-base))
                return data
            return [r for a in await aio.gather(*(loop(k) for k in range(16))) for r in a]
        n=dur*3000
        times=[i//600*200000000+(2*(i%600)+1)*40000000//1200 for i in range(n)]
        sent=[0]*n;done=[0]*n;limits=[aio.Semaphore(64) for _ in pairs]
        async def recv(k):
            for i in range(k,n,16):
                await receive(pairs[k][0],work);done[i]=clock()-base;limits[k].release()
        async def send():
            for i,t in enumerate(times):
                await wait(base+t)
                k=i%16;await limits[k].acquire()
                w=pairs[k][1];w.write(cmd);sent[i]=clock()-base;await w.drain()
        await aio.gather(send(),*(recv(k) for k in range(16)))
        await wait(end)
        return list(zip(range(n),times,sent,done))
    await play(clock()+10000000,warm)
    base=clock()+200000000+row['offset_us']*1000
    data=await play(base,seconds)
    for _,w in pairs:w.close()
    if not data or any(not t<=s<=e for _,t,s,e in data):raise ValueError('timestamps')
    return data,base

def trial(row,out,root,mode):
    cpus=sorted(os.sched_getaffinity(0))
    if len(cpus)<2 or (mode!='local' and cpus!=[0,1]):raise ValueError('topology')
    web=row['work']=='nginx'
    exe=shutil.which('nginx' if web else 'redis-server')
    version=subprocess.check_output([exe,'-v' if web else '--version'],stderr=subprocess.STDOUT,text=True).strip().split()[2]
    def launch():
        os.sched_setaffinity(0,{cpus[0]})
        if dirs:(dirs[-1]/'cgroup.procs').write_text(str(os.getpid()))
    seconds,warm=(2,1) if mode=='local' else (30,5)
    dest=out/('%02d_%02d_%s_%s'%(row['block'],row['order'],row['work'],row['case']))
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp,groups(root,row) as dirs:
        sock=Path(tmp)/'service.sock'
        if web:
            (Path(tmp)/'x').write_bytes(payload)
            cfg=Path(tmp)/'study.conf'
            cfg.write_text('daemon off; master_process off; worker_processes 1; error_log stderr; pid worker.pid; events { worker_connections 256; } http { access_log off; keepalive_requests 1000000; server { listen unix:'+str(sock)+'; root '+tmp+'; } }')
            args=[exe,'-p',tmp+'/','-c',str(cfg)]
        else:args=[exe,'--port','0','--unixsocket',str(sock),'--unixsocketperm','700','--save','','--appendonly','no','--dir',tmp]
        proc=subprocess.Popen(args,preexec_fn=launch,stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if sock.exists():break
                time.sleep(.05)
            if not sock.exists() or proc.poll()!=None:raise RuntimeError('service startup')
            if dirs and str(proc.pid) not in (dirs[-1]/'cgroup.procs').read_text().split():raise ValueError('placement')
            os.sched_setaffinity(0,{cpus[1]})
            def stats():return [(p/'cpu.stat').read_text() for p in dirs]
            before=stats()
            data,origin=aio.run(aio.wait_for(bench(str(sock),row,seconds,warm),seconds+warm+20))
            after=stats()
        finally:
            os.sched_setaffinity(0,cpus)
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    with gzip.open(dest/'requests.csv.gz','wt') as f:
        w=csv.writer(f);w.writerow(['rid','scheduled_ns','send_ns','done_ns']);w.writerows(data)
    (dest/'meta.json').write_text(json.dumps(dict(mode=mode,version=version,kernel=platform.release(),seconds=seconds,origin_ns=origin,plan=row,before=before,after=after),indent=2))
    print(dest.name,len(data),flush=True)

if __name__=='__main__':
    mode=sys.argv[1]; root=None
    if mode in ('formal','pilot') and len(sys.argv)==4 and sys.argv[2]=='LEC-069':
        root=sys.argv[3];rows=design()
        if mode=='pilot':
            rows=[r for r in rows[:20] if (r['work'],r['case']) in [('burst','H5'),('burst','S50'),('burst','E5'),('closed','H50'),('get','H5'),('nginx','H5')]]
        elif not Path('pilot/PASS').is_file():raise ValueError('pilot required')
        if not (Path('preflight')/'PASS').is_file():raise ValueError('preflight first')
    elif mode in ['local','preflight']:
        rows=[dict(block=0,order=i,work=w,offset_us=0,split='check',case='free',parent_cpu_max=config('free')[0],child_cpu_max=config('free')[1]) for i,w in enumerate(['burst','closed','get','nginx'])]
    else:raise ValueError('local | preflight | formal LEC-069 SUBTREE')
    out=Path(mode);out.mkdir()
    for row in rows:trial(row,out,root,mode)
