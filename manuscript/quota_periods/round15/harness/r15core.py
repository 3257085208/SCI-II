"""Round 15 live harness core: generalized arrival schedules, unchanged Round 14
controllers plus the v16 Sparse-priority subclass, and a stage/window driver
with absolute monotonic timestamps for decisions, writes and readbacks.

Round 14 modules (clients.py, cgroups.py, protocol.py) are imported unchanged
from the kit directory supplied in R15_R14_DIR (default /root/r14).
"""
from __future__ import annotations

import asyncio as aio
import bisect
import math
import os
import random
import shutil
import statistics
import sys
import time
from pathlib import Path

WIN_MS = 400
N_SLOTS = 20
WIN_NS = WIN_MS * 1_000_000
SLOT_NS = WIN_NS // N_SLOTS
DEADLINE_MS = 250.0  # frozen application-proxy deadline for late-reply accounting

# Child cgroup settings (parent stays "50000 100000" for every arm).
SETTING_TEXT = {"H5": "2550 5000", "H100": "51000 100000"}
PARENT_EXPECTED = "50000 100000"

ADAPTIVE_ARMS = ("APC_orig", "APC_sparse", "APC_rate_only", "APC_slot_only")
ALL_ARMS = ("H5", "H100") + ADAPTIVE_ARMS

# v16 diagnostics/compare.py Sparse-priority rule, reused verbatim through a subclass.
def make_controller(arm):
    from clients import ApcRateLiveController

    class Sparse(ApcRateLiveController):
        def classify(self, r, f, cv):
            if f >= .85:
                return 'closed'
            if f <= .72:
                return 'burst'
            return super().classify(r, f, cv)

    if arm == "APC_orig":
        return ApcRateLiveController(confirm_windows=1, mode="combined")
    if arm == "APC_sparse":
        return Sparse(confirm_windows=1, mode="combined")
    if arm == "APC_rate_only":
        return ApcRateLiveController(confirm_windows=1, mode="rate_only")
    if arm == "APC_slot_only":
        return ApcRateLiveController(confirm_windows=1, mode="slot_only")
    if arm in ("H5", "H100"):
        return None
    raise ValueError("unknown arm " + str(arm))


def burst_schedule_ns(total_s, period_ms, width_ms, reqs_per_frame, offset_us=0):
    """Periodic burst: reqs_per_frame requests spread over width_ms every period_ms.
    Generalizes round14 clients.build_burst_schedule_ns to arbitrary period/width/count."""
    period_ns = int(period_ms) * 1_000_000
    burst_ns = int(width_ms) * 1_000_000
    limit_ns = int(total_s * 1e9)
    n_frames = max(1, int(round(total_s * 1e9 / period_ns)))
    phase_shift_ns = (int(offset_us) * 1000) % period_ns
    sched = []
    for f in range(n_frames):
        base = f * period_ns + phase_shift_ns
        if base + burst_ns > limit_ns:
            base = f * period_ns
        if base >= limit_ns:
            continue
        eff_burst_ns = min(burst_ns, limit_ns - base)
        for i in range(reqs_per_frame):
            t_ns = base + (2 * i + 1) * eff_burst_ns // (2 * reqs_per_frame)
            if t_ns < limit_ns:
                sched.append(t_ns)
    sched.sort()
    return sched


def build_schedule(stage, seed):
    """Return sorted offsets (ns) for an open-loop stage, or None for closed-loop."""
    kind = stage["kind"]
    dur = float(stage["dur_s"])
    if kind == "burst":
        return burst_schedule_ns(dur, stage["period_ms"], stage["width_ms"], stage["reqs"], stage.get("offset_us", 0))
    if kind == "poisson":
        from clients import build_poisson_schedule_ns
        return sorted(build_poisson_schedule_ns(dur, rate_rps=float(stage["rate_rps"]), seed=int(seed)))
    if kind == "closed":
        return None
    raise ValueError("unsupported stage kind " + str(kind))


def timed_switch(child, parent, target, ref_ns, monotonic_ns=time.monotonic_ns):
    """Write child cpu.max, read it back and verify parent stayed unchanged.
    Returns a dict of absolute monotonic timestamps and the readback text."""
    expected = SETTING_TEXT[target]
    parent_before = parent.joinpath("cpu.max").read_text().strip() if parent is not None else None
    if parent is not None and parent_before != PARENT_EXPECTED:
        raise RuntimeError("parent cpu.max changed before write: " + repr(parent_before))
    ws = monotonic_ns()
    child.joinpath("cpu.max").write_text(expected + "\n")
    we = monotonic_ns()
    rb_text = child.joinpath("cpu.max").read_text().strip()
    rns = monotonic_ns()
    if rb_text != expected:
        raise RuntimeError("readback mismatch: wrote %r read %r" % (expected, rb_text))
    parent_after = parent.joinpath("cpu.max").read_text().strip() if parent is not None else None
    if parent is not None and parent_after != PARENT_EXPECTED:
        raise RuntimeError("parent cpu.max changed after write: " + repr(parent_after))
    return {
        "switched": True,
        "write_start_ns": ws - ref_ns,
        "write_end_ns": we - ref_ns,
        "readback_ns": rns - ref_ns,
        "write_ns": we - ws,
        "readback_dur_ns": rns - we,
        "actual_setting": rb_text,
        "parent_setting": parent_after or "none",
    }


def window_geometry(stage_starts_ns, stage_ends_ns, n_win):
    """Classify every global 400 ms window against stage boundaries.
    PURE: window lies completely inside one stage. MIXED: straddles >= 1 boundary.
    Also returns per-stage covered-by-PURE time and uncovered time."""
    starts = list(stage_starts_ns)
    geo = []
    covered = [0] * len(starts)
    for gw in range(n_win):
        ws = gw * WIN_NS
        we = ws + WIN_NS
        i = bisect.bisect_right(starts, ws) - 1
        if i >= 0 and we <= stage_ends_ns[i] and ws >= stage_starts_ns[i]:
            geo.append({"window_class": "PURE", "stage": i, "stage_span": "", "n_boundaries": 0})
            covered[i] += WIN_NS
        else:
            parts = []
            for j in range(len(starts)):
                ov = max(0, min(we, stage_ends_ns[j]) - max(ws, stage_starts_ns[j]))
                if ov > 0:
                    parts.append("%d:%d" % (j, ov))
            geo.append({"window_class": "MIXED", "stage": -1, "stage_span": ";".join(parts), "n_boundaries": len(parts) - 1})
    uncovered = [stage_ends_ns[j] - stage_starts_ns[j] - covered[j] for j in range(len(starts))]
    return geo, covered, uncovered


async def run_sequence(sock_path, adapter, cfg, cg_ctx, controller, n_conns=16, shadow=False, keep_records=True):
    """Execute one arm over cfg['stages'] continuously. Returns summaries, window rows, per-request records."""
    from clients import quantile_sorted, summarize_latencies_ms

    child = cg_ctx.get("child") if cg_ctx else None
    parent = cg_ctx.get("parent") if cg_ctx else None
    arm = cfg["arm"]
    stages = cfg["stages"]
    n_stages = len(stages)
    stage_ns = [int(round(float(s["dur_s"]) * 1e9)) for s in stages]
    stage_starts = []
    acc = 0
    for d in stage_ns:
        stage_starts.append(acc)
        acc += d
    total_ns = acc
    if total_ns % WIN_NS != 0:
        raise ValueError("measured stages must sum to a whole number of 400 ms windows")
    stage_ends = [stage_starts[i] + stage_ns[i] for i in range(n_stages)]
    n_win = total_ns // WIN_NS
    geo, covered_ns, uncovered_ns = window_geometry(stage_starts, stage_ends, n_win)
    seed0 = int(cfg.get("seed", 0))
    offset_us = int(cfg.get("offset_us", 0))

    # Precompute all schedules BEFORE the clock origin.
    scheds = []
    for j, s in enumerate(stages):
        s2 = dict(s)
        s2["offset_us"] = offset_us
        scheds.append(build_schedule(s2, seed0 + 7919 * j))

    conns = [await aio.open_unix_connection(str(sock_path)) for _ in range(n_conns)]
    try:
        # warm-up on the 200 ms / 40 ms schedule, not measured, pinned phase 0
        warm_s = float(cfg.get("warm_s", 5.0))
        if warm_s > 0:
            wcfg = {"kind": "burst", "period_ms": 200, "width_ms": 40, "reqs": 600, "dur_s": warm_s, "offset_us": 0}
            warm_sched = build_schedule(wcfg, seed0 + 7)
            t0_w = time.monotonic_ns() + 20_000_000

            async def _warm(k):
                r, w = conns[k]
                sem = aio.Semaphore(64)
                in_flight = 0
                finished = False
                cond = aio.Condition()

                async def _rx():
                    nonlocal in_flight
                    while True:
                        async with cond:
                            await cond.wait_for(lambda: in_flight > 0 or finished)
                            if in_flight == 0 and finished:
                                return
                        await adapter.read_reply(r)
                        sem.release()
                        async with cond:
                            in_flight -= 1
                            cond.notify_all()

                rx = aio.create_task(_rx())
                for idx in range(k, len(warm_sched), n_conns):
                    tgt = t0_w + warm_sched[idx]
                    while time.monotonic_ns() < tgt:
                        rem = (tgt - time.monotonic_ns()) / 1e9
                        if rem > 0.0004:
                            await aio.sleep(rem - 0.00015)
                        else:
                            await aio.sleep(0)
                    await sem.acquire()
                    async with cond:
                        in_flight += 1
                        cond.notify_all()
                    w.write(adapter.build_request(idx))
                    await w.drain()
                async with cond:
                    finished = True
                    cond.notify_all()
                await rx

            await aio.gather(*(_warm(k) for k in range(n_conns)))

        ref_ns = time.monotonic_ns() + 50_000_000
        stage_records = [[] for _ in range(n_stages)]
        win_lats = [[] for _ in range(n_win)]
        win_offered = [0] * n_win
        win_slots = [[0] * N_SLOTS for _ in range(n_win)]
        win_rows = []
        # actual configuration timeline: list of (readback_rel_ns, setting_text)
        timeline = [(0, (child / "cpu.max").read_text().strip() if child is not None else arm)]
        err_box = []

        def _mark_offer(ts_rel_ns):
            if 0 <= ts_rel_ns < total_ns:
                gw = ts_rel_ns // WIN_NS
                sl = min(N_SLOTS - 1, (ts_rel_ns % WIN_NS) // SLOT_NS)
                win_offered[gw] += 1
                win_slots[gw][sl] += 1

        async def _worker(k):
            r, w = conns[k]
            for stg_idx, stg in enumerate(stages):
                origin = stage_starts[stg_idx]
                sched = scheds[stg_idx]
                if sched is not None:
                    sem = aio.Semaphore(64)
                    pending = []
                    finished = False
                    cond = aio.Condition()

                    async def _rx():
                        while True:
                            async with cond:
                                await cond.wait_for(lambda: len(pending) > 0 or finished)
                                if not pending and finished:
                                    return
                                idx_i, a_abs, s_rel = pending.pop(0)
                            await adapter.read_reply(r)
                            d_abs = time.monotonic_ns()
                            sem.release()
                            stage_records[stg_idx].append((k, idx_i, ref_ns + a_abs, ref_ns + s_rel, d_abs))
                            d_rel = d_abs - ref_ns
                            if 0 <= d_rel < total_ns:
                                win_lats[d_rel // WIN_NS].append((d_rel - a_abs) / 1e6)

                    rx = aio.create_task(_rx())
                    for idx in range(k, len(sched), n_conns):
                        a_abs = origin + sched[idx]
                        tgt = ref_ns + a_abs
                        while time.monotonic_ns() < tgt:
                            rem = (tgt - time.monotonic_ns()) / 1e9
                            if rem > 0.0004:
                                await aio.sleep(rem - 0.00015)
                            else:
                                await aio.sleep(0)
                        await sem.acquire()
                        s_rel = time.monotonic_ns() - ref_ns
                        _mark_offer(s_rel)
                        async with cond:
                            pending.append((idx, a_abs, s_rel))
                            cond.notify_all()
                        w.write(adapter.build_request(idx))
                        await w.drain()
                    async with cond:
                        finished = True
                        cond.notify_all()
                    await rx
                else:
                    stg_end = ref_ns + stage_ends[stg_idx]
                    idx = 0
                    while time.monotonic_ns() < stg_end:
                        s_rel = time.monotonic_ns() - ref_ns
                        if s_rel >= stage_ends[stg_idx]:
                            break
                        _mark_offer(s_rel)
                        w.write(adapter.build_request(idx))
                        await w.drain()
                        await adapter.read_reply(r)
                        d_abs = time.monotonic_ns()
                        d_rel = d_abs - ref_ns
                        stage_records[stg_idx].append((k, idx, ref_ns + s_rel, ref_ns + s_rel, d_abs))
                        if 0 <= d_rel < total_ns:
                            win_lats[d_rel // WIN_NS].append((d_rel - s_rel) / 1e6)
                        idx += 1

        async def _supervisor():
            for gw in range(n_win):
                due = ref_ns + (gw + 1) * WIN_NS
                while time.monotonic_ns() < due:
                    rem = (due - time.monotonic_ns()) / 1e9
                    if rem > 0.001:
                        await aio.sleep(rem - 0.0005)
                    else:
                        await aio.sleep(0)
                wakes = time.monotonic_ns()
                wakes_rel = wakes - ref_ns
                delay_ns = max(0, wakes_rel - (gw + 1) * WIN_NS)
                lats = sorted(win_lats[gw])
                q99 = quantile_sorted(lats, 0.99)
                slot_counts = win_slots[gw]
                active_frac = sum(1 for c in slot_counts if c > 0) / N_SLOTS
                mean_sc = sum(slot_counts) / N_SLOTS
                slot_cv = (statistics.pstdev(slot_counts) / mean_sc) if mean_sc > 0 else 0.0
                n_off = win_offered[gw]
                n_done = len(lats)
                g = geo[gw]
                row = {
                    "stage": g["stage"],
                    "window_class": g["window_class"],
                    "stage_span": g["stage_span"],
                    "n_boundaries": g["n_boundaries"],
                    "win_global": gw,
                    "win_start_ns": ref_ns + gw * WIN_NS,
                    "win_end_ns": ref_ns + (gw + 1) * WIN_NS,
                    "wake_ns": wakes,
                    "delay_ns": delay_ns,
                    "n_completed": n_done,
                    "n_offered": n_off,
                    "sched_rps": round(n_off / (WIN_MS / 1000.0), 2),
                    "comp_rps": round(n_done / (WIN_MS / 1000.0), 2),
                    "active_slot_frac": round(active_frac, 4),
                    "slot_cv": round(slot_cv, 4),
                    "q99_ms": round(q99, 4),
                    "arm": arm,
                    "classifier_mode": "static",
                    "previous": arm,
                    "target": arm,
                    "inferred_mode": "",
                    "action": "none",
                    "actual_setting": timeline[-1][1],
                    "decision_cost_ns": 0,
                    "switched": False,
                    "rollback": False,
                    "shadow": bool(shadow),
                }
                if controller is not None:
                    t_dec0 = time.monotonic_ns()
                    desired, info = controller.step(n_done, n_off, active_frac, slot_cv, q99, WIN_MS / 1000.0)
                    t_dec1 = time.monotonic_ns()
                    row.update({
                        "classifier_mode": info["classifier_mode"],
                        "previous": info["previous"],
                        "target": info["target"],
                        "inferred_mode": info["inferred_mode"],
                        "rollback": info["rollback"],
                        "decision_cost_ns": t_dec1 - t_dec0,
                    })
                    if info["switched"]:
                        if shadow:
                            row["action"] = "shadow_no_write"
                            row["switched"] = True
                        else:
                            try:
                                sw = timed_switch(child, parent, desired, ref_ns)
                            except Exception as e:
                                err_box.append(repr(e))
                                raise
                            row.update({k: sw[k] for k in ("write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns")})
                            row["actual_setting"] = sw["actual_setting"]
                            row["parent_setting"] = sw["parent_setting"]
                            row["switched"] = True
                            row["action"] = "write_" + desired
                            timeline.append((sw["readback_ns"], sw["actual_setting"]))
                    else:
                        row["actual_setting"] = timeline[-1][1]
                win_rows.append(row)

        await aio.gather(_supervisor(), *(_worker(k) for k in range(n_conns)))

        stage_summaries = []
        steady_cutoff_ns = 1_000_000_000 if min(float(s["dur_s"]) for s in stages) >= 5.0 else int(0.2 * min(stage_ns))
        for stg_idx, stg in enumerate(stages):
            recs = stage_records[stg_idx]
            origin = stage_starts[stg_idx]
            lats_all = [(d - a) / 1e6 for (_, _, a, _, d) in recs]
            disp_all = [max(0, s - a) / 1e6 for (_, _, a, s, _) in recs]
            resp_all = [(d - s) / 1e6 for (_, _, _, s, d) in recs]
            recs_steady = [r for r in recs if (r[2] - ref_ns - origin) >= steady_cutoff_ns]
            lats_st = [(d - a) / 1e6 for (_, _, a, _, d) in recs_steady]
            sched_ref = scheds[stg_idx]
            sched_n = len(sched_ref) if sched_ref is not None else len(recs)
            d_s = stage_ns[stg_idx] / 1e9
            stage_summaries.append({
                "stage": stg_idx,
                "mode": stg.get("label", stg["kind"]),
                "stage_start_ns": ref_ns + origin,
                "stage_end_ns": ref_ns + stage_ends[stg_idx],
                "n": len(recs),
                "sched_n": sched_n,
                "sched_rps": round(sched_n / d_s, 3),
                "comp_rps": round(len(recs) / d_s, 3),
                "rps": round(len(recs) / d_s, 3),
                "steady_cutoff_rel_ns": steady_cutoff_ns,
                "pure_covered_ns": covered_ns[stg_idx],
                "uncovered_ns": uncovered_ns[stg_idx],
                "latency": summarize_latencies_ms(lats_all),
                "steady_latency": summarize_latencies_ms(lats_st),
                "dispatch": summarize_latencies_ms(disp_all),
                "response": summarize_latencies_ms(resp_all),
                "late_replies": sum(1 for x in lats_all if x > DEADLINE_MS),
                "late_replies_steady": sum(1 for x in lats_st if x > DEADLINE_MS),
                "deadline_ms": DEADLINE_MS,
            })
        return {"stage_summaries": stage_summaries, "windows": win_rows, "stage_records": stage_records if keep_records else None, "error": err_box[0] if err_box else ""}
    finally:
        for _, w in conns:
            w.close()
        for _, w in conns:
            try:
                await w.wait_closed()
            except Exception:
                pass