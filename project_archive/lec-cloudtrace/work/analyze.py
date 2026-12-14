"""Analyse the 10-minute trial traces: per-node stats, anomalies, overhead."""
import csv, json, os, statistics, sys

BASE = "/Users/marknkx/Desktop/论文/lec-cloudtrace"
DATA = os.path.join(BASE, "data")
sys.path.insert(0, os.path.join(BASE, "work"))
import remote

def load(path):
    recs, bad = [], 0
    for line in open(path, "rb").read().decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            recs.append(json.loads(line))
        except Exception:
            bad += 1
    return recs, bad

def mono(r):
    """Only records that actually carry a sample timestamp take part in ordering checks."""
    if "t_mono_ns" in r:
        return r["t_mono_ns"]
    if "t_mono_ms" in r:
        return r["t_mono_ms"] * 1e6
    return None

def dt_s(r):
    if r.get("dt_ns") is not None:
        return r["dt_ns"] / 1e9
    if r.get("dt_ms") is not None:
        return r["dt_ms"] / 1e3
    return None

def pct(vals, q):
    if not vals:
        return None
    vals = sorted(vals)
    i = min(len(vals) - 1, max(0, int(round(q * (len(vals) - 1)))))
    return vals[i]

def analyse(nid, impl):
    path = os.path.join(DATA, nid, "trace.jsonl")
    if not os.path.exists(path):
        return {"node": nid, "missing": True}
    recs, bad = load(path)
    meta = next((r for r in recs if r.get("type") == "meta"), {})
    live = [r for r in recs if r.get("type") == "passive"]
    probes = [r for r in recs if r.get("type") == "probe"]
    stop = next((r for r in recs if r.get("type") == "stop"), {})
    notes = [r for r in recs if r.get("type") == "note"]
    ncpu = meta.get("ncpu") or 1
    interval = meta.get("passive_interval_ms", 100)
    elapsed = (stop.get("elapsed_ns") or stop.get("elapsed_ms", 0) * 1e6) / 1e9
    gaps = [(mono(live[i]) - mono(live[i - 1])) / 1e6 for i in range(1, len(live))
            if mono(live[i]) is not None and mono(live[i - 1]) is not None]
    exp = int(round(elapsed * 1000.0 / interval)) if elapsed else 0

    # passive CPU composition
    du = ds = di = dst = 0
    for r in live:
        d = r.get("d_stat") or {}
        du += d.get("user", 0) + d.get("nice", 0)
        ds += d.get("system", 0)
        di += d.get("idle", 0) + d.get("iowait", 0)
        dst += d.get("steal", 0)
    tot_ticks = du + ds + di + dst
    def share(x):
        return round(100.0 * x / tot_ticks, 2) if tot_ticks else None

    psi_some10, psi_full10 = [], []
    for r in live:
        p = r.get("psi") or {}
        if p:
            if "some_avg10" in p:
                psi_some10.append(p["some_avg10"])
            if "full_avg10" in p:
                psi_full10.append(p["full_avg10"])

    ns_iter = []
    for p in probes:
        v = p.get("ns_per_iter")
        if v:
            ns_iter.append(v)
    units = [p.get("units_per_cpu_s") for p in probes if p.get("units_per_cpu_s")]

    # sampler overhead: own thread/CPU time over the run
    if live and "thread_ns" in (live[0].get("self") or {}):
        cpu_own_ns = live[-1]["self"]["thread_ns"] - live[0]["self"]["thread_ns"]
    else:
        t0 = (live[0].get("self") or {}).get("utime_ticks", 0) + (live[0].get("self") or {}).get("stime_ticks", 0)
        t1 = (live[-1].get("self") or {}).get("utime_ticks", 0) + (live[-1].get("self") or {}).get("stime_ticks", 0)
        cpu_own_ns = (t1 - t0) * 10_000_000
    rss = max([(r.get("self") or {}).get("rss_kb") or 0 for r in live] or [0])
    io_w = ((live[-1].get("self") or {}).get("wchar") or 0) - ((live[0].get("self") or {}).get("wchar") or 0) if live else 0

    out = {
        "node": nid, "impl": meta.get("impl"), "arch": meta.get("arch"), "kernel": meta.get("kernel"),
        "ncpu": ncpu, "interval_ms": interval, "precision_ns": meta.get("precision_ns"),
        "cgroup_version": (meta.get("cgroup") or {}).get("version"),
        "quota_cores": (meta.get("cgroup") or {}).get("quota_cores"),
        "elapsed_s": round(elapsed, 1), "samples": len(live), "expected": exp,
        "loss_ratio": round(1 - len(live) / exp, 4) if exp else None,
        "gap_median_ms": round(statistics.median(gaps), 1) if gaps else None,
        "gap_p95_ms": round(pct(gaps, 0.95), 1) if gaps else None,
        "gap_max_ms": round(max(gaps), 1) if gaps else None,
        "bad_lines": bad, "cadence_resync": len(notes),
        "cpu_user_pct": share(du), "cpu_system_pct": share(ds), "cpu_idle_pct": share(di), "cpu_steal_pct": share(dst),
        "psi_some_avg10_mean": round(statistics.mean(psi_some10), 2) if psi_some10 else None,
        "psi_some_avg10_max": round(max(psi_some10), 2) if psi_some10 else None,
        "probes": len(probes),
        "ns_per_iter_median": round(statistics.median(ns_iter), 1) if ns_iter else None,
        "ns_per_iter_cv": round(statistics.pstdev(ns_iter) / statistics.mean(ns_iter), 4) if len(ns_iter) > 1 else None,
        "units_per_cpu_s_median": round(statistics.median(units)) if units else None,
        "duty_reported": stop.get("cpu_duty"),
        "sampler_cpu_pct": round(100.0 * cpu_own_ns / (elapsed * 1e9), 3) if elapsed else None,
        "rss_kb_max": rss, "bytes": os.path.getsize(path), "io_wchar": io_w,
        "digest_unique": len({p.get("digest") for p in probes}),
        "iters_set": sorted({p.get("iters") for p in probes}),
        "stop_present": bool(stop), "write_errors": stop.get("write_errors"),
    }
    # invariants on the long run too
    ts = [mono(r) for r in recs if mono(r) is not None]
    viol = sum(1 for i in range(1, len(ts)) if ts[i] < ts[i - 1])
    out["mono_violations"] = viol
    return out

def main():
    rows = [analyse(nid, remote.NODES[nid]["impl"]) for nid in remote.NODES]
    json.dump(rows, open(os.path.join(DATA, "trial_stats.json"), "w"), ensure_ascii=False, indent=1)
    cols = ["node", "impl", "arch", "kernel", "ncpu", "interval_ms", "precision_ns", "cgroup_version",
            "quota_cores", "elapsed_s", "samples", "expected", "loss_ratio", "gap_median_ms", "gap_p95_ms",
            "gap_max_ms", "bad_lines", "cadence_resync", "cpu_user_pct", "cpu_system_pct", "cpu_idle_pct",
            "cpu_steal_pct", "psi_some_avg10_mean", "psi_some_avg10_max", "probes", "ns_per_iter_median",
            "ns_per_iter_cv", "units_per_cpu_s_median", "duty_reported", "sampler_cpu_pct", "rss_kb_max",
            "bytes", "mono_violations", "digest_unique"]
    with open(os.path.join(DATA, "trial_stats.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    for r in rows:
        print(f'{r["node"]:8s} {str(r.get("impl")):20s} samples={r.get("samples")} loss={r.get("loss_ratio")} '
              f'duty={r.get("duty_reported")} sampler={r.get("sampler_cpu_pct")}% '
              f'steal={r.get("cpu_steal_pct")}% ns/it={r.get("ns_per_iter_median")}')

if __name__ == "__main__":
    main()
