#!/usr/bin/env python3
"""Round 15 experiment runner. Executes the frozen plan items for one node alias,
one track at a time, with Redis (unix socket, CPU0 pinned by round14 kit) inside a
fresh delegated cgroup subtree. Round 14 kit modules are used unchanged."""
from __future__ import annotations

import argparse
import asyncio as aio
import csv
import gzip
import json
import os
import random
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

SEED = 202615
A_ARMS = ["H5", "H100", "APC_orig", "APC_sparse", "APC_rate_only"]

RUN_FIELDS = ["track", "node", "block", "order", "arm", "shadow", "warm_s", "n_stages", "stages_desc", "offset_us", "seed",
              "workload", "start_utc", "wall_s", "cpu_usage_usec", "nr_periods", "nr_throttled", "throttled_usec", "nr_bursts",
              "burst_usec", "parent_usage_usec", "parent_nr_periods", "parent_nr_throttled", "parent_throttled_usec",
              "idle_pct", "steal_pct", "voluntary_ctxt_switches", "nonvoluntary_ctxt_switches", "sched_wait_sum_ms", "redis_usr_ms", "redis_sys_ms", "n_conns", "error"]
STAGE_FIELDS = ["track", "node", "block", "order", "arm", "shadow", "stage", "mode", "dur_s", "stage_start_ns", "stage_end_ns",
                "pure_covered_ns", "uncovered_ns", "n", "sched_n", "sched_rps", "comp_rps", "rps", "steady_cutoff_rel_ns",
                "lat_mean", "lat_p50", "lat_p90", "lat_p95", "lat_p99", "lat_p999", "lat_max", "steady_n", "steady_p50", "steady_p95", "steady_p99", "steady_p999", "steady_max",
                "disp_p50", "disp_p99", "disp_p999", "disp_max", "resp_p50", "resp_p99", "resp_p999", "resp_max", "late_replies", "late_replies_steady", "deadline_ms"]
WIN_FIELDS = ["track", "node", "block", "order", "arm", "shadow", "stage", "window_class", "stage_span", "n_boundaries", "win_global", "win_start_ns", "win_end_ns", "wake_ns", "delay_ns",
              "n_completed", "n_offered", "sched_rps", "comp_rps", "active_slot_frac", "slot_cv", "q99_ms", "classifier_mode", "previous", "target", "inferred_mode", "action", "switched", "rollback",
              "decision_cost_ns", "write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "actual_setting", "parent_setting"]
FAIL_FIELDS = ["track", "node", "block", "order", "arm", "utc", "stage", "error"]


def st(label, kind, dur_s, **kw):
    d = {"label": label, "kind": kind, "dur_s": float(dur_s)}
    d.update(kw)
    return d


def B200(dur):
    return st("B200", "burst", dur, period_ms=200, width_ms=40, reqs=600)


def B350(dur):
    return st("B350", "burst", dur, period_ms=350, width_ms=40, reqs=1050)


def build_plan(seed=SEED, include_pilot=True):
    items = []
    offs_ms = [0, 40, 80, 120, 160, 200, 240, 280, 320, 17, 137, 257]
    for node in ("LEC-069", "LEC-058"):
        for b in range(12):
            rng = random.Random("%d:A:%s:%d" % (seed, node, b))
            order = list(A_ARMS)
            rng.shuffle(order)
            off_ms = offs_ms[b % len(offs_ms)]
            seq = ["B200", "B350", "B350", "B200"] if b % 2 == 0 else ["B350", "B200", "B200", "B350"]
            stages = [B200(60.0) if s == "B200" else B350(60.0) for s in seq]
            for o, arm in enumerate(order):
                items.append({"track": "A", "node": node, "block": b, "order": o, "arm": arm, "shadow": False,
                              "warm_s": 5.0, "offset_us": off_ms * 1000, "seed": rng.randrange(1 << 30), "stages": stages,
                              "trace": b == 0, "role": "formal"})
    if include_pilot:
        rng = random.Random("%d:PILOT" % seed)
        order = list(A_ARMS)
        rng.shuffle(order)
        stages = [B200(12.0), B350(12.0), B350(12.0), B200(12.0)]
        for o, arm in enumerate(order):
            items.append({"track": "PILOT", "node": "LEC-069", "block": 0, "order": o, "arm": arm, "shadow": False,
                          "warm_s": 2.0, "offset_us": 120000, "seed": rng.randrange(1 << 30), "stages": stages,
                          "trace": True, "role": "pilot_not_formal"})
    return items


def write_csv_append(path, fields, rows):
    if not rows:
        return
    new = not path.exists() or path.stat().st_size == 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", restval="")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def write_trace_gz(path, stage_records, ref_ish):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as f:
        f.write("stage,conn,idx,sched_us,sent_us,done_us,lat_us,disp_us,resp_us\n")
        for stg, recs in enumerate(stage_records):
            for conn, idx, a, s, d in recs:
                f.write("%d,%d,%d,%d,%d,%d,%d,%d,%d\n" % (stg, conn, idx, a // 1000, s // 1000, d // 1000, (d - a) // 1000, max(0, s - a) // 1000, (d - s) // 1000))


def diff_stat(after, before):
    keys = ("usage_usec", "nr_periods", "nr_throttled", "throttled_usec", "nr_bursts", "burst_usec")
    return {k: after.get(k, 0) - before.get(k, 0) for k in keys}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--node", required=True)
    ap.add_argument("--track", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=Path("/tmp/r15_work"))
    ap.add_argument("--r14", type=Path, default=Path("/root/r14"))
    ap.add_argument("--subtree", type=Path, default=Path("/sys/fs/cgroup/r15_delegated"))
    ap.add_argument("--trace-blocks", default="0,1")
    ap.add_argument("--max-items", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    sys.path.insert(0, str(args.r14))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from clients import WorkloadAdapter, managed_redis_server
    from cgroups import cgroup_context, read_cpu_stat, read_proc_stat_cpu, proc_stat_steal_idle, read_proc_sched_stats
    from r15core import run_sequence, make_controller

    plan = json.loads(args.plan.read_text())
    items = [it for it in plan if it["track"] == args.track and it["node"] == args.node]
    items.sort(key=lambda x: (x["block"], x["order"]))
    if args.max_items:
        items = items[:args.max_items]
    if args.dry:
        print("DRY items=%d first=%s" % (len(items), json.dumps(items[:1])[:300]))
        return

    # clients / supervisor run on CPU1; redis server is pinned to CPU0 by round14 kit
    if (os.cpu_count() or 1) >= 2 and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {1})

    tdir = args.out / "tracks" / args.track
    tracks_out = args.out
    trace_blocks = set(int(x) for x in args.trace_blocks.split(",") if x.strip() != "")
    args.work.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.TemporaryDirectory(prefix="r15_%s_" % args.track, dir=str(args.work))
    sock = Path(tmp.name) / "srv.sock"
    print("R15 runner start utc=%s node=%s track=%s items=%d" % (datetime.now(timezone.utc).isoformat(timespec="seconds"), args.node, args.track, len(items)), flush=True)

    for it in items:
        arm = it["arm"]
        shadow = bool(it.get("shadow", False))
        base_arm = arm if arm in ("H5", "H100") else "H5"
        t_start = time.monotonic()
        s_pre = read_proc_stat_cpu()
        sched_stats = {}
        try:
            import resource
            _r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
            _ru0 = (_r0.ru_utime, _r0.ru_stime)
        except Exception:
            _ru0 = (0.0, 0.0)
        start_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
        err = ""
        res = None
        dc = {}
        dp = {}
        rss = {}
        elapsed_s = 0.0
        idle_pct, steal_pct = "", ""
        try:
            with cgroup_context(args.subtree, base_arm, study_name="study15_%s" % args.track) as cg_ctx:
                mgr = managed_redis_server(sock, cgroup_ctx=cg_ctx, stats_out=sched_stats)
                with mgr as proc:
                    ad = WorkloadAdapter("redis_lua")
                    aio.run(ad.prepare(sock))
                    controller = make_controller(arm) if arm.startswith("APC_") else None
                    stat_pre = read_cpu_stat(cg_ctx["child"]) if cg_ctx.get("child") is not None else {}
                    pstat_pre = read_cpu_stat(cg_ctx["parent"]) if cg_ctx.get("parent") is not None else {}
                    cfg = dict(it)
                    res = aio.run(run_sequence(sock, ad, cfg, cg_ctx, controller, n_conns=16, shadow=shadow))
                    stat_post = read_cpu_stat(cg_ctx["child"]) if cg_ctx.get("child") is not None else {}
                    pstat_post = read_cpu_stat(cg_ctx["parent"]) if cg_ctx.get("parent") is not None else {}
                    dc = diff_stat(stat_post, stat_pre)
                    dp = diff_stat(pstat_post, pstat_pre)
                s_post = read_proc_stat_cpu()
                idle_pct, steal_pct = proc_stat_steal_idle(s_pre, s_post)
                elapsed_s = round(time.monotonic() - t_start, 3)
        except Exception as e:
            err = repr(e)
            res = None
        if err:
            write_csv_append(tdir / "failures.csv", FAIL_FIELDS, [{"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "utc": start_utc, "stage": "run", "error": err[:500]}])
            print("[%s] b=%02d arm=%s FAILED %s" % (args.track, it["block"], arm, err[:200]), flush=True)
            continue
        sdesc = ",".join("%s:%s" % (s["label"], s["dur_s"]) for s in it["stages"])
        ru = {"ru_utime": 0.0, "ru_stime": 0.0}
        try:
            import resource
            _ru1 = resource.getrusage(resource.RUSAGE_CHILDREN)
            ru = {"ru_utime": max(0.0, _ru1.ru_utime - _ru0[0]), "ru_stime": max(0.0, _ru1.ru_stime - _ru0[1])}
        except Exception:
            pass
        runs = [{
            "track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "shadow": shadow,
            "warm_s": it["warm_s"], "n_stages": len(it["stages"]), "stages_desc": sdesc, "offset_us": it["offset_us"], "seed": it["seed"],
            "workload": "redis_lua", "start_utc": start_utc, "wall_s": elapsed_s, "n_conns": 16, "error": "",
            "cpu_usage_usec": dc.get("usage_usec", ""), "nr_periods": dc.get("nr_periods", ""), "nr_throttled": dc.get("nr_throttled", ""), "throttled_usec": dc.get("throttled_usec", ""),
            "nr_bursts": dc.get("nr_bursts", ""), "burst_usec": dc.get("burst_usec", ""),
            "parent_usage_usec": dp.get("usage_usec", ""), "parent_nr_periods": dp.get("nr_periods", ""), "parent_nr_throttled": dp.get("nr_throttled", ""), "parent_throttled_usec": dp.get("throttled_usec", ""),
            "idle_pct": round(idle_pct, 4) if idle_pct != "" else "", "steal_pct": round(steal_pct, 4) if steal_pct != "" else "",
            "voluntary_ctxt_switches": sched_stats.get("voluntary_ctxt_switches"), "nonvoluntary_ctxt_switches": sched_stats.get("nonvoluntary_ctxt_switches"),
            "sched_wait_sum_ms": sched_stats.get("sched_wait_sum_ms"), "redis_usr_ms": round(ru.get("ru_utime", 0.0) * 1000.0, 1), "redis_sys_ms": round(ru.get("ru_stime", 0.0) * 1000.0, 1),
        }]
        write_csv_append(tdir / "runs.csv", RUN_FIELDS, runs)
        srows = []
        for ss, stg in zip(res["stage_summaries"], it["stages"]):
            lat = ss["latency"]; stl = ss["steady_latency"]; dpn = ss["dispatch"]; rp = ss["response"]
            srows.append({"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "shadow": shadow,
                          "stage": ss["stage"], "mode": ss["mode"], "dur_s": stg["dur_s"], "stage_start_ns": ss["stage_start_ns"], "stage_end_ns": ss["stage_end_ns"],
                          "pure_covered_ns": ss["pure_covered_ns"], "uncovered_ns": ss["uncovered_ns"], "n": ss["n"], "sched_n": ss["sched_n"], "sched_rps": ss["sched_rps"], "comp_rps": ss["comp_rps"], "rps": ss["rps"], "steady_cutoff_rel_ns": ss["steady_cutoff_rel_ns"],
                          "lat_mean": lat["mean"], "lat_p50": lat["p50"], "lat_p90": lat["p90"], "lat_p95": lat["p95"], "lat_p99": lat["p99"], "lat_p999": lat["p999"], "lat_max": lat["max"],
                          "steady_n": stl["n"], "steady_p50": stl["p50"], "steady_p95": stl["p95"], "steady_p99": stl["p99"], "steady_p999": stl["p999"], "steady_max": stl["max"],
                          "disp_p50": dpn["p50"], "disp_p99": dpn["p99"], "disp_p999": dpn["p999"], "disp_max": dpn["max"],
                          "resp_p50": rp["p50"], "resp_p99": rp["p99"], "resp_p999": rp["p999"], "resp_max": rp["max"], "late_replies": ss["late_replies"], "late_replies_steady": ss["late_replies_steady"], "deadline_ms": ss["deadline_ms"]})
        write_csv_append(tdir / "stages.csv", STAGE_FIELDS, srows)
        wrows = []
        for wr in res["windows"]:
            r2 = {"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "shadow": shadow, **wr}
            wrows.append(r2)
        write_csv_append(tdir / "windows.csv", WIN_FIELDS, wrows)
        if it.get("trace") and res.get("stage_records") is not None:
            write_trace_gz(tdir / "traces" / ("b%02d_%s.csv.gz" % (it["block"], arm)), res["stage_records"], None)
        msg = " ".join("%s:p99=%.1f(st=%.1f)" % (r["mode"], r["lat_p99"], r["steady_p99"]) for r in srows)
        print("[%s] b=%02d arm=%s offset=%sus %s wall=%.1fs" % (args.track, it["block"], arm, it["offset_us"], msg, elapsed_s), flush=True)
    print("R15 runner done utc=%s" % datetime.now(timezone.utc).isoformat(timespec="seconds"), flush=True)


if __name__ == "__main__":
    main()