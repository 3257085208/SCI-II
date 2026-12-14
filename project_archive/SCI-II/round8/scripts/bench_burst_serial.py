#!/usr/bin/env python3
"""bench_burst.py -- open-loop bursty client with scheduled arrivals (no coordinated omission)."""
import argparse, csv, socket, time

def resp(*args):
    out = b'*%d\r\n' % len(args)
    for a in args:
        if isinstance(a, str): a = a.encode()
        out += b'$%d\r\n%s\r\n' % (len(a), a)
    return out
def read_reply(f):
    line = f.readline()
    if not line: raise ConnectionError('eof')
    return line

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=6399)
    ap.add_argument('--rate-avg', type=float, required=True)
    ap.add_argument('--period-ms', type=float, default=200); ap.add_argument('--active-ms', type=float, default=40)
    ap.add_argument('--warm', type=float, default=5); ap.add_argument('--duration', type=float, default=30)
    ap.add_argument('--mode', default='lua'); ap.add_argument('--lua-iters', type=int, default=10000)
    ap.add_argument('--phase-seed', type=int, default=1)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meta', default='')
    args = ap.parse_args()
    s = socket.create_connection((args.host, args.port), timeout=10)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    f = s.makefile('rb')
    s.sendall(resp('SET','k','v')); read_reply(f)
    script = 'local t=0 for i=1,%d do t=t+i end return t' % args.lua_iters
    s.sendall(resp('SCRIPT','LOAD',script)); line = read_reply(f)
    sha = f.readline().strip().decode() if line.startswith(b'$') else None
    rnd = __import__('random').Random(args.phase_seed)
    period = args.period_ms/1000.0; active = args.active_ms/1000.0
    per_burst = max(1, int(round(args.rate_avg * period)))
    # burst start offsets across the whole window (warm + measure), fixed phase
    phase0 = rnd.random()*period
    n_total = int((args.warm+args.duration)/period)+2
    sched = []
    for k in range(n_total):
        bs = phase0 + k*period
        for j in range(per_burst):
            t = bs + (j+0.5)*active/per_burst
            sched.append(t)
    sched.sort()
    t0 = time.monotonic()
    rows = []
    for st in sched:
        if st < 0: continue
        if st > args.warm + args.duration: break
        now = time.monotonic()-t0
        if st > now: time.sleep(st-now)
        send = time.monotonic()-t0
        s.sendall(resp('EVALSHA', sha, '0')); rd = read_reply(f)
        done = time.monotonic()-t0
        if st >= args.warm:
            rows.append((int(st*1e9), int(send*1e9), int(done*1e9), rd[:1].decode(errors='replace')))
    with open(args.out,'w',newline='') as fh:
        w = csv.writer(fh); w.writerow(['scheduled_ns','send_ns','done_ns','status']); w.writerows(rows)
    if args.meta:
        import json
        json.dump({'planned': len(rows), 'completed': len(rows), 'pattern': 'burst-serial',
                   'rate_avg': args.rate_avg, 'period_ms': args.period_ms, 'active_ms': args.active_ms,
                   'lua_iters': args.lua_iters, 'seed': args.phase_seed}, open(args.meta,'w'), indent=1)
    print('sent', len(rows), 'rate_avg', args.rate_avg, 'per_burst', per_burst)

if __name__ == '__main__':
    main()