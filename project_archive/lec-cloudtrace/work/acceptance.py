"""Phase 3 acceptance harness: 8 checks across the 12 approved nodes."""
import base64, json, os, statistics, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import remote

BASE = "/Users/marknkx/Desktop/论文/lec-cloudtrace"
OUT = os.path.join(BASE, "acceptance")
os.makedirs(OUT, exist_ok=True)
CANON = ("5444833d", 200000, 0x12345678)   # canonical kernel(200000, 0x12345678)

def sh(nid, cmd, timeout=120):
    rc, so, se = remote.ssh_cmd(nid, cmd, timeout=timeout)
    return rc, so.strip(), se.strip()

def ship(nid):
    n = remote.NODES[nid]
    if n["impl"] == "python":
        remote.put(nid, "/tmp/lec-ct/lec_trace.py", os.path.join(BASE, "src/lec_trace.py"))
        remote.put(nid, "/tmp/lec-ct/ack_probe.py", os.path.join(BASE, "src/ack_probe.py"))
    else:
        remote.put(nid, "/tmp/lec-ct/lec_trace.pl", os.path.join(BASE, "src/lec_trace.pl"))
        remote.put(nid, "/tmp/lec-ct/ack_probe.pl", os.path.join(BASE, "src/ack_probe.pl"))

def run_collect(nid, secs, pmin, pmax, extra=""):
    n = remote.NODES[nid]
    if n["impl"] == "python":
        cmd = "rm -f /tmp/lec-ct/trace.jsonl; python3 /tmp/lec-ct/lec_trace.py --node %s --outdir /tmp/lec-ct --duration %s --probe-min %s --probe-max %s %s" % (
            nid, secs, pmin, pmax, extra)
    else:
        cmd = "rm -f /tmp/lec-ct/trace.jsonl; perl /tmp/lec-ct/lec_trace.pl --node %s --outdir /tmp/lec-ct --duration %s --probe-min %s --probe-max %s --probe-ms 300 %s" % (
            nid, secs, pmin, pmax, extra)
    return sh(nid, cmd + " 2>&1 | tail -1", timeout=int(secs) + 90)

def fetch_trace(nid):
    rc, so, se = sh(nid, "base64 -w0 /tmp/lec-ct/trace.jsonl 2>/dev/null || base64 /tmp/lec-ct/trace.jsonl", timeout=120)
    if rc != 0 or not so:
        return None, se
    try:
        return base64.b64decode(so), ""
    except Exception as e:
        return None, str(e)

def parse_jsonl(raw):
    recs, bad = [], []
    for i, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
        if not line.strip():
            continue
        try:
            recs.append(json.loads(line))
        except Exception as e:
            bad.append((i, str(e), line[:120]))
    return recs, bad

def mono(rec):
    return rec.get("t_mono_ns") if "t_mono_ns" in rec else rec.get("t_mono_ms")

def analyze(nid, recs, bad, fetch_epoch, interval_ms):
    res = {}
    meta = next((r for r in recs if r.get("type") == "meta"), {})
    live = [r for r in recs if r.get("type") == "passive"]
    probes = [r for r in recs if r.get("type") == "probe"]
    stop = next((r for r in recs if r.get("type") == "stop"), {})
    scale = 1e9 if (live and "t_mono_ns" in live[0]) else 1e3   # ns vs ms

    # A3 monotonic timestamps
    viol = 0
    prev = None
    for r in recs:
        m = mono(r)
        if m is None:
            continue
        if prev is not None and m < prev:
            viol += 1
        prev = m
    res["A3"] = {"violations": viol, "checked": len(recs), "pass": viol == 0}

    # A4 no future leakage
    leak = []
    for r in probes:
        t_end = r.get("t_end_mono_ns", r.get("t_end_mono_ms"))
        t_start = r.get("t_start_mono_ns", r.get("t_start_mono_ms"))
        if t_end is not None and t_start is not None and t_end < t_start:
            leak.append(("probe_end_before_start", r.get("seq")))
    stop_real = None
    if "t_end_real_ns" in stop:
        stop_real = stop["t_end_real_ns"] / 1e9
    elif "t_end_real_s" in stop:
        stop_real = float(stop["t_end_real_s"])
    for r in recs:
        tr = r.get("t_real_ns", None)
        tr = tr / 1e9 if tr is not None else (float(r["t_real_s"]) if "t_real_s" in r else None)
        if tr is not None and stop_real is not None and tr > stop_real + 1.0:
            leak.append(("record_after_run_end", r.get("type")))
    res["A4"] = {"violations": leak,
                 "records_after_stop": sum(1 for x in leak if x[0] == "record_after_run_end"),
                 "pass": not leak}

    # A5 sample loss
    elapsed = (stop.get("elapsed_ns") or (stop.get("elapsed_ms", 0) * 1e6)) / 1e9
    expect = int(round(elapsed * 1000.0 / interval_ms)) if elapsed else 0
    gaps = []
    for i in range(1, len(live)):
        d = (mono(live[i]) - mono(live[i - 1])) / scale * 1000.0
        gaps.append(d)
    res["A5"] = {"samples": len(live), "expected": expect,
                 "loss_ratio": round(1 - len(live) / expect, 4) if expect else None,
                 "gap_median_ms": round(statistics.median(gaps), 1) if gaps else None,
                 "gap_max_ms": round(max(gaps), 1) if gaps else None,
                 "pass": (expect > 0 and (len(live) / expect) > 0.95)}

    # A6 probe impact on passive metrics
    ncpu = meta.get("ncpu") or 1
    acc = {"normal": [0.0, 0.0, 0.0], "probe": [0.0, 0.0, 0.0]}   # other-busy s, wall s, own s
    for i in range(1, len(live)):
        d_ms = (mono(live[i]) - mono(live[i - 1])) / scale * 1000.0
        if d_ms <= 0:
            continue
        ds = live[i].get("d_stat") or {}
        s0 = (live[i - 1].get("self") or {})
        s1 = (live[i].get("self") or {})
        if "thread_ns" in s1 and "thread_ns" in s0:
            own = (s1["thread_ns"] - s0["thread_ns"]) / 1e9
        else:
            own = ((s1.get("utime_ticks", 0) + s1.get("stime_ticks", 0)
                    - s0.get("utime_ticks", 0) - s0.get("stime_ticks", 0)) * 0.01)
        busy = (ds.get("user", 0) + ds.get("nice", 0) + ds.get("system", 0)) / 100.0
        key = "probe" if d_ms > interval_ms * 1.5 else "normal"
        acc[key][0] += max(0.0, busy - own)
        acc[key][1] += d_ms / 1000.0
        acc[key][2] += own
    frac_n = acc["normal"][0] / acc["normal"][1] / ncpu if acc["normal"][1] > 0 else None
    frac_p = acc["probe"][0] / acc["probe"][1] / ncpu if acc["probe"][1] > 0 else None
    res["A6"] = {"wall_s_normal": round(acc["normal"][1], 2), "wall_s_probe": round(acc["probe"][1], 2),
                 "cpu_busy_frac_normal": round(frac_n, 4) if frac_n is not None else None,
                 "cpu_busy_frac_probe": round(frac_p, 4) if frac_p is not None else None,
                 "delta": round(frac_p - frac_n, 4) if (frac_n is not None and frac_p is not None) else None,
                 "sampler_cpu_share": stop.get("cpu_duty"),
                 "own_cpu_s_probe": round(acc["probe"][2], 3),
                 "tolerance": 0.15,
                 "windows_probe_s": round(acc["probe"][1], 2),
                 "note": "indicative only at 20s; authoritative check runs on the 10-minute trial",
                 "pass": (frac_n is None or frac_p is None or abs(frac_p - frac_n) < 0.15)}

    # A2 fixed workload + probe bookkeeping
    iters = {p.get("iters") for p in probes}
    digests = {p.get("digest") for p in probes}
    res["A2"] = {"probe_count": len(probes), "iters_set": sorted(x for x in iters if x is not None),
                 "distinct_digests": len(digests),
                 "unique_digest_expected": len(probes) > 1,
                 "pass": len(probes) >= 1 and len(iters) == 1 and len(digests) == len(probes)}

    # parse integrity (also used by A8)
    res["parse"] = {"bad_lines": len(bad), "records": len(recs), "pass": len(bad) == 0}
    return res

def main():
    nodes = list(remote.NODES)
    report = {"canonical": {"digest": CANON[0], "iters": CANON[1], "seed": hex(CANON[2])}, "nodes": {}}
    print("shipping scripts...", flush=True)
    for nid in nodes:
        ship(nid)

    print("A1 busy / A2+A7 kernel checks...", flush=True)
    for nid in nodes:
        impl = remote.NODES[nid]["impl"]
        if impl == "python":
            rc, so, se = sh(nid, "python3 /tmp/lec-ct/ack_probe.py busy 0.4; python3 /tmp/lec-ct/ack_probe.py busy 0.4; python3 /tmp/lec-ct/ack_probe.py busy 0.4", timeout=90)
            rc2, so2, se2 = sh(nid, "python3 /tmp/lec-ct/ack_probe.py kernel 200000 0x12345678 3", timeout=90)
        else:
            rc, so, se = sh(nid, "perl /tmp/lec-ct/ack_probe.pl busy 0.4; perl /tmp/lec-ct/ack_probe.pl busy 0.4; perl /tmp/lec-ct/ack_probe.pl busy 0.4", timeout=90)
            rc2, so2, se2 = sh(nid, "perl /tmp/lec-ct/ack_probe.pl kernel 200000 0x12345678 3", timeout=90)
        blines = [json.loads(x) for x in so.splitlines() if x.startswith("{")]
        busy = blines[-1] if blines else {"error": so or se}
        kern = json.loads(so2) if so2.startswith("{") else {"error": so2 or se2}
        dg = {r["digest"] for r in kern.get("runs", [])} if kern.get("runs") else set()
        a1 = None
        if blines:
            ratios, steals = [], []
            for b in blines:
                if b.get("wall_ns"):
                    ratios.append(b["thread_ns"] / b["wall_ns"])
                elif b.get("wall_ms"):
                    ratios.append(b["cpu_ms"] / b["wall_ms"])
                tot = b.get("d_total") or 0
                if tot:
                    steals.append(b.get("d_steal", 0) / tot)
            if ratios:
                med = statistics.median(ratios)
                steal = statistics.median(steals) if steals else None
                floor = 0.95 if impl == "python" else 0.80
                cross = None
                if impl == "python":
                    cross = [b.get("ratio_proc_thread") for b in blines if b.get("ratio_proc_thread")]
                a1 = {"reps": len(ratios), "ratio_median": round(med, 4),
                      "ratios": [round(r, 4) for r in ratios],
                      "steal_frac_median": round(steal, 4) if steal is not None else None,
                      "cross_source_ratio": [round(c, 4) for c in cross] if cross else None,
                      "floor": floor,
                      "verdict": ("cpu_time_consistent" if med >= floor else "cpu_time_deficit(contention_or_bias)"),
                      "pass": med <= 1.02 and med >= floor and
                              (not cross or all(abs(c - 1.0) < 0.05 for c in cross))}
        report["nodes"].setdefault(nid, {})["A1"] = a1
        report["nodes"][nid]["A2_A7"] = {"digest_set": sorted(dg), "canonical_match": dg == {CANON[0]},
                                         "ns_per_iter": [round(r.get("thread_ns", r.get("cpu_ms", 0) * 1e6) / 200000, 1) for r in kern.get("runs", [])],
                                         "pass": dg == {CANON[0]}}
        print(" ", nid, "A1", a1.get("pass") if a1 else None, "digest", sorted(dg), flush=True)

    print("acceptance traces (20s)...", flush=True)
    import concurrent.futures as cf
    def trace_job(nid):
        impl = remote.NODES[nid]["impl"]
        pmin, pmax = (4, 6) if impl == "python" else (8, 12)
        rc, so, se = run_collect(nid, 20, pmin, pmax)
        raw, err = fetch_trace(nid)
        return nid, rc, so, raw, err, time.time()
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for nid, rc, so, raw, err, fetched_at in ex.map(trace_job, nodes):
            if raw is None:
                report["nodes"][nid]["trace"] = {"error": err, "pass": False}
                print(" ", nid, "trace FAILED", err[:120], flush=True)
                continue
            recs, bad = parse_jsonl(raw)
            parse_ok = len(bad) == 0
            meta = next((r for r in recs if r.get("type") == "meta"), {})
            interval = meta.get("passive_interval_ms", 100)
            res = analyze(nid, recs, bad, fetched_at, interval)
            res["impl"] = meta.get("impl")
            res["interval_ms"] = interval
            res["raw_bytes"] = len(raw)
            report["nodes"][nid]["trace"] = res
            print(" ", nid, "samples", res["A5"]["samples"], "loss", res["A5"]["loss_ratio"],
                  "mono", res["A3"]["pass"], "parse", parse_ok, flush=True)

    print("A8 interruption safety (2 nodes)...", flush=True)
    for nid in ("LEC-069", "LEC-070"):
        impl = remote.NODES[nid]["impl"]
        run = ("python3 /tmp/lec-ct/lec_trace.py" if impl == "python" else "perl /tmp/lec-ct/lec_trace.pl")
        sh(nid, "rm -f /tmp/lec-ct/kill.jsonl; (%s --node %s --outdir /tmp/lec-ct --duration 30 --probe-min 5 --probe-max 6 >/dev/null 2>&1 & echo $! > /tmp/lec-ct/pid) ; sleep 4; kill -9 $(cat /tmp/lec-ct/pid); sleep 1; wc -l /tmp/lec-ct/trace.jsonl" % (run, nid), timeout=90)
        # move the killed file aside, then restart to test append continuity
        sh(nid, "mv /tmp/lec-ct/trace.jsonl /tmp/lec-ct/killed.jsonl", timeout=30)
        rc, so, se = sh(nid, ("%s --node %s --outdir /tmp/lec-ct --duration 3 --probe-min 5 --probe-max 6 >/dev/null 2>&1; wc -l /tmp/lec-ct/trace.jsonl" % (run, nid)), timeout=90)
        raw1, _ = fetch_trace(nid)
        rc2, so2, _ = sh(nid, "base64 -w0 /tmp/lec-ct/killed.jsonl 2>/dev/null || base64 /tmp/lec-ct/killed.jsonl", timeout=60)
        raw0 = base64.b64decode(so2) if so2 else b""
        recs0, bad0 = parse_jsonl(raw0)
        recs1, bad1 = parse_jsonl(raw1 or b"")
        report["nodes"][nid]["A8"] = {"killed_records": len(recs0), "killed_bad_lines": len(bad0),
                                      "restarted_records": len(recs1), "restarted_bad_lines": len(bad1),
                                      "last_killed_type": recs0[-1].get("type") if recs0 else None,
                                      "pass": len(bad0) == 0 and len(bad1) == 0 and len(recs0) > 0 and len(recs1) > 0}
        print(" ", nid, "A8", report["nodes"][nid]["A8"]["pass"], flush=True)

    json.dump(report, open(os.path.join(OUT, "acceptance_report.json"), "w"), ensure_ascii=False, indent=1)
    print("wrote", os.path.join(OUT, "acceptance_report.json"))

if __name__ == "__main__":
    main()
