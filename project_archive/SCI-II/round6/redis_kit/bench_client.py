#!/usr/bin/env python3
"""bench_client.py -- fixed-rate (open-loop) Redis client with per-request timestamps.

Usage:
  python3 bench_client.py --host 127.0.0.1 --port 6379 --rate 2000 --duration 30 \
      --mode get --out requests.csv

Every request records send_ns and done_ns on the same monotonic clock, so latency
includes queueing at the server (no coordinated omission).  The client never
sleeps after a request: it waits until the next scheduled send time, so a slow
server cannot reduce the offered load.
"""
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
    ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=6379)
    ap.add_argument('--rate', type=float, required=True); ap.add_argument('--duration', type=float, required=True)
    ap.add_argument('--mode', default='get', choices=['get','set','mget','lua'])
    ap.add_argument('--key-space', type=int, default=1000)
    ap.add_argument('--lua-iters', type=int, default=200)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    s = socket.create_connection((args.host, args.port), timeout=5)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    f = s.makefile('rb')
    # preload keys
    for i in range(args.key_space):
        s.sendall(resp('SET', 'k%d' % i, 'v%d' % i)); read_reply(f)
    if args.mode == 'lua':
        script = "local t=0 for i=1,%d do t=t+i end return t" % args.lua_iters
        sha = None
        s.sendall(resp('SCRIPT','LOAD',script)); line = read_reply(f)
        if line.startswith(b'$'): sha = f.readline().strip().decode()
    interval = 1.0/args.rate
    t0 = time.monotonic_ns()
    n = int(args.rate*args.duration)
    rows = []
    for i in range(n):
        target = t0 + int(i*interval*1e9)
        now = time.monotonic_ns()
        if now < target: time.sleep((target-now)/1e9)
        send = time.monotonic_ns()
        k = 'k%d' % (i % args.key_space)
        if args.mode == 'get': s.sendall(resp('GET', k)); rd = read_reply(f)
        elif args.mode == 'set': s.sendall(resp('SET', k, 'v%d' % i)); rd = read_reply(f)
        elif args.mode == 'mget': s.sendall(resp('MGET', k, 'k%d' % ((i+1)%args.key_space), 'k%d' % ((i+2)%args.key_space))); rd = read_reply(f)
        else: s.sendall(resp('EVALSHA', sha, '0')); rd = read_reply(f)
        done = time.monotonic_ns()
        rows.append((i, send, done, done-send, rd[:1].decode(errors='replace')))
    with open(args.out,'w',newline='') as fh:
        w = csv.writer(fh); w.writerow(['i','send_ns','done_ns','latency_ns','reply'])
        w.writerows(rows)
    print('sent', n, 'rate', args.rate, 'mode', args.mode)

if __name__ == '__main__':
    main()