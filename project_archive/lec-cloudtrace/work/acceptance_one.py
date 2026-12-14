"""Re-run acceptance for a single node and merge into acceptance_report.json."""
import json, os, statistics, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import remote, acceptance as A

def main():
    nid = sys.argv[1]
    A.ship(nid)
    impl = remote.NODES[nid]["impl"]
    if impl == "python":
        cmd = "python3 /tmp/lec-ct/ack_probe.py busy 0.4; python3 /tmp/lec-ct/ack_probe.py busy 0.4; python3 /tmp/lec-ct/ack_probe.py busy 0.4"
        kcmd = "python3 /tmp/lec-ct/ack_probe.py kernel 200000 0x12345678 3"
    else:
        cmd = "perl /tmp/lec-ct/ack_probe.pl busy 0.4; perl /tmp/lec-ct/ack_probe.pl busy 0.4; perl /tmp/lec-ct/ack_probe.pl busy 0.4"
        kcmd = "perl /tmp/lec-ct/ack_probe.pl kernel 200000 0x12345678 3"
    rc, so, se = A.sh(nid, cmd, timeout=90)
    blines = [json.loads(x) for x in so.splitlines() if x.startswith("{")]
    rc2, so2, se2 = A.sh(nid, kcmd, timeout=90)
    kern = json.loads(so2) if so2.startswith("{") else {}
    dg = {r["digest"] for r in kern.get("runs", [])}
    ratios, steals = [], []
    for b in blines:
        if b.get("wall_ns"):
            ratios.append(b["thread_ns"] / b["wall_ns"])
        elif b.get("wall_ms"):
            ratios.append(b["cpu_ms"] / b["wall_ms"])
        tot = b.get("d_total") or 0
        if tot:
            steals.append(b.get("d_steal", 0) / tot)
    med = statistics.median(ratios) if ratios else None
    floor = 0.95 if impl == "python" else 0.80
    cross = [b.get("ratio_proc_thread") for b in blines if b.get("ratio_proc_thread")]
    a1 = {"reps": len(ratios), "ratio_median": round(med, 4), "ratios": [round(r, 4) for r in ratios],
          "steal_frac_median": round(statistics.median(steals), 4) if steals else None,
          "cross_source_ratio": [round(c, 4) for c in cross] if cross else None, "floor": floor,
          "verdict": "cpu_time_consistent" if med >= floor else "cpu_time_deficit(contention_or_bias)",
          "pass": med is not None and med <= 1.02 and med >= floor and
                  (not cross or all(abs(c - 1.0) < 0.05 for c in cross))}
    pmin, pmax = (4, 6) if impl == "python" else (8, 12)
    A.run_collect(nid, 20, pmin, pmax)
    raw, err = A.fetch_trace(nid)
    rep = json.load(open(os.path.join(A.OUT, "acceptance_report.json")))
    recs, bad = A.parse_jsonl(raw or b"")
    meta = next((r for r in recs if r.get("type") == "meta"), {})
    res = A.analyze(nid, recs, bad, time.time(), meta.get("passive_interval_ms", 100))
    res["impl"] = meta.get("impl"); res["interval_ms"] = meta.get("passive_interval_ms"); res["raw_bytes"] = len(raw or b"")
    rep["nodes"].setdefault(nid, {})["A1"] = a1
    rep["nodes"][nid]["A2_A7"] = {"digest_set": sorted(dg), "canonical_match": dg == {A.CANON[0]}, "pass": dg == {A.CANON[0]}}
    rep["nodes"][nid]["trace"] = res
    json.dump(rep, open(os.path.join(A.OUT, "acceptance_report.json"), "w"), ensure_ascii=False, indent=1)
    print(nid, "A1", a1["pass"], "A2/A7", dg == {A.CANON[0]}, "samples", res["A5"]["samples"],
          "A3", res["A3"]["pass"], "A4", res["A4"]["pass"], "A5", res["A5"]["pass"], "A6", res["A6"]["pass"], "parse", res["parse"]["pass"])

if __name__ == "__main__":
    main()
