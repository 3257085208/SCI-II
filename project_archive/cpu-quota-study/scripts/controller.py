#!/usr/bin/env python3
"""controller.py -- hierarchical cgroup v2 CPU-quota experiment controller.

Creates a throw-away cgroup subtree per run:
    /sys/fs/cgroup/cqstudy/<run>/parent/child
sets cpu.max on parent and child, starts the C workload pinned to one CPU,
collects cpu.stat / /proc/stat deltas and writes all raw data to disk.
"""
import argparse
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import threading
import time

CGROOT = "/sys/fs/cgroup/cqstudy"
DEFAULT_BIN = "/root/cpu-quota-study/src/cpu_load.elf"
NS = 1_000_000_000


def wfile(path, val):
    with open(path, "w") as f:
        f.write(val)


def read_cpu_stat(path):
    d = {}
    try:
        with open(os.path.join(path, "cpu.stat")) as f:
            for line in f:
                parts = line.split()
                if len(parts) == 2:
                    d[parts[0]] = int(parts[1])
    except OSError:
        return None
    return d


STAT_FIELDS = ["user", "nice", "system", "idle", "iowait", "irq",
               "softirq", "steal", "guest", "guest_nice"]


def proc_stat():
    with open("/proc/stat") as f:
        lines = f.readlines()
    parts = lines[0].split()[1:]
    vals = [int(x) for x in parts]
    vals += [0] * (10 - len(vals))
    d = dict(zip(STAT_FIELDS, vals))
    for line in lines[1:]:
        if line.startswith("ctxt"):
            d["ctxt"] = int(line.split()[1])
        elif line.startswith("procs_running"):
            d["procs_running"] = int(line.split()[1])
    return d


def loadavg():
    with open("/proc/loadavg") as f:
        return f.read().strip()


def stall_monitor(stat_paths, stop_evt, out_path, period=0.001, cpu=1):
    """Sample cpu.stat of parent+child every `period` seconds (independent
    timing channel, runs on the other CPU)."""
    try:
        os.sched_setaffinity(0, {cpu})
    except OSError:
        pass
    lines = ["t_mono_ns\tp_nr_periods\tp_nr_throttled\tp_throttled_usec\t"
             "c_nr_periods\tc_nr_throttled\tc_throttled_usec"]
    t0 = time.monotonic_ns()
    while not stop_evt.is_set():
        t = time.monotonic_ns() - t0
        row = [t]
        for sp in stat_paths:
            d = read_cpu_stat(sp) or {}
            row += [d.get("nr_periods", -1), d.get("nr_throttled", -1),
                    d.get("throttled_usec", -1)]
        lines.append("\t".join(str(x) for x in row))
        time.sleep(period)
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")


class CgroupError(RuntimeError):
    pass


def ensure_root():
    os.makedirs(CGROOT, exist_ok=True)
    sub = os.path.join(CGROOT, "cgroup.subtree_control")
    cur = open(sub).read().strip()
    if "cpu" not in cur.split():
        wfile(sub, "+cpu")


def make_run_cgroup(run_id):
    base = os.path.join(CGROOT, run_id)
    parent = os.path.join(base, "parent")
    child = os.path.join(parent, "child")
    os.makedirs(child, exist_ok=True)
    # a cgroup only exposes cpu.max once the cpu controller is enabled in the
    # *parent* cgroup's subtree_control; enable it level by level (legal here
    # because neither the run dir nor the parent holds any process).
    wfile(os.path.join(base, "cgroup.subtree_control"), "+cpu")
    wfile(os.path.join(parent, "cgroup.subtree_control"), "+cpu")
    return base, parent, child


def set_max(path, spec):
    wfile(os.path.join(path, "cpu.max"), spec)


def teardown(base, parent, child, log):
    for d in (child, parent, base):
        try:
            os.rmdir(d)
        except OSError as e:
            log("cleanup rmdir %s: %s" % (d, e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bin", default=DEFAULT_BIN)
    ap.add_argument("--monitor", action="store_true")
    ap.add_argument("--clean", action="store_true",
                    help="remove stale empty cgroups under CGROOT before starting")
    ap.add_argument("--max-runs", type=int, default=0)
    args = ap.parse_args()

    plan = json.load(open(args.plan))
    os.makedirs(args.out, exist_ok=False)
    logf = open(os.path.join(args.out, "controller.log"), "a")

    def log(msg):
        line = "%.3f %s" % (time.time(), msg)
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    ensure_root()
    if args.clean:
        for name in sorted(os.listdir(CGROOT)):
            d = os.path.join(CGROOT, name)
            if not os.path.isdir(d):
                continue
            try:
                for sub in ("parent/child", "parent", ""):
                    p = os.path.join(d, sub) if sub else d
                    if os.path.isdir(p) and not os.listdir(p):
                        os.rmdir(p)
                log("stale cgroup removed: %s" % name)
            except OSError as e:
                log("stale cgroup kept %s: %s" % (name, e))
    log("plan=%s seed=%s cases=%d" % (args.plan, plan.get("seed"), len(plan["cases"])))

    seed = int(plan.get("seed", 1))
    rep = int(plan.get("repeat", 1))
    runs = []
    for case in plan["cases"]:
        for r in range(int(case.get("repeat", rep))):
            spec = dict(case)
            spec["rep"] = r
            spec["phase"] = plan["name"]
            runs.append(spec)
    random.Random(seed).shuffle(runs)
    for i, s in enumerate(runs):
        s["order"] = i
    json.dump({"name": plan["name"], "seed": seed, "runs": runs},
              open(os.path.join(args.out, "plan_executed.json"), "w"), indent=1)

    n_ok = n_fail = 0
    for i, spec in enumerate(runs):
        if args.max_runs and i >= args.max_runs:
            break
        run_id = "r%04d" % i
        outdir = os.path.join(args.out, run_id)
        os.makedirs(outdir, exist_ok=False)
        base = parent = child = None
        meta = {"run_id": run_id, "index": i, "spec": spec,
                "kernel": os.uname().release,
                "host": os.uname().nodename,
                "started_wall": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        t_start = time.monotonic()
        proc = None
        mon_stop = None
        mon_thread = None
        try:
            base, parent, child = make_run_cgroup(run_id)
            if spec.get("parent_max"):
                set_max(parent, spec["parent_max"])
            if spec.get("child_max"):
                set_max(child, spec["child_max"])
            meta["effective"] = {
                "parent_cpu_max": open(os.path.join(parent, "cpu.max")).read().strip(),
                "child_cpu_max": open(os.path.join(child, "cpu.max")).read().strip(),
                "parent_weight": open(os.path.join(parent, "cpu.weight")).read().strip(),
                "child_weight": open(os.path.join(child, "cpu.weight")).read().strip(),
            }
            ps0 = read_cpu_stat(parent)
            cs0 = read_cpu_stat(child)
            sys0 = proc_stat()
            la0 = loadavg()

            cmd = [args.bin, "--cpu", str(plan.get("cpu", 0)),
                   "--warmup-ms", str(spec.get("warmup_ms", 3000)),
                   "--idle-ms", str(spec.get("idle_ms", 0)),
                   "--measure-ms", str(spec.get("measure_ms", 20000)),
                   "--mode", spec.get("mode", "direct"),
                   "--target-sample-us", str(spec.get("sample_us", 250)),
                   "--cgroup", child,
                   "--out-prefix", os.path.join(outdir, "load"),
                   "--label", str(spec.get("case")),
                   "--id", run_id]
            if spec.get("mode") == "bursty":
                cmd += ["--burst-on-ms", str(spec.get("burst_on_ms", 10)),
                        "--burst-off-ms", str(spec.get("burst_off_ms", 10))]

            if args.monitor:
                mon_stop = threading.Event()
                mon_thread = threading.Thread(
                    target=stall_monitor,
                    args=((parent, child), mon_stop,
                          os.path.join(outdir, "statmon.tsv"), 0.001,
                          plan.get("monitor_cpu", 1)), daemon=True)
                mon_thread.start()

            budget = (int(spec.get("warmup_ms", 3000)) + int(spec.get("idle_ms", 0))
                      + int(spec.get("measure_ms", 20000))) / 1000.0 + 15.0
            t_proc0 = time.monotonic()
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=budget)
            meta["wall_s"] = time.monotonic() - t_proc0
            meta["returncode"] = proc.returncode
            meta["stdout"] = proc.stdout.strip()
            meta["stderr"] = proc.stderr.strip()
            if proc.returncode != 0:
                raise CgroupError("workload rc=%d stderr=%s" % (proc.returncode, proc.stderr[:300]))
            json.loads(proc.stdout.strip())
            time.sleep(0.05)
            meta["parent_stat"] = {"before": ps0, "after": read_cpu_stat(parent)}
            meta["child_stat"] = {"before": cs0, "after": read_cpu_stat(child)}
            meta["proc_stat"] = {"before": sys0, "after": proc_stat()}
            meta["loadavg"] = {"before": la0, "after": loadavg()}
            meta["status"] = "ok"
            n_ok += 1
        except Exception as e:
            meta["status"] = "error"
            meta["error"] = repr(e)
            n_fail += 1
            log("ERROR %s: %r" % (run_id, e))
            if proc is not None and getattr(proc, "pid", None):
                try:
                    os.kill(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
        finally:
            if mon_stop is not None:
                mon_stop.set()
                if mon_thread is not None:
                    mon_thread.join(timeout=2.0)
            if base:
                teardown(base, parent, child, log)
            meta["duration_s"] = time.monotonic() - t_start
            with open(os.path.join(outdir, "run.json"), "w") as f:
                json.dump(meta, f, indent=1)
            log("run %s case=%s parent=%s child=%s status=%s dur=%.1fs" % (
                run_id, spec.get("case"), spec.get("parent_max"),
                spec.get("child_max"), meta["status"], meta["duration_s"]))

    summary = {"plan": plan, "n_ok": n_ok, "n_fail": n_fail,
               "finished_wall": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    json.dump(summary, open(os.path.join(args.out, "summary.json"), "w"), indent=1)
    log("DONE ok=%d fail=%d" % (n_ok, n_fail))
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
