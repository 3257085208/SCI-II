#!/usr/bin/env python3
"""parse_trace.py -- extract off-CPU intervals for the workload from a sched_switch trace."""
import json, os, re, sys

def parse(path, pid):
    out = []
    off = None
    for line in open(path, errors='replace'):
        m = re.search(r'\s(\d+\.\d+): sched_switch:.*prev_pid=(\d+).*next_pid=(\d+)', line)
        if not m: continue
        t = float(m.group(1)); prev = int(m.group(2)); nxt = int(m.group(3))
        if prev == pid and off is None:
            off = t
        elif nxt == pid and off is not None:
            out.append((off, t, (t-off)*1000.0)); off = None
    return out

if __name__ == '__main__':
    path, pid = sys.argv[1], int(sys.argv[2])
    iv = [x for x in parse(path, pid) if x[2] > 5.0]
    print('intervals >5ms:', len(iv))
    for a,b,d in iv[:20]:
        print('  start %.6f dur %.2f ms  end%%50=%.2f end%%100=%.2f' % (a, d, (b*1000)%50, (b*1000)%100))
    if iv:
        import statistics
        print('max %.2f median %.2f' % (max(x[2] for x in iv), statistics.median(x[2] for x in iv)))
