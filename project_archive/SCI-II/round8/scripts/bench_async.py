#!/usr/bin/env python3
"""bench_async.py -- truly asynchronous open-loop Redis client.

Design:
  * schedule generator (deterministic, seeded) -> list of scheduled_ns
  * dispatcher: sleeps to each scheduled time, assigns the request to the next
    connection (round robin), never waits for that request's response
  * per-connection pipeline sender + FIFO response reader
  * in-flight cap per connection: when full, the dispatcher waits and records it
"""
import argparse, asyncio, csv, json, math, random, socket, time

def resp(*args):
    out = b'*%d\r\n' % len(args)
    for a in args:
        if isinstance(a, str): a = a.encode()
        out += b'$%d\r\n%s\r\n' % (len(a), a)
    return out

def schedule_burst(rate_avg, period_ms, active_ms, warm, duration, seed):
    period = period_ms/1000.0; active = active_ms/1000.0
    per_burst = max(1, int(round(rate_avg*period)))
    rnd = random.Random(seed)
    phase0 = rnd.random()*period
    out = []
    k = 0
    while True:
        base = phase0 + k*period
        if base > warm+duration: break
        for j in range(per_burst):
            t = base + (j+0.5)*active/per_burst
            if t <= warm+duration: out.append(t)
        k += 1
    return sorted(out)

def schedule_poisson(rate_avg, warm, duration, seed):
    rnd = random.Random(seed)
    out=[]; t=0.0
    while t <= warm+duration:
        t += rnd.expovariate(rate_avg)
        if t <= warm+duration: out.append(t)
    return out

def schedule_fixed(rate_avg, warm, duration, seed):
    n=int(rate_avg*(warm+duration)); return [(i+0.5)/rate_avg for i in range(n)]

class Conn:
    def __init__(self, idx, host, port, sha):
        self.idx=idx; self.host=host; self.port=port; self.sha=sha
        self.reader=None; self.writer=None; self.op='lua'
        self.sent=[]   # FIFO of (rid, dispatch_start_ns, send_ns)
        self.records=[]  # per-request results
        self.pending=0
        self.cv=None
    async def connect(self):
        self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
        self.writer.transport.get_extra_info('socket').setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.cv = asyncio.Event()
    async def reader_task(self, done_evt, duration_ns):
        while True:
            try:
                line = await self.reader.readline()
            except Exception:
                break
            if not line: break
            now = time.monotonic_ns()
            if self.sent:
                rid, disp, send = self.sent.pop(0)
                self.pending -= 1
                self.records.append((rid, self.idx, disp, send, now, line[:1].decode(errors='replace')))
            if done_evt.is_set() and not self.sent and self.pending==0:
                break
    async def send(self, rid, dispatch_start_ns):
        if self.op == 'get': self.writer.write(resp('GET','k'))
        elif self.op == 'hgetall': self.writer.write(resp('HGETALL','h'))
        else: self.writer.write(resp('EVALSHA', self.sha, '0'))
        await self.writer.drain()
        send_ns = time.monotonic_ns()
        self.sent.append((rid, dispatch_start_ns, send_ns))
        self.pending += 1

async def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--host',default='127.0.0.1'); ap.add_argument('--port',type=int,default=6399)
    ap.add_argument('--rate-avg',type=float,required=True)
    ap.add_argument('--pattern',default='burst',choices=['burst','poisson','fixed'])
    ap.add_argument('--period-ms',type=float,default=200); ap.add_argument('--active-ms',type=float,default=40)
    ap.add_argument('--warm',type=float,default=5); ap.add_argument('--duration',type=float,default=30)
    ap.add_argument('--conns',type=int,default=16); ap.add_argument('--max-inflight',type=int,default=64)
    ap.add_argument('--lua-iters',type=int,default=10000); ap.add_argument('--op',default='lua',choices=['lua','get','hgetall']); ap.add_argument('--seed',type=int,default=1)
    ap.add_argument('--out',required=True); ap.add_argument('--meta',default='')
    a=ap.parse_args()
    if a.pattern=='burst': sched=schedule_burst(a.rate_avg,a.period_ms,a.active_ms,a.warm,a.duration,a.seed)
    elif a.pattern=='poisson': sched=schedule_poisson(a.rate_avg,a.warm,a.duration,a.seed)
    else: sched=schedule_fixed(a.rate_avg,a.warm,a.duration,a.seed)
    # load script
    probe_r, probe_w = await asyncio.open_connection(a.host,a.port)
    script='local t=0 for i=1,%d do t=t+i end return t'%a.lua_iters
    if a.op == 'get':
        probe_w.write(resp('SET','k','v')); await probe_w.drain(); await probe_r.readline()
    if a.op == 'hgetall':
        probe_w.write(resp('HSET','h','f','v')); await probe_w.drain(); await probe_r.readline()
    probe_w.write(resp('SCRIPT','LOAD',script)); await probe_w.drain()
    line=await probe_r.readline(); sha=(await probe_r.readline()).strip().decode() if line.startswith(b'$') else None
    probe_w.close()
    conns=[Conn(i,a.host,a.port,sha) for i in range(a.conns)]
    for c in conns: c.op=a.op
    for c in conns: await c.connect()
    t0=time.monotonic_ns()
    done_evt=asyncio.Event()
    rts=[asyncio.create_task(c.reader_task(done_evt,int((a.warm+a.duration)*1e9))) for c in conns]
    blocked=[]; blocked_n=0
    rr=0
    for i,st in enumerate(sched):
        target=t0+int(st*1e9)
        now=time.monotonic_ns()
        if target>now: await asyncio.sleep((target-now)/1e9)
        disp=time.monotonic_ns()
        c=conns[rr%a.conns]; rr+=1
        while c.pending>=a.max_inflight:
            blocked_n+=1
            blocked.append((i, disp, time.monotonic_ns()))
            await asyncio.sleep(0.0002)
        await c.send(i, disp)
    end=t0+int((a.warm+a.duration)*1e9)
    while time.monotonic_ns()<end: await asyncio.sleep(0.005)
    # drain: wait until all replies received (or timeout)
    deadline=time.monotonic_ns()+int(5e9)
    while any(c.pending>0 for c in conns) and time.monotonic_ns()<deadline:
        await asyncio.sleep(0.005)
    drain_end=time.monotonic_ns()
    done_evt.set()
    for t in rts: t.cancel()
    for c in conns:
        try: c.writer.close()
        except Exception: pass
    rows=[]
    for c in conns:
        for (rid,ci,disp,send,done,st) in c.records:
            rows.append((rid,ci,disp,send,done,st))
    rows.sort()
    with open(a.out,'w',newline='') as f:
        w=csv.writer(f); w.writerow(['rid','conn','dispatch_start_ns','send_ns','done_ns','status'])
        for r in rows: w.writerow(r)
    meta={'pattern':a.pattern,'rate_avg':a.rate_avg,'period_ms':a.period_ms,'active_ms':a.active_ms,
          'warm':a.warm,'duration':a.duration,'conns':a.conns,'lua_iters':a.lua_iters,'seed':a.seed,
          'planned':len(sched),'completed':len(rows),'blocked_events':blocked_n,
          'drain_s':(drain_end-end)/1e9,'t0_ns':t0,'end_ns':end,'t0_wall':time.time()}
    if a.meta: json.dump(meta,open(a.meta,'w'),indent=1)
    print(json.dumps({k:meta[k] for k in ('planned','completed','blocked_events','drain_s')}))

if __name__=='__main__': asyncio.run(main())