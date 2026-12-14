#!/usr/bin/env python3
"""bench_closed.py -- closed-loop client with N concurrent workers."""
import argparse, csv, socket, threading, time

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
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--warm', type=float, default=5); ap.add_argument('--duration', type=float, default=30)
    ap.add_argument('--mode', default='lua'); ap.add_argument('--lua-iters', type=int, default=200)
    ap.add_argument('--out', required=True)
    ap.add_argument('--meta', default='')
    args = ap.parse_args()
    script = 'local t=0 for i=1,%d do t=t+i end return t' % args.lua_iters
    stop = time.monotonic() + args.warm + args.duration
    t_start = time.monotonic()
    rows = []
    lock = threading.Lock()
    def worker(wid):
        s = socket.create_connection((args.host, args.port), timeout=10)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        f = s.makefile('rb')
        s.sendall(resp('SCRIPT','LOAD',script)); line = read_reply(f)
        sha = f.readline().strip().decode() if line.startswith(b'$') else None
        local = []
        while time.monotonic() < stop:
            t0 = time.monotonic()
            s.sendall(resp('EVALSHA', sha, '0')); rd = read_reply(f)
            t1 = time.monotonic()
            if t0 - t_start >= args.warm:
                local.append((int((t0-t_start)*1e9), int((t1-t_start)*1e9)))
        with lock: rows.extend(local)
    ths = [threading.Thread(target=worker, args=(i,)) for i in range(args.workers)]
    for t in ths: t.start()
    for t in ths: t.join()
    rows.sort()
    with open(args.out,'w',newline='') as fh:
        w = csv.writer(fh); w.writerow(['send_ns','done_ns']); w.writerows(rows)
    if args.meta:
        import json
        json.dump({'pattern':'closed','workers':args.workers,'planned':len(rows),'completed':len(rows),
                   'lua_iters':args.lua_iters,'warm':args.warm,'duration':args.duration}, open(args.meta,'w'), indent=1)
    print('requests', len(rows), 'workers', args.workers)

if __name__ == '__main__':
    main()