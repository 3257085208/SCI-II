#!/usr/bin/env python3
"""LEC-CloudTrace collector (Python 3.8+).

Append-only JSONL stream: meta -> passive samples -> probe records -> stop.
Every record carries monotonic + realtime timestamps; counter deltas are kept
raw so the analyser, not the collector, decides what they mean.
"""
import argparse, json, os, random, signal, sys, time

SCHEMA = "lec-cloudtrace/1"
KERNEL = "lcg32-v1"
K_A = 1103515245
K_C = 12345
MASK = 0xFFFFFFFF

CLK_TCK = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100


def now_mono():
    return time.monotonic_ns()


def now_real():
    return time.time_ns()


def thread_ns():
    return time.thread_time_ns()


def proc_ns():
    return time.process_time_ns()


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8", "replace")
    except OSError:
        return None


def read_kv(path):
    txt = read_text(path)
    out = {}
    if not txt:
        return out
    for line in txt.splitlines():
        p = line.split()
        if len(p) >= 2:
            try:
                out[p[0].rstrip(":")] = int(p[1])
            except ValueError:
                pass
    return out


def read_stat():
    txt = read_text("/proc/stat")
    if not txt:
        return None
    for line in txt.splitlines():
        if line.startswith("cpu "):
            f = line.split()[1:]
            vals = [int(x) for x in f[:10]]
            while len(vals) < 10:
                vals.append(0)
            return {"user": vals[0], "nice": vals[1], "system": vals[2], "idle": vals[3],
                    "iowait": vals[4], "irq": vals[5], "softirq": vals[6], "steal": vals[7],
                    "guest": vals[8], "guest_nice": vals[9]}
    return None


def read_psi():
    txt = read_text("/proc/pressure/cpu")
    if not txt:
        return None
    out = {}
    for line in txt.splitlines():
        p = line.split()
        if not p:
            continue
        kind = p[0]
        for kv in p[1:]:
            if "=" in kv:
                k, v = kv.split("=", 1)
                try:
                    out[kind + "_" + k] = float(v) if "." in v else int(v)
                except ValueError:
                    pass
    return out or None


def read_cgroup():
    """Quota + counters for the collector's own cgroup (v2 preferred, v1 fallback)."""
    out = {"version": None, "quota_cores": None, "usage_usec": None,
           "nr_throttled": None, "throttled_usec": None, "path": None}
    txt = read_text("/proc/self/cgroup") or ""
    if "0::" in txt:
        out["version"] = "v2"
        out["path"] = txt.strip().split("0::", 1)[1] or "/"
        for base in ("/sys/fs/cgroup" + ("" if out["path"] == "/" else out["path"]), "/sys/fs/cgroup"):
            raw = read_text(os.path.join(base, "cpu.max"))
            if raw:
                raw = raw.strip()
                if raw:
                    parts = raw.split()
                    if parts[0] == "max":
                        out["quota_cores"] = None
                    elif len(parts) == 2 and int(parts[1]) > 0:
                        out["quota_cores"] = round(int(parts[0]) / int(parts[1]), 3)
                    out["quota_raw"] = raw
                    break
        st = read_kv(os.path.join(("/sys/fs/cgroup" + ("" if out["path"] == "/" else out["path"])), "cpu.stat"))
        if not st:
            st = read_kv("/sys/fs/cgroup/cpu.stat")
        out["usage_usec"] = st.get("usage_usec")
        out["nr_throttled"] = st.get("nr_throttled")
        out["throttled_usec"] = st.get("throttled_usec")
    else:
        out["version"] = "v1"
        for line in txt.splitlines():
            if line.startswith("2:"):
                out["path"] = line.split(":", 2)[2]
        q = read_text("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
        p = read_text("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
        try:
            qv = int((q or "").strip()); pv = int((p or "").strip())
            out["quota_raw"] = "%d %d" % (qv, pv)
            out["quota_cores"] = None if qv < 0 else round(qv / pv, 3)
        except (ValueError, ZeroDivisionError):
            pass
        st = read_kv("/sys/fs/cgroup/cpuacct/cpuacct.stat")
        if st:
            out["usage_usec"] = (st.get("user", 0) + st.get("system", 0)) * (1000000 // CLK_TCK)
    return out


def read_self(prev=None):
    out = {}
    st = read_text("/proc/self/stat") or ""
    try:
        # field 14/15 are utime/stime in clock ticks (1-based from comm split workaround)
        rp = st.rindex(")")
        f = st[rp + 2:].split()
        out["self_utime_ticks"] = int(f[11])
        out["self_stime_ticks"] = int(f[12])
    except (ValueError, IndexError):
        out["self_utime_ticks"] = None
        out["self_stime_ticks"] = None
    for line in (read_text("/proc/self/status") or "").splitlines():
        if line.startswith("VmRSS:"):
            try:
                out["rss_kb"] = int(line.split()[1])
            except (IndexError, ValueError):
                pass
            break
    io = read_kv("/proc/self/io")
    out["rchar"] = io.get("rchar")
    out["wchar"] = io.get("wchar")
    out["read_bytes"] = io.get("read_bytes")
    out["write_bytes"] = io.get("write_bytes")
    return out


def kernel_run(iters, state):
    """Deterministic integer kernel; identical semantics in every implementation."""
    s = state & MASK
    acc = 0
    for _ in range(iters):
        s = (s * K_A + K_C) & MASK
        acc = (acc + (s >> 11)) & MASK
    return s, acc, "%08x" % ((s ^ acc) & MASK)


def diff_stat(a, b):
    if a is None or b is None:
        return None
    return {k: b[k] - a[k] for k in a if not k.startswith("_") and k in b}


class Writer:
    """Append-only JSONL writer: one write() per record, fsync every N records."""

    def __init__(self, path, fsync_every=10):
        self.fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        self.n = 0
        self.fsync_every = fsync_every
        self.bytes = 0
        self.errors = []

    def write(self, rec):
        line = (json.dumps(rec, ensure_ascii=False, sort_keys=False) + "\n").encode()
        try:
            os.write(self.fd, line)
            self.bytes += len(line)
            self.n += 1
            if self.n % self.fsync_every == 0:
                os.fsync(self.fd)
            return True
        except OSError as e:
            self.errors.append(str(e))
            return False

    def close(self):
        try:
            os.fsync(self.fd)
        except OSError:
            pass
        os.close(self.fd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", default="unknown")
    ap.add_argument("--outdir", default="/tmp/lec-cloudtrace")
    ap.add_argument("--duration", type=float, default=600.0, help="seconds")
    ap.add_argument("--interval-ms", type=float, default=100.0)
    ap.add_argument("--probe-min", type=float, default=5.0, help="seconds between probes (min)")
    ap.add_argument("--probe-max", type=float, default=15.0, help="seconds between probes (max)")
    ap.add_argument("--iters", type=int, default=200000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--fsync-every", type=int, default=10)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    out_path = os.path.join(args.outdir, "trace.jsonl")
    seed = args.seed or int.from_bytes(os.urandom(8), "big")
    rng = random.Random(seed)
    ncpu = os.cpu_count() or 1

    meta = {
        "type": "meta", "schema": SCHEMA, "node": args.node,
        "host": (read_text("/proc/sys/kernel/hostname") or "").strip(),
        "arch": os.uname().machine, "kernel": os.uname().release,
        "ncpu": ncpu, "clk_tck": CLK_TCK,
        "impl": "python-%s" % sys.version.split()[0],
        "passive_interval_ms": args.interval_ms,
        "probe": {"kernel": KERNEL, "iters": args.iters,
                  "interval_s": [args.probe_min, args.probe_max]},
        "seed": seed, "duration_s": args.duration,
        "cgroup": read_cgroup(),
        "t_start_mono_ns": now_mono(), "t_start_real_ns": now_real(),
        "argv": sys.argv,
    }
    # warm-up probe defines this machine's own reference (never compared across CPUs)
    w0, w1 = now_mono(), thread_ns()
    st, acc, dg = kernel_run(args.iters, 0x12345678)
    w2, w3 = thread_ns(), now_mono()
    meta["reference_probe"] = {"iters": args.iters, "digest": dg, "state": "%08x" % st,
                               "acc": "%08x" % acc, "wall_ns": w2 - w0,
                               "thread_ns": w2 - w1, "end_gap_ns": w3 - w2,
                               "ns_per_iter": round((w2 - w1) / args.iters, 3) if args.iters else None}

    w = Writer(out_path, args.fsync_every)
    w.write(meta)

    stop = {"flag": False}

    def on_sig(signum, frame):
        stop["flag"] = True

    signal.signal(signal.SIGTERM, on_sig)
    signal.signal(signal.SIGINT, on_sig)

    interval_ns = int(args.interval_ms * 1e6)
    t0 = now_mono()
    deadline = t0 + int(args.duration * 1e9)
    next_probe = t0 + int(rng.uniform(args.probe_min, args.probe_max) * 1e9)
    prev_stat = read_stat()
    prev_cg_usage = None
    seq = 0
    probes = 0
    probe_thread_ns_sum = 0
    probe_wall_ns_sum = 0
    next_tick = t0 + interval_ns
    last_stat = prev_stat
    state = 0xC0FFEE01

    while not stop["flag"]:
        now = now_mono()
        if now >= deadline:
            break
        if now < next_tick:
            sleep_ns = next_tick - now
            if sleep_ns > 0:
                time.sleep(min(sleep_ns / 1e9, 0.25))
            continue
        # ---- one passive sample (drift-corrected cadence) ----
        tm, tr = now_mono(), now_real()
        st = read_stat()
        dstat = diff_stat(last_stat, st)
        cg = read_cgroup() if seq % 10 == 0 else None
        rec = {
            "type": "passive", "seq": seq, "t_mono_ns": tm, "t_real_ns": tr,
            "dt_ns": (tm - prev_stat["_ts"]) if prev_stat and "_ts" in prev_stat else None,
            "stat": st, "d_stat": dstat,
            "psi": read_psi(),
            "cgroup": ({"usage_usec": cg["usage_usec"], "nr_throttled": cg["nr_throttled"],
                        "throttled_usec": cg["throttled_usec"], "quota_cores": cg["quota_cores"],
                        "usage_delta_usec": (cg["usage_usec"] - prev_cg_usage)
                        if (cg["usage_usec"] is not None and prev_cg_usage is not None) else None}
                       if cg else None),
            "self": dict(read_self(), thread_ns=thread_ns(), proc_ns=proc_ns()),
        }
        if cg and cg["usage_usec"] is not None:
            prev_cg_usage = cg["usage_usec"]
        w.write(rec)
        seq += 1
        last_stat = dict(st or {}, _ts=tm)
        prev_stat = last_stat
        next_tick += interval_ns
        if next_tick < tm:  # tolerate long stalls: resynchronise instead of bursting
            w.write({"type": "note", "t_real_ns": now_real(), "level": "warn",
                     "msg": "cadence_resync", "lateness_ns": tm - next_tick})
            next_tick = tm + interval_ns
        # ---- randomised active probe, fixed work, measured with thread CPU clock ----
        if now_mono() >= next_probe and not stop["flag"]:
            p0 = now_mono()
            c0, r0 = thread_ns(), proc_ns()
            seed_state = (state + seq) & MASK
            s_out, acc, digest = kernel_run(args.iters, seed_state)
            c1, r1 = thread_ns(), proc_ns()
            p1 = now_mono()
            state = (state * 1664525 + 1013904223) & MASK
            wall = p1 - p0
            thr = c1 - c0
            probe_thread_ns_sum += thr
            probe_wall_ns_sum += wall
            probes += 1
            w.write({"type": "probe", "seq": seq, "t_start_mono_ns": p0, "t_end_mono_ns": p1,
                     "t_start_real_ns": now_real(), "t_end_real_ns": now_real(),
                     "iters": args.iters, "digest": digest, "state_in": "%08x" % seed_state,
                     "wall_ns": wall, "thread_ns": thr, "proc_ns": r1 - r0,
                     "ns_per_iter": round(thr / args.iters, 3) if args.iters else None,
                     "units_per_cpu_s": round(args.iters / (thr / 1e9), 1) if thr > 0 else None,
                     "cpu_share_of_wall": round(thr / wall, 4) if wall > 0 else None})
            next_probe = now_mono() + int(rng.uniform(args.probe_min, args.probe_max) * 1e9)

    elapsed = now_mono() - t0
    final = {
        "type": "stop", "node": args.node, "samples": seq, "probes": probes,
        "elapsed_ns": elapsed, "t_end_mono_ns": now_mono(), "t_end_real_ns": now_real(),
        "probe_thread_ns_sum": probe_thread_ns_sum, "probe_wall_ns_sum": probe_wall_ns_sum,
        "cpu_duty": round(probe_thread_ns_sum / elapsed, 6) if elapsed else None,
        "bytes_written": w.bytes, "write_errors": w.errors,
        "reference_ns_per_iter": meta["reference_probe"]["ns_per_iter"],
        "final_state": "%08x" % state,
    }
    w.write(final)
    w.close()
    print(json.dumps({"node": args.node, "samples": seq, "probes": probes,
                      "elapsed_s": round(elapsed / 1e9, 2), "cpu_duty": final["cpu_duty"],
                      "out": out_path, "bytes": w.bytes}))


if __name__ == "__main__":
    main()
