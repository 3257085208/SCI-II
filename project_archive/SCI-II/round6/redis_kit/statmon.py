#!/usr/bin/env python3
"""statmon.py -- 1 ms cpu.stat sampler for a Redis trial (parent, child, duration, out)."""
import sys, time
p, c, out, dur = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
def rd(x):
    d = {}
    for l in open(x + '/cpu.stat'):
        k, v = l.split(); d[k] = int(v)
    return d
t0 = time.monotonic_ns()
rows = ['t_ns,p_periods,p_throttled,p_usec,c_periods,c_throttled,c_usec']
while (time.monotonic_ns() - t0)/1e9 < dur + 2:
    ps = rd(p); cs = rd(c); t = time.monotonic_ns() - t0
    rows.append('%d,%d,%d,%d,%d,%d,%d' % (t, ps['nr_periods'], ps['nr_throttled'], ps['throttled_usec'], cs['nr_periods'], cs['nr_throttled'], cs['throttled_usec']))
    time.sleep(0.001)
open(out, 'w').write('\n'.join(rows) + '\n')