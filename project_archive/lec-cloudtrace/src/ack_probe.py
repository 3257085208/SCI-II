import json, sys, time
KA, KC, MASK = 1103515245, 12345, 0xFFFFFFFF
def kernel(n, s):
    s &= MASK; acc = 0
    for _ in range(n):
        s = (s * KA + KC) & MASK
        acc = (acc + (s >> 11)) & MASK
    return s, acc, "%08x" % ((s ^ acc) & MASK)
def stat_cpu():
    with open("/proc/stat") as f:
        l = f.readline().split()
    v = [int(x) for x in l[1:11]]
    return v[0], v[2], v[3], v[7]

def self_cpu_ns():
    with open("/proc/self/stat") as f:
        t = f.read()
    f = t[t.rindex(")") + 2:].split()
    return (int(f[11]) + int(f[12])) * (10**9 // 100)
mode = sys.argv[1]
if mode == "kernel":
    n = int(sys.argv[2]); seed = int(sys.argv[3], 0); reps = int(sys.argv[4])
    out = []
    for _ in range(reps):
        t0, c0 = time.monotonic_ns(), time.thread_time_ns()
        st, acc, dg = kernel(n, seed)
        c1, t1 = time.thread_time_ns(), time.monotonic_ns()
        out.append({"digest": dg, "iters": n, "thread_ns": c1 - c0, "wall_ns": t1 - t0})
    print(json.dumps({"impl": "python", "arch": __import__("platform").machine(), "runs": out}))
elif mode == "busy":
    secs = float(sys.argv[2])
    c0, w0, p0 = time.thread_time_ns(), time.monotonic_ns(), self_cpu_ns()
    u0, sy0, id0, st0 = stat_cpu()
    s = 0x1234; n = 0
    while time.monotonic_ns() - w0 < int(secs * 1e9):
        s, acc, _ = kernel(20000, s)
        n += 20000
    w1, c1, p1 = time.monotonic_ns(), time.thread_time_ns(), self_cpu_ns()
    u1, sy1, id1, st1 = stat_cpu()
    print(json.dumps({"impl": "python", "secs": secs, "iters": n,
                      "thread_ns": c1 - c0, "wall_ns": w1 - w0, "proc_cpu_ns": p1 - p0,
                      "ratio_thread_wall": (c1 - c0) / (w1 - w0),
                      "ratio_proc_thread": (p1 - p0) / (c1 - c0) if c1 > c0 else None,
                      "d_user": u1 - u0, "d_system": sy1 - sy0, "d_idle": id1 - id0,
                      "d_steal": st1 - st0, "d_total": (u1-u0)+(sy1-sy0)+(id1-id0)+(st1-st0)}))
