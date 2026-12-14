#!/usr/bin/env python3
"""cqstudy.py -- loading and metric extraction for cpu-quota-study runs.

Pure standard library (no numpy) so it runs both on the measurement host
and on the analysis workstation.
"""
import array
import csv
import json
import math
import os

THRESHOLDS_MS = [1, 5, 10, 20, 25, 40, 50]


def load_meta(path):
    d = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or "=" not in line:
                continue
            k, v = line.split("=", 1)
            d[k] = v
    for k in ("warmup_ms", "idle_ms", "measure_ms", "iters_per_sample", "cpu",
              "got_cpu", "samples", "target_sample_us"):
        if k in d:
            d[k] = int(d[k])
    for k in ("ns_per_iter",):
        if k in d:
            d[k] = float(d[k])
    for k in ("raw_start", "raw_warm_end", "raw_meas_start", "raw_meas_end",
              "raw_end", "cpu_meas_start", "cpu_meas_end", "work_total",
              "timer_overhead_min_ns", "timer_overhead_avg_ns",
              "timer_overhead_max_ns", "checksum"):
        if k in d:
            d[k] = int(d[k])
    return d


def load_samples(path):
    a = array.array("Q")
    with open(path, "rb") as f:
        a.fromfile(f, os.path.getsize(path) // 8)
    return a


def pct(sorted_vals, q):
    n = len(sorted_vals)
    if n == 0:
        return float("nan")
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def analyse_run(run_dir, meta=None):
    if meta is None:
        meta = load_meta(os.path.join(run_dir, "load.meta"))
    raw = load_samples(os.path.join(run_dir, "load.bin"))
    n = len(raw) // 2
    tr = raw[0::2]
    tc = raw[1::2]
    dw = [tr[i] - tr[i - 1] for i in range(1, n)]
    dc = [tc[i] - tc[i - 1] for i in range(1, n)]
    off = [dw[i] - dc[i] for i in range(len(dw))]
    wall_ns = tr[-1] - tr[0] if n > 1 else 0
    cpu_ns = tc[-1] - tc[0] if n > 1 else 0
    srt = sorted(dw)
    iters = meta["iters_per_sample"]
    res = {
        "samples": n,
        "wall_ms": wall_ns / 1e6,
        "cpu_ms": cpu_ns / 1e6,
        "util": (cpu_ns / wall_ns) if wall_ns else float("nan"),
        "work": n * iters,
        "work_per_s": (n * iters) / (wall_ns / 1e9) if wall_ns else float("nan"),
        "gap_mean_us": (wall_ns / (n - 1) / 1e3) if n > 1 else float("nan"),
        "gap_p50_us": pct(srt, 0.50) / 1e3,
        "gap_p95_us": pct(srt, 0.95) / 1e3,
        "gap_p99_us": pct(srt, 0.99) / 1e3,
        "gap_p999_us": pct(srt, 0.999) / 1e3,
        "gap_max_ms": (srt[-1] / 1e6) if srt else float("nan"),
        "off_max_ms": (max(off) / 1e6) if off else float("nan"),
    }
    for t in THRESHOLDS_MS:
        lim = t * 1e6
        res["n_gap_gt_%dms" % t] = sum(1 for v in dw if v > lim)
        res["n_off_gt_%dms" % t] = sum(1 for v in off if v > lim)
    # stall episodes: consecutive sample intervals whose off-CPU time is > 1 ms;
    # an episode is the sum of its intervals (they are contiguous in wall time)
    thr = 1_000_000
    episodes = []
    cur = 0
    for v in off:
        if v > thr:
            cur += v
        elif cur:
            episodes.append(cur)
            cur = 0
    if cur:
        episodes.append(cur)
    res["stall_episodes"] = len(episodes)
    res["stall_max_ms"] = (max(episodes) / 1e6) if episodes else 0.0
    res["stall_total_ms"] = sum(episodes) / 1e6
    res["stall_mean_ms"] = (sum(episodes) / len(episodes) / 1e6) if episodes else 0.0
    return res, (tr, tc, dw, dc, off)


def stall_events(run_dir, meta=None, thr_ns=1_000_000):
    """Off-CPU episodes longer than thr_ns, in measurement-window time."""
    if meta is None:
        meta = load_meta(os.path.join(run_dir, "load.meta"))
    raw = load_samples(os.path.join(run_dir, "load.bin"))
    n = len(raw) // 2
    tr = raw[0::2]
    tc = raw[1::2]
    ev = []
    t0 = tr[0] if n else 0
    for i in range(1, n):
        dw = tr[i] - tr[i - 1]
        dc = tc[i] - tc[i - 1]
        off = dw - dc
        if off > thr_ns:
            ev.append({"start_ms": (tr[i - 1] - t0) / 1e6,
                       "end_ms": (tr[i] - t0) / 1e6,
                       "dur_ms": off / 1e6,
                       "gap_ms": dw / 1e6})
    return ev


def stall_signature(events):
    """Coarse signature of the recurring stall pattern of one run."""
    if not events:
        return ""
    counts = {}
    for e in events:
        k = int(round(e["dur_ms"]))
        counts[k] = counts.get(k, 0) + 1
    lim = max(5, int(0.08 * len(events)))
    top = sorted(k for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:3] if v >= lim)
    return "/".join(str(k) for k in top)


def stall_phase_metrics(events):
    if not events:
        return {"first_stall_ms": "", "stall_sig": "", "stall_period_med_ms": "",
                "stall_period_cv": "", "n_stall": 0}
    starts = [e["start_ms"] for e in events]
    io = [starts[i] - starts[i - 1] for i in range(1, len(starts))]
    io = [v for v in io if v > 0]
    if not io:
        return {"first_stall_ms": round(starts[0], 3), "stall_sig": stall_signature(events),
                "stall_period_med_ms": "", "stall_period_cv": "", "n_stall": len(events)}
    med = sorted(io)[len(io) // 2]
    mean = sum(io) / len(io)
    var = sum((v - mean) ** 2 for v in io) / len(io)
    cv = (var ** 0.5 / mean) if mean else float("nan")
    return {"first_stall_ms": round(starts[0], 3),
            "stall_sig": stall_signature(events),
            "stall_period_med_ms": round(med, 3),
            "stall_period_cv": round(cv, 3),
            "n_stall": len(events)}


def load_run(run_dir):
    meta = load_meta(os.path.join(run_dir, "load.meta"))
    rj = {}
    p = os.path.join(run_dir, "run.json")
    if os.path.exists(p):
        rj = json.load(open(p))
    return meta, rj


def run_row(run_dir):
    meta, rj = load_run(run_dir)
    spec = rj.get("spec", {})
    m, _ = analyse_run(run_dir, meta)
    def stat_delta(which, field):
        d = rj.get("parent_stat" if which == "p" else "child_stat") or {}
        b, a = d.get("before") or {}, d.get("after") or {}
        if not b or not a:
            return ""
        return a.get(field, 0) - b.get(field, 0)
    def sys_delta(field):
        d = rj.get("proc_stat") or {}
        b, a = d.get("before") or {}, d.get("after") or {}
        if not b or not a or field not in b or field not in a:
            return ""
        return a[field] - b[field]
    row = {
        "run_id": rj.get("run_id", os.path.basename(run_dir.rstrip("/"))),
        "phase": spec.get("phase", ""),
        "case": spec.get("case", ""),
        "order": spec.get("order", ""),
        "rep": spec.get("rep", ""),
        "parent_max": spec.get("parent_max", ""),
        "child_max": spec.get("child_max", ""),
        "warmup_ms": spec.get("warmup_ms", ""),
        "idle_ms": spec.get("idle_ms", ""),
        "measure_ms": spec.get("measure_ms", ""),
        "mode": spec.get("mode", ""),
        "burst_on_ms": spec.get("burst_on_ms", ""),
        "burst_off_ms": spec.get("burst_off_ms", ""),
        "iters": meta.get("iters_per_sample", ""),
        "ns_per_iter": meta.get("ns_per_iter", ""),
        "timer_avg_ns": meta.get("timer_overhead_avg_ns", ""),
        "status": rj.get("status", ""),
        "idle_actual_ms": round((meta.get("raw_meas_start", 0) - meta.get("raw_warm_end", 0)) / 1e6, 3),
        "warmup_actual_ms": round((meta.get("raw_warm_end", 0) - meta.get("raw_start", 0)) / 1e6, 3),
        "ns_per_iter_run": round((m["cpu_ms"] * 1e6) / (m["samples"] * meta.get("iters_per_sample", 1)), 4)
                           if m["samples"] and meta.get("iters_per_sample") else "",
        "parent_periods": stat_delta("p", "nr_periods"),
        "parent_throttled": stat_delta("p", "nr_throttled"),
        "parent_throttled_us": stat_delta("p", "throttled_usec"),
        "parent_usage_us": stat_delta("p", "usage_usec"),
        "child_periods": stat_delta("c", "nr_periods"),
        "child_throttled": stat_delta("c", "nr_throttled"),
        "child_throttled_us": stat_delta("c", "throttled_usec"),
        "child_usage_us": stat_delta("c", "usage_usec"),
        "sys_steal_ticks": sys_delta("steal"),
        "sys_ctxt": sys_delta("ctxt"),
        "sys_user_ticks": sys_delta("user"),
        "sys_system_ticks": sys_delta("system"),
        "sys_idle_ticks": sys_delta("idle"),
    }
    row.update({k: v for k, v in m.items() if k != "samples"})
    row["samples"] = m["samples"]
    try:
        ev = stall_events(run_dir, meta)
        row.update(stall_phase_metrics(ev))
    except Exception:
        pass
    return row


def per_second(run_dir, meta=None):
    meta, rj = load_run(run_dir) if meta is None else (meta, {})
    raw = load_samples(os.path.join(run_dir, "load.bin"))
    n = len(raw) // 2
    tr = raw[0::2]
    tc = raw[1::2]
    if n < 2:
        return []
    t0 = tr[0]
    iters = meta["iters_per_sample"]
    buckets = {}
    for i in range(n):
        s = int((tr[i] - t0) // 1_000_000_000)
        b = buckets.get(s)
        if b is None:
            buckets[s] = b = [0, 0, 0, 0]
        b[0] += 1
        b[1] += iters
    for i in range(1, n):
        s = int((tr[i] - t0) // 1_000_000_000)
        buckets[s][2] += tc[i] - tc[i - 1]
        buckets[s][3] += tr[i] - tr[i - 1]
    out = []
    for s in sorted(buckets):
        c, w, cpu, wall = buckets[s]
        out.append({"sec": s, "samples": c, "work": w,
                    "cpu_ms": cpu / 1e6, "wall_ms": wall / 1e6,
                    "util": (cpu / wall) if wall else 0.0})
    return out
