#!/usr/bin/env python3
"""loadgen.py -- open-loop loopback request generator (Phase 11).

Requests are scheduled at fixed absolute times (open loop), independent of
server completion, so throttling shows up as queueing latency instead of
being hidden by a closed-loop generator.
"""
import argparse
import csv
import os
import queue
import socket
import struct
import sys
import threading
import time


def worker(port, q, out, timeout_s, stop):
    while True:
        try:
            idx, due = q.get(timeout=0.2)
        except queue.Empty:
            if stop.is_set() and q.empty():
                return
            continue
        if idx is None:
            return
        now = time.monotonic()
        if due > now:
            time.sleep(min(due - now, 0.05))
        t_send = time.monotonic()
        status = 'ok'
        t_done = None
        try:
            s = socket.create_connection(('127.0.0.1', port), timeout=timeout_s)
            s.sendall(struct.pack('<Q', idx))
            data = b''
            while len(data) < 8:
                chunk = s.recv(8 - len(data))
                if not chunk:
                    break
                data += chunk
            s.close()
            t_done = time.monotonic()
            if len(data) != 8:
                status = 'short'
        except socket.timeout:
            status = 'timeout'
        except OSError as e:
            status = 'error'
        t_end = t_done if t_done else time.monotonic()
        out.append((idx, (due - q.t0) * 1000.0, (t_send - q.t0) * 1000.0,
                    (t_end - q.t0) * 1000.0, (t_end - due) * 1000.0, status))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=9101)
    ap.add_argument('--rate', type=float, required=True)
    ap.add_argument('--duration', type=float, default=20)
    ap.add_argument('--timeout-ms', type=float, default=200)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--out', required=True)
    ap.add_argument('--cpu', type=int, default=1)
    args = ap.parse_args()
    try:
        os.sched_setaffinity(0, {args.cpu})
    except OSError:
        pass
    q = queue.Queue(); q.t0 = time.monotonic()
    out = []
    stop = threading.Event()
    threads = [threading.Thread(target=worker, args=(args.port, q, out, args.timeout_ms / 1000.0, stop), daemon=True)
               for _ in range(args.workers)]
    for t in threads: t.start()
    n = int(args.rate * args.duration)
    t0 = q.t0
    for i in range(n):
        due = t0 + i / args.rate
        now = time.monotonic()
        if due > now:
            time.sleep(due - now)
        q.put((i, due))
    while not q.empty():
        time.sleep(0.01)
    stop.set()
    for _ in threads: q.put((None, 0))
    for t in threads: t.join(timeout=2)
    out.sort()
    with open(args.out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['idx', 'planned_ms', 'sent_ms', 'done_ms', 'latency_ms', 'status'])
        for row in out:
            w.writerow([row[0], '%.3f' % row[1], '%.3f' % row[2], '%.3f' % row[3], '%.3f' % row[4], row[5]])
    lat = sorted(r[4] for r in out if r[5] == 'ok')
    def pct(qq):
        return lat[min(len(lat) - 1, int(qq * len(lat)))] if lat else float('nan')
    print('sent=%d ok=%d timeout=%d p50=%.1f p99=%.1f max=%.1f'
          % (len(out), len(lat), sum(1 for r in out if r[5] != 'ok'), pct(0.5), pct(0.99), lat[-1] if lat else 0))


if __name__ == '__main__':
    main()
