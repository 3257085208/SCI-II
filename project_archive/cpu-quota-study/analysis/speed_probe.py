#!/usr/bin/env python3
"""speed_probe.py -- effective per-iteration cost (guest CPU speed) over time."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cqstudy import load_meta, load_samples, pct

for prefix in sys.argv[1:]:
    m = load_meta(prefix + ".meta")
    raw = load_samples(prefix + ".bin")
    n = len(raw) // 2
    tr = raw[0::2]; tc = raw[1::2]
    it = m["iters_per_sample"]
    vals = [(tc[i]-tc[i-1]) / it for i in range(1, n) if (tc[i]-tc[i-1]) > 0]
    s = sorted(vals)
    print("%s n=%d calib=%.3f ns/iter  in-run: p1=%.3f p50=%.3f p99=%.3f mean=%.3f" % (
        os.path.basename(prefix), n, m["ns_per_iter"], pct(s,0.01), pct(s,0.5), pct(s,0.99), sum(vals)/len(vals)))
    # per second mean
    t0 = tr[0]; acc = {}
    for i in range(1, n):
        sec = int((tr[i]-t0)//1_000_000_000)
        acc.setdefault(sec, []).append((tc[i]-tc[i-1]) / it)
    print("   per-sec mean ns/iter: " + " ".join("%.2f" % (sum(v)/len(v)) for k, v in sorted(acc.items())))
