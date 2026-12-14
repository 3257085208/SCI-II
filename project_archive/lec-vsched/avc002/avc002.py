#!/usr/bin/env python3
"""Adaptive-vCAP-002: does TIME STRUCTURE of capacity fluctuation matter at equal mean?
cgroup v2 cpu.max alternation. Measures REAL cpu time, work done, latency percentiles.
"""
import os, sys, time, json, random, statistics, subprocess, threading

CG = "/sys/fs/cgroup/avc002"
DUR = 10.0          # seconds per run
PERIOD_US = 100000  # cpu.max period kept IDENTICAL across all groups (100 ms)
REPS = 5
ARRIVAL_S = 0.010   # 100 req/s
WORK_US = 200       # fixed work per request (us of spin)

def w(path, val):
    with open(os.path.join(CG, path), "w") as f: f.write(val)

def rd_stat():
    d = {}
    with open(os.path.join(CG, "cpu.stat")) as f:
        for line in f:
            k, v = line.split()
            d[k] = int(v)
    return d

# ---------- worker: fixed compute ----------
COMPUTE_SRC = r'''
import time, sys
dur=float(sys.argv[1]); t0=time.monotonic(); n=0
while time.monotonic()-t0 < dur:
    for _ in range(2000): n+=1
print(n)
'''

# ---------- worker: fixed arrival rate latency task ----------
LAT_SRC = r'''
import time, sys, json
dur=float(sys.argv[1]); arr=float(sys.argv[2]); work=float(sys.argv[3])
end=time.monotonic()+dur
t_next=time.monotonic(); lats=[]; missed=0
while True:
    t_next += arr
    now=time.monotonic()
    if t_next > end: break
    if now > t_next + arr:            # behind schedule -> backlog
        missed += int((now-t_next)/arr)
        t_next = now + arr
    else:
        time.sleep(max(0, t_next-now))
    a=time.monotonic()
    w_end=a+work
    while time.monotonic() < w_end: pass
    lats.append((time.monotonic()-a)*1000.0)
print(json.dumps({"lat":lats,"missed":missed}))
'''

def run_one(group, rep):
    # pattern: list of (switch_time_s, quota_pct)
    if group == "A":   pat=[(0,75)];                 sw=None
    elif group == "B": pat=[(0,100),(0.1,50)];       sw=0.1
    elif group == "C": pat=[(0,100),(0.5,50)];       sw=0.5
    elif group == "D": pat=[(0,100),(1.0,50)];       sw=1.0
    elif group == "E": pat=[(0,100),(5.0,50)];       sw=5.0
    else: raise ValueError(group)

    w("cpu.max", f"{PERIOD_US} {PERIOD_US}")   # reset full
    time.sleep(0.15)
    st0 = rd_stat(); t0 = time.monotonic()

    stop = threading.Event()
    def ctrl():
        start = time.monotonic(); cur = None
        while not stop.is_set():
            el = time.monotonic() - start
            if sw is None:
                q = 75
            else:
                q = 100 if (int(el/sw) % 2 == 0) else 50
            if q != cur:
                try: w("cpu.max", f"{int(q*PERIOD_US/100)} {PERIOD_US}")
                except Exception: pass
                cur = q
            time.sleep(0.02)
    th = threading.Thread(target=ctrl, daemon=True); th.start()

    p1 = subprocess.Popen([sys.executable, "-c", COMPUTE_SRC, str(DUR)], stdout=subprocess.PIPE, text=True)
    p2 = subprocess.Popen([sys.executable, "-c", LAT_SRC, str(DUR), str(ARRIVAL_S), str(WORK_US/1e6)],
                          stdout=subprocess.PIPE, text=True)
    for p in (p1, p2):
        with open(os.path.join(CG, "cgroup.procs"), "w") as f: f.write(str(p.pid))
    time.sleep(DUR)
    stop.set(); th.join(timeout=1)
    out1 = p1.communicate(timeout=20)[0].strip()
    out2 = p2.communicate(timeout=20)[0].strip()
    st1 = rd_stat(); wall = time.monotonic() - t0
    try: d2 = json.loads(out2)
    except Exception: d2 = {"lat": [], "missed": -1}

    d_usage = (st1["usage_usec"] - st0["usage_usec"]) / 1e6
    d_thr = (st1["throttled_usec"] - st0["throttled_usec"]) / 1e6
    lats = sorted(d2["lat"])
    def pct(p):
        if not lats: return float('nan')
        i = min(len(lats)-1, int(round(p/100.0*(len(lats)-1))))
        return round(lats[i], 3)
    return dict(group=group, rep=rep, wall_s=round(wall,3),
                actual_cpu_s=round(d_usage,4), actual_cpu_pct=round(100*d_usage/wall,2),
                throttled_s=round(d_thr,4), compute_iters=int(out1 or 0),
                requests=len(lats), missed=int(d2["missed"]),
                p50=pct(50), p95=pct(95), p99=pct(99),
                lat_mean=round(statistics.mean(lats),3) if lats else float('nan'))

def main():
    os.makedirs(CG, exist_ok=True)
    w("cpu.max", f"{PERIOD_US} {PERIOD_US}")
    jobs = [(g, r) for g in "ABCDE" for r in range(1, REPS+1)]
    random.Random(20261213).shuffle(jobs)
    rows = []
    for g, r in jobs:
        row = run_one(g, r); rows.append(row)
        print(json.dumps(row), flush=True)
    # cleanup
    try: w("cpu.max", f"{PERIOD_US} {PERIOD_US}")
    except Exception: pass
    print("DONE")

if __name__ == "__main__":
    main()
