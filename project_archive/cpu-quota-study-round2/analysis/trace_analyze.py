#!/usr/bin/env python3
"""trace_analyze.py -- cross-check workload timestamps against sched_switch."""
import array
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from patterns import load, stalls_of  # noqa: E402

LINE = re.compile(r'\s*(\S+)-(\d+)\s+\[(\d+)\]\s+\S+\s+(\d+\.\d+):\s+sched_switch:.*prev_pid=(\d+).*next_pid=(\d+)')


def main():
    rd = sys.argv[1]
    meta = json.load(open(os.path.join(rd, 'trace_run.json')))
    pid = meta['pid']
    off = meta['mono_minus_raw_start_ns']
    gaps = []
    t_off = None
    for line in open(os.path.join(rd, 'trace.txt')):
        if line.startswith('#'):
            continue
        m = LINE.search(line)
        if not m:
            continue
        t = float(m.group(4))
        prev, nxt = int(m.group(5)), int(m.group(6))
        if prev == pid:
            t_off = t
        elif nxt == pid and t_off is not None:
            gaps.append((t_off, t, (t - t_off) * 1000.0))
            t_off = None
    # trace timestamps are CLOCK_MONOTONIC; workload uses MONOTONIC_RAW
    raw_gaps = [(a - off / 1e9, b - off / 1e9, d) for a, b, d in gaps]
    _, tr, tc, mk = load(rd)
    ev = stalls_of(tr, tc)
    # workload times are relative to the first sample; trace times are absolute
    t0 = tr[0] / 1e9
    wst = [(t0 + e['start'] / 1000.0, t0 + e['end'] / 1000.0, e['dur']) for e in ev]
    big = [g for g in raw_gaps if g[2] > 1.0]
    print('trace off-CPU >1ms:', len(big), 'workload stalls:', len(ev))
    print('trace first 6:', ['%.2f' % g[2] for g in big[:6]])
    print('workload first 6:', ['%.2f' % e['dur'] for e in ev[:6]])
    import statistics
    if big and ev:
        print('trace max %.2f ms, workload max %.2f ms' % (max(g[2] for g in big), max(e['dur'] for e in ev)))
        print('trace median %.2f, workload median %.2f' % (statistics.median([g[2] for g in big]),
                                                             statistics.median([e['dur'] for e in ev])))
    json.dump({'trace_gaps_gt1ms': [round(g[2], 3) for g in big],
               'workload_stalls_ms': [round(e['dur'], 3) for e in ev]},
              open(os.path.join(rd, 'trace_compare.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
