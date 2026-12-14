#!/usr/bin/env python3
"""stall_pattern.py -- print the stall episode pattern of selected runs."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cqstudy import load_meta, stall_events, load_samples

raw = sys.argv[1]
want = sys.argv[2] if len(sys.argv) > 2 else ""
for d in sorted(os.listdir(raw)):
    rd = os.path.join(raw, d)
    if not os.path.isdir(rd) or not os.path.exists(os.path.join(rd, "load.meta")):
        continue
    m = load_meta(os.path.join(rd, "load.meta"))
    if want and want != m.get("label"):
        continue
    ev = stall_events(rd, m)
    print("%s case=%s n_stall=%d" % (d, m.get("label"), len(ev)))
    print("   first 12: " + " ".join("%.1f/%.1f" % (e["start_ms"], e["dur_ms"]) for e in ev[:12]))
    if len(ev) > 12:
        print("   last  6: " + " ".join("%.1f/%.1f" % (e["start_ms"], e["dur_ms"]) for e in ev[-6:]))
