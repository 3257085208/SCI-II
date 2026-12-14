"""Phase 4: 10-minute parallel trial on the 12 approved nodes."""
import base64, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import remote

BASE = "/Users/marknkx/Desktop/论文/lec-cloudtrace"
DATA = os.path.join(BASE, "data")
DUR = 600
PY_ARGS = "--duration %d --interval-ms 100 --probe-min 5 --probe-max 15 --iters 200000" % DUR
PL_ARGS = "--duration %d --interval-ms 100 --probe-min 60 --probe-max 90 --probe-ms 400" % DUR

def sh(nid, cmd, timeout=120):
    return remote.ssh_cmd(nid, cmd, timeout=timeout)

def ship(nid):
    impl = remote.NODES[nid]["impl"]
    if impl == "python":
        remote.put(nid, "/tmp/lec-ct/lec_trace.py", os.path.join(BASE, "src/lec_trace.py"))
    else:
        remote.put(nid, "/tmp/lec-ct/lec_trace.pl", os.path.join(BASE, "src/lec_trace.pl"))

def start(nid):
    impl = remote.NODES[nid]["impl"]
    args = PY_ARGS if impl == "python" else PL_ARGS
    run = ("python3 /tmp/lec-ct/lec_trace.py" if impl == "python" else "perl /tmp/lec-ct/lec_trace.pl")
    cmd = ("mkdir -p /tmp/lec-ct && cd /tmp/lec-ct && rm -f trace.jsonl run.log && "
           "( %s --node %s --outdir /tmp/lec-ct %s > run.log 2>&1 < /dev/null & ) ; "
           "sleep 1; pgrep -f lec_trace | wc -l; date -u +%%s" % (run, nid, args))
    rc, so, se = sh(nid, cmd, timeout=60)
    return rc, (so + se).strip()[-200:]

def stop_probe(nid):
    rc, so, se = sh(nid, "pgrep -af 'lec_[t]race' | head -3; wc -l /tmp/lec-ct/trace.jsonl 2>/dev/null; cat /tmp/lec-ct/run.log 2>/dev/null | tail -2", timeout=60)
    return (so + se).strip()

def fetch(nid):
    rc, so, se = sh(nid, "base64 -w0 /tmp/lec-ct/trace.jsonl 2>/dev/null || base64 /tmp/lec-ct/trace.jsonl", timeout=180)
    if rc != 0 or not so.strip():
        return None, (se or "empty")[-160:]
    return base64.b64decode(so), ""

def main():
    os.makedirs(DATA, exist_ok=True)
    started = {}
    print("shipping collectors", flush=True)
    for nid in remote.NODES:
        ship(nid)
        rc, so, se = sh(nid, "ls -l /tmp/lec-ct/lec_trace.* 2>&1 | tail -1", timeout=40)
        print(" ", nid, so.strip()[-60:], flush=True)
    print("starting collectors", flush=True)
    for nid in remote.NODES:
        rc, info = start(nid)
        started[nid] = {"rc": rc, "info": info}
        print(" ", nid, rc, info[-90:], flush=True)
    time.sleep(5)
    bad = []
    for nid in remote.NODES:
        rc, so, se = sh(nid, "wc -l < /tmp/lec-ct/trace.jsonl 2>/dev/null || echo 0", timeout=40)
        n = int((so.strip() or "0").split()[0]) if (so.strip() or "0").split()[0].isdigit() else 0
        started[nid]["lines_after_5s"] = n
        if n < 10:
            bad.append((nid, n, so.strip()))
            print("  WARN", nid, "only", n, "lines", flush=True)
    if bad:
        print("ABORT: collectors did not start on", [b[0] for b in bad], flush=True)
        for nid in remote.NODES:
            sh(nid, "pkill -f 'lec_[t]race' 2>/dev/null; rm -rf /tmp/lec-ct", timeout=40)
        json.dump({"aborted": True, "bad": bad}, open(os.path.join(BASE, "work", "trial_summary.json"), "w"), indent=1)
        return
    t_start = time.time()
    print("trial started at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t_start)), flush=True)
    time.sleep(DUR + 45)
    summary = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t_start)),
               "duration_s": DUR, "nodes": {}}
    for nid in remote.NODES:
        status = stop_probe(nid)
        raw, err = fetch(nid)
        d = os.path.join(DATA, nid)
        os.makedirs(d, exist_ok=True)
        if raw is None:
            summary["nodes"][nid] = {"status": status, "error": err}
            print(" ", nid, "FETCH FAILED", err, flush=True)
            continue
        open(os.path.join(d, "trace.jsonl"), "wb").write(raw)
        summary["nodes"][nid] = {"status": status, "bytes": len(raw)}
        print(" ", nid, "bytes", len(raw), "|", status.splitlines()[0][:80] if status else "", flush=True)
    # stop anything left and clean the temporary directory on every node
    for nid in remote.NODES:
        sh(nid, "pkill -f 'lec_[t]race' 2>/dev/null; sleep 1; pgrep -af 'lec_[t]race' | wc -l; rm -rf /tmp/lec-ct", timeout=60)
    summary["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    json.dump(summary, open(os.path.join(BASE, "work", "trial_summary.json"), "w"), ensure_ascii=False, indent=1)
    print("trial done", summary["finished_utc"])

if __name__ == "__main__":
    main()
