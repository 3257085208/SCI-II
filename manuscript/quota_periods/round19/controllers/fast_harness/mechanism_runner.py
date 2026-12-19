#!/usr/bin/env python3
"""Round 19 experiment runner (derived from frozen Round 18 runner). Executes frozen plan items for one node alias and one track.
Every arm-run uses the same online Meter; any monitoring/runtime/readback failure aborts the
track, records failures.csv, and preserves all previously completed rows (no retry/replacement)."""
from __future__ import annotations

import argparse
import asyncio as aio
import csv
import json
import os
import resource
import sys
import tempfile
import time
import signal
import subprocess
from datetime import datetime, timezone
from pathlib import Path

RUN_FIELDS = ["track", "node", "block", "order", "arm", "direction", "shadow", "counting", "warm_s", "warm_expected", "n_stages", "stages_desc",
              "offset_us", "seed", "workload", "start_utc", "finish_utc", "wall_s", "measured_wall_s", "thread_cpu_ns", "process_cpu_ns",
              "redis_usr_ms", "redis_sys_ms", "cpu_usage_usec", "nr_periods", "nr_throttled", "throttled_usec", "nr_bursts", "burst_usec",
              "parent_usage_usec", "parent_nr_periods", "parent_nr_throttled", "parent_throttled_usec", "idle_pct", "steal_pct",
              "voluntary_ctxt_switches", "nonvoluntary_ctxt_switches", "sched_wait_sum_ms", "driver_cpus",
              "n_conns", "warm_replies", "warm_drain_ms", "raw_file", "raw_bytes", "raw_sha256", "raw_records", "error",
              "meter_event_calls", "meter_advance_calls", "meter_event_plus", "meter_event_minus", "meter_window_count",
              "meter_cache_returned", "meter_cache_consumed", "meter_drain_windows_after_formal", "meter_last_us",
              "meter_final_pending", "meter_final_end_us", "initial_setting", "final_setting", "n_writes", "n_rollbacks",
              "guard_switches", "guard_rollbacks", "busy_guard_target_mismatch_windows", "busy_guard_switch_mismatch_windows",
              "max_driver_late_ns", "max_write_ns", "max_readback_dur_ns",
              "monitor_mode", "controller_rule", "controller_config_json", "guard_shadow_enabled", "guard_rule",
              "monitor_event_cost_ns", "monitor_advance_cost_ns", "monitor_event_cost_ns_per_event", "monitor_advance_cost_ns_per_window",
              "n_scheduled_switches", "scheduled_switch_wake_max_ns", "n_forced_same_writes", "absolute_ref_ns", "probe_file"]
STAGE_FIELDS = ["track", "node", "block", "order", "arm", "direction", "shadow", "counting", "stage", "mode", "kind", "planned", "dur_s", "offset_ms",
                "stage_start_rel_ns", "stage_end_rel_ns", "first_evt_rel_ns", "last_evt_rel_ns", "tail_n", "tail_max_ns", "planned_n", "n", "sched_n",
                "sched_rps", "comp_rps", "rps", "steady_cutoff_rel_ns", "wrapped_pulses", "wrapped_requests",
                "lat_mean", "lat_p50", "lat_p90", "lat_p95", "lat_p99", "lat_p999", "lat_max",
                "steady_n", "steady_mean", "steady_p50", "steady_p90", "steady_p95", "steady_p99", "steady_p999", "steady_max",
                "first1s_n", "first1s_mean", "first1s_p50", "first1s_p90", "first1s_p95", "first1s_p99", "first1s_p999", "first1s_max",
                "disp_p50", "disp_p95", "disp_p99", "disp_p999", "disp_max", "resp_p50", "resp_p95", "resp_p99", "resp_p999", "resp_max",
                "late_replies", "late_replies_steady", "late_replies_first1s", "deadline_ms"]
WIN_FIELDS = ["track", "node", "block", "order", "arm", "direction", "shadow", "counting", "stage", "mode", "win_global",
              "win_start_ns", "win_end_ns", "deadline_ns", "win_start_us", "win_end_us", "wake_ns", "delay_ns", "driver_late_ns",
              "n_completed", "n_offered", "sched_rps", "comp_rps", "active_slot_frac", "slot_cv", "busy", "pending_end", "boundary",
              "q99_ms", "late_replies", "max_latency_ms", "sample_cost_ns", "classifier_mode", "previous", "target", "inferred_mode",
              "action", "switched", "rollback", "decision_start_ns", "decision_end_ns", "decision_cost_ns",
              "guard_previous", "guard_target", "guard_switched", "guard_rollback", "guard_decision_start_ns", "guard_decision_end_ns",
              "guard_decision_cost_ns", "guard_action", "guard_shadow", "write_start_ns", "write_end_ns", "readback_ns", "write_ns",
              "readback_dur_ns", "readback_text", "parent_setting", "actual_setting", "effective_proxy_ns", "effective_proxy_delay_ns",
              "action_effective_proxy_ns"]
FAIL_FIELDS = ["track", "node", "block", "order", "arm", "direction", "utc", "stage", "error"]
RAW_INDEX_FIELDS = ["track", "node", "block", "order", "arm", "direction", "file", "bytes", "sha256", "records"]
SWITCH_FIELDS = ["track", "node", "block", "order", "arm", "direction", "stage", "kind", "at_ms", "target", "due_rel_ns", "wake_rel_ns", "schedule_wake_late_ns", "write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "readback_text", "parent_setting", "actual_setting"]
CONTROL_FIELDS = ["track", "node", "block", "order", "arm", "direction", "tick", "tick_ms", "window_ms", "due_rel_ns", "wake_rel_ns", "schedule_wake_late_ns", "decision_start_ns", "decision_end_ns", "decision_cost_ns", "previous", "target", "switched", "busy_short", "rate", "pending", "write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "readback_text", "actual_setting"]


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


def diff_stat(after, before):
    keys = ("usage_usec", "nr_periods", "nr_throttled", "throttled_usec", "nr_bursts", "burst_usec")
    return {k: after.get(k, 0) - before.get(k, 0) for k in keys}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--node", required=True)
    ap.add_argument("--track", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--raw-dir", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=Path("/tmp/r19_work"))
    ap.add_argument("--subtree", type=Path, default=Path("/sys/fs/cgroup/r19_delegated"))
    ap.add_argument("--max-items", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from clients import WorkloadAdapter, managed_redis_server
    from cgroups import cgroup_context, read_cpu_stat, read_proc_stat_cpu, proc_stat_steal_idle, read_proc_sched_stats
    from r19dcore import run_sequence, base_arm, write_raw_archive

    plan = json.loads(args.plan.read_text())
    items = [it for it in plan if it["track"] == args.track and it["node"] == args.node]
    items.sort(key=lambda x: (x["block"], x["order"]))
    if args.max_items:
        items = items[:args.max_items]
    if args.dry:
        print("DRY items=%d first=%s" % (len(items), json.dumps(items[:1])[:500]))
        return

    if (os.cpu_count() or 1) >= 2 and hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {1})
    driver_cpus = ",".join(str(x) for x in sorted(os.sched_getaffinity(0))) if hasattr(os, "sched_getaffinity") else ""

    tdir = args.out / "tracks" / args.track
    args.work.mkdir(parents=True, exist_ok=True)
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.TemporaryDirectory(prefix="r19_%s_" % args.track, dir=str(args.work))
    sock = Path(tmp.name) / "srv.sock"
    print("R19 runner start utc=%s node=%s track=%s items=%d pid=%d driver_cpus=%s" % (datetime.now(timezone.utc).isoformat(timespec="seconds"), args.node, args.track, len(items), os.getpid(), driver_cpus), flush=True)

    for it in items:
        arm = it["arm"]
        direction = it.get("direction", "")
        base = base_arm(arm, it)
        base_spec = {"hierarchical": True, "child_quota": 2550 if base == "H5" else 51000, "child_period": 5000 if base == "H5" else 100000, "child_burst": 0, "parent_quota": 50000, "parent_period": 100000, "parent_burst": 0, "controller": it.get("controller")}
        t_start = time.monotonic()
        s_pre = read_proc_stat_cpu()
        sched_stats = {}
        _r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        _ru0 = (_r0.ru_utime, _r0.ru_stime)
        start_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
        err = ""
        res = None
        dc = {}
        dp = {}
        elapsed_s = 0.0
        idle_pct, steal_pct = "", ""
        try:
            with cgroup_context(args.subtree, arm, arm_spec=base_spec, study_name="study19_%s" % args.track) as cg_ctx:
                mgr = managed_redis_server(sock, cgroup_ctx=cg_ctx, stats_out=sched_stats)
                with mgr as proc:
                    ad = WorkloadAdapter("redis_lua")
                    aio.run(ad.prepare(sock))
                    stat_pre = read_cpu_stat(cg_ctx["child"]) if cg_ctx.get("child") is not None else {}
                    pstat_pre = read_cpu_stat(cg_ctx["parent"]) if cg_ctx.get("parent") is not None else {}
                    if driver_cpus != "1":
                        raise RuntimeError("driver not pinned to CPU1: cpus=" + repr(driver_cpus))
                    probe_file = str(tdir / ("probe_b%02d_o%d_%s.csv" % (it["block"], it["order"], arm)))
                    probe_cmd = [sys.executable, str(Path(__file__).resolve().parents[1] / "probe_cgroup.py"), "--cgroup", str(cg_ctx["child"]), "--out", probe_file, "--interval-ms", "5"]
                    probe_proc = subprocess.Popen(probe_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if cg_ctx.get("child") is not None else None
                    try:
                        res = aio.run(run_sequence(sock, ad, it, cg_ctx, arm, n_conns=16, shadow=False, counting=True))
                    finally:
                        if probe_proc is not None:
                            probe_proc.send_signal(signal.SIGTERM)
                            try: probe_proc.wait(timeout=2.0)
                            except subprocess.TimeoutExpired: probe_proc.kill(); probe_proc.wait()
                    if cg_ctx.get("parent") is not None and (cg_ctx["parent"] / "cpu.max").read_text().strip() != "50000 100000":
                        raise RuntimeError("parent cpu.max changed by run")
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
        finish_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if err:
            write_csv_append(tdir / "failures.csv", FAIL_FIELDS, [{"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction, "utc": start_utc, "stage": "run", "error": err[:800]}])
            print("[%s] b=%02d o=%d arm=%s FAILED %s -- aborting track" % (args.track, it["block"], it["order"], arm, err[:400]), flush=True)
            sys.exit(2)

        _r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        ru = {"ru_utime": max(0.0, _r1.ru_utime - _ru0[0]), "ru_stime": max(0.0, _r1.ru_stime - _ru0[1])}
        sdesc = ",".join("%s:%s" % (s["label"], s["dur_s"]) for s in it["stages"])

        # ---- raw archive after measurement (same for every arm)
        header = {"format": "R19RAW1", "node": args.node, "track": args.track, "block": it["block"], "order": it["order"], "arm": arm,
                  "direction": direction, "shadow": bool(it.get("guard_shadow", True)), "counting": True, "offset_ms": it["offset_ms"], "seed": it["seed"],
                  "monitor": it.get("monitor", "full"), "controller": it.get("controller"), "initial": base,
                  "config": {k: it.get(k) for k in ("controller","monitor","threshold","controller_args","guard_shadow","guard_rule","guard_threshold","forced_write_mode","scheduled_switches","workload","decision_ms","window_ms") if k in it},
                  "units": "fields are microseconds relative to run ref_ns = floor((abs_monotonic_ns - ref_ns)/1000)",
                  "stages": [{"stage": j, "label": s["label"], "kind": s["kind"], "dur_s": s["dur_s"],
                              "think_ms": s.get("think_ms"), "period_ms": s.get("period_ms"), "width_ms": s.get("width_ms"),
                              "reqs": s.get("reqs"), "planned_n": res["stage_summaries"][j]["planned_n"]} for j, s in enumerate(it["stages"])]}
        raw_name = "b%02d_o%d_%s.r19.gz" % (it["block"], it["order"], arm)
        raw_path = args.raw_dir / args.track / raw_name
        try:
            raw_bytes, raw_sha, raw_records = write_raw_archive(raw_path, header, res["stage_records"])
        except Exception as e:
            err = repr(e)
            write_csv_append(tdir / "failures.csv", FAIL_FIELDS, [{"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction, "utc": start_utc, "stage": "archive", "error": err[:800]}])
            print("[%s] b=%02d o=%d arm=%s ARCHIVE FAILED %s -- aborting track" % (args.track, it["block"], it["order"], arm, err[:400]), flush=True)
            sys.exit(2)
        write_csv_append(args.raw_dir / "raw_index.csv", RAW_INDEX_FIELDS, [{"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction,
                                                                           "file": "%s/%s" % (args.track, raw_name), "bytes": raw_bytes, "sha256": raw_sha, "records": raw_records}])
        res["stage_records"] = None
        win_rows = res["windows"]
        n_writes = sum(1 for w in win_rows if bool(w.get("switched")))
        n_rollbacks = sum(1 for w in win_rows if bool(w.get("rollback")))
        guard_switches = sum(1 for w in win_rows if bool(w.get("guard_switched")))
        guard_rollbacks = sum(1 for w in win_rows if bool(w.get("guard_rollback")))
        bg_tm = sum(1 for w in win_rows if arm == "busy_only" and w.get("target") != w.get("guard_target"))
        bg_sm = sum(1 for w in win_rows if arm == "busy_only" and bool(w.get("switched")) != bool(w.get("guard_switched")))
        max_dl = max([0] + [int(w.get("driver_late_ns") or 0) for w in win_rows])
        max_w = max([0] + [int(w.get("write_ns")) for w in win_rows if w.get("write_ns") != ""])
        max_rb = max([0] + [int(w.get("readback_dur_ns")) for w in win_rows if w.get("readback_dur_ns") != ""])
        ms = res.get("meter_stats", {})
        sw_rows = []
        for ev in res.get("switch_events", []):
            sw_rows.append({"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction, "kind": "scheduled", **ev})
        if sw_rows:
            write_csv_append(tdir / "switches.csv", SWITCH_FIELDS, sw_rows)
        cev = res.get("control_events", [])
        if cev:
            crows = [{"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction, **ev} for ev in cev]
            write_csv_append(tdir / "controls.csv", CONTROL_FIELDS, crows)
        ev_calls = int(ms.get("event_calls", 0) or 0); adv_calls = int(ms.get("advance_calls", 0) or 0)
        sched_wakes = [int(ev.get("schedule_wake_late_ns", 0) or 0) for ev in res.get("switch_events", []) if ev.get("kind", "scheduled") == "scheduled" and "schedule_wake_late_ns" in ev]
        runs = [{
            "track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction,
            "shadow": False, "counting": True, "warm_s": it.get("warm_s", 5.0), "warm_expected": res["warm_info"].get("warm_expected", 0),
            "n_stages": len(it["stages"]), "stages_desc": sdesc, "offset_us": it["offset_us"], "seed": it["seed"],
            "workload": "redis_lua", "start_utc": start_utc, "finish_utc": finish_utc, "wall_s": elapsed_s,
            "measured_wall_s": round(res["measured_wall_ns"] / 1e9, 4),
            "thread_cpu_ns": res["thread_cpu_ns"], "process_cpu_ns": res["process_cpu_ns"],
            "redis_usr_ms": round(ru["ru_utime"] * 1000.0, 3), "redis_sys_ms": round(ru["ru_stime"] * 1000.0, 3),
            "cpu_usage_usec": dc.get("usage_usec", ""), "nr_periods": dc.get("nr_periods", ""), "nr_throttled": dc.get("nr_throttled", ""),
            "throttled_usec": dc.get("throttled_usec", ""), "nr_bursts": dc.get("nr_bursts", ""), "burst_usec": dc.get("burst_usec", ""),
            "parent_usage_usec": dp.get("usage_usec", ""), "parent_nr_periods": dp.get("nr_periods", ""), "parent_nr_throttled": dp.get("nr_throttled", ""),
            "parent_throttled_usec": dp.get("throttled_usec", ""),
            "idle_pct": round(idle_pct, 4) if idle_pct != "" else "", "steal_pct": round(steal_pct, 4) if steal_pct != "" else "",
            "voluntary_ctxt_switches": sched_stats.get("voluntary_ctxt_switches"), "nonvoluntary_ctxt_switches": sched_stats.get("nonvoluntary_ctxt_switches"),
            "sched_wait_sum_ms": sched_stats.get("sched_wait_sum_ms"), "driver_cpus": driver_cpus,
            "n_conns": 16, "warm_replies": res["warm_info"]["warm_replies"], "warm_drain_ms": round(res["warm_info"]["warm_drain_ns"] / 1e6, 3),
            "raw_file": "%s/%s" % (args.track, raw_name), "raw_bytes": raw_bytes, "raw_sha256": raw_sha, "raw_records": raw_records, "error": "",
            "meter_event_calls": ms.get("event_calls", ""), "meter_advance_calls": ms.get("advance_calls", ""),
            "meter_event_plus": ms.get("event_plus", ""), "meter_event_minus": ms.get("event_minus", ""),
            "meter_window_count": ms.get("window_count", ""), "meter_cache_returned": ms.get("cache_returned", ""),
            "meter_cache_consumed": ms.get("cache_consumed", ""), "meter_drain_windows_after_formal": ms.get("drain_windows_after_formal", ""),
            "meter_last_us": ms.get("meter_last_us", ""), "meter_final_pending": ms.get("meter_final_pending", ""),
            "meter_final_end_us": ms.get("meter_final_end_us", ""), "initial_setting": base, "final_setting": res.get("final_setting", ""),
            "n_writes": n_writes, "n_rollbacks": n_rollbacks, "guard_switches": guard_switches, "guard_rollbacks": guard_rollbacks,
            "busy_guard_target_mismatch_windows": bg_tm if arm == "busy_only" else "", "busy_guard_switch_mismatch_windows": bg_sm if arm == "busy_only" else "",
            "max_driver_late_ns": max_dl, "max_write_ns": max_w, "max_readback_dur_ns": max_rb,
            "monitor_mode": it.get("monitor", "full"), "controller_rule": it.get("controller") or "",
            "controller_config_json": json.dumps({k: it.get(k) for k in ("controller","threshold","controller_args","guard_shadow","guard_rule","guard_threshold","forced_write_mode","scheduled_switches","decision_ms","window_ms") if k in it}, sort_keys=True),
            "guard_shadow_enabled": bool(it.get("guard_shadow", True)), "guard_rule": it.get("guard_rule", "guard") if it.get("guard_shadow", True) else "",
            "monitor_event_cost_ns": ms.get("meter_event_cost_ns", ""), "monitor_advance_cost_ns": ms.get("meter_advance_cost_ns", ""),
            "monitor_event_cost_ns_per_event": round(ms.get("meter_event_cost_ns", 0) / ev_calls, 3) if ev_calls else "",
            "monitor_advance_cost_ns_per_window": round(ms.get("meter_advance_cost_ns", 0) / adv_calls, 3) if adv_calls else "",
            "n_scheduled_switches": len(sched_wakes), "scheduled_switch_wake_max_ns": max(sched_wakes) if sched_wakes else "",
            "n_forced_same_writes": sum(1 for w in win_rows if str(w.get("action", "")).startswith("write_same_")),
            "absolute_ref_ns": res.get("ref_ns"), "probe_file": probe_file,
        }]
        write_csv_append(tdir / "runs.csv", RUN_FIELDS, runs)
        srows = []
        for ss, stg in zip(res["stage_summaries"], it["stages"]):
            lat = ss["latency"]; stl = ss["steady_latency"]; fst = ss["first_latency"]; dpn = ss["dispatch"]; rp = ss["response"]
            srows.append({"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction,
                          "shadow": False, "counting": True, "stage": ss["stage"], "mode": ss["mode"], "kind": ss["kind"], "planned": ss["planned"],
                          "dur_s": ss["dur_s"], "offset_ms": ss["offset_ms"], "stage_start_rel_ns": ss["stage_start_rel_ns"], "stage_end_rel_ns": ss["stage_end_rel_ns"],
                          "first_evt_rel_ns": ss["first_evt_rel_ns"], "last_evt_rel_ns": ss["last_evt_rel_ns"], "tail_n": ss["tail_n"], "tail_max_ns": ss["tail_max_ns"],
                          "planned_n": ss["planned_n"], "n": ss["n"], "sched_n": ss["sched_n"], "sched_rps": ss["sched_rps"], "comp_rps": ss["comp_rps"], "rps": ss["rps"],
                          "steady_cutoff_rel_ns": ss["steady_cutoff_rel_ns"], "wrapped_pulses": ss["wrapped_pulses"], "wrapped_requests": ss["wrapped_requests"],
                          "lat_mean": lat["mean"], "lat_p50": lat["p50"], "lat_p90": lat["p90"], "lat_p95": lat["p95"], "lat_p99": lat["p99"], "lat_p999": lat["p999"], "lat_max": lat["max"],
                          "steady_n": stl["n"], "steady_mean": stl["mean"], "steady_p50": stl["p50"], "steady_p90": stl["p90"], "steady_p95": stl["p95"], "steady_p99": stl["p99"], "steady_p999": stl["p999"], "steady_max": stl["max"],
                          "first1s_n": fst["n"], "first1s_mean": fst["mean"], "first1s_p50": fst["p50"], "first1s_p90": fst["p90"], "first1s_p95": fst["p95"], "first1s_p99": fst["p99"], "first1s_p999": fst["p999"], "first1s_max": fst["max"],
                          "disp_p50": dpn["p50"], "disp_p95": dpn["p95"], "disp_p99": dpn["p99"], "disp_p999": dpn["p999"], "disp_max": dpn["max"],
                          "resp_p50": rp["p50"], "resp_p95": rp["p95"], "resp_p99": rp["p99"], "resp_p999": rp["p999"], "resp_max": rp["max"],
                          "late_replies": ss["late_replies"], "late_replies_steady": ss["late_replies_steady"], "late_replies_first1s": ss["late_replies_first1s"], "deadline_ms": ss["deadline_ms"]})
        write_csv_append(tdir / "stages.csv", STAGE_FIELDS, srows)
        wrows = []
        for wr in win_rows:
            wrows.append({"track": args.track, "node": args.node, "block": it["block"], "order": it["order"], "arm": arm, "direction": direction, **wr})
        write_csv_append(tdir / "windows.csv", WIN_FIELDS, wrows)
        msg = " ".join("%s:p99=%.1f(st=%.1f,1s=%.1f)" % (r["mode"], r["lat_p99"], r["steady_p99"], r["first1s_p99"]) for r in srows)
        print("[%s] b=%02d o=%d arm=%-12s dir=%s off=%dms wall=%.1fs raw=%.1fMB n=%s writes=%d guard_sw=%d %s" % (args.track, it["block"], it["order"], arm, direction, it["offset_us"] // 1000, elapsed_s, raw_bytes / 1e6, raw_records, n_writes, guard_switches, msg), flush=True)
        del res, srows, wrows
    print("R19 runner done utc=%s node=%s track=%s" % (datetime.now(timezone.utc).isoformat(timespec="seconds"), args.node, args.track), flush=True)


if __name__ == "__main__":
    main()