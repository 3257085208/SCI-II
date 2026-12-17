"""Round 16 live harness core: continuous multi-stage transition driver with
periodic bursts and Closed16, the unchanged Round 14 ApcRateLiveController, the
Sparse-priority subclass (identical to Round 15 / v16 compare.py), window
accounting with fractions per 20 ms sub-slot, overhead arms and a compact
varint request-record archive format (R16RAW1).

Round 14 modules (clients.py, cgroups.py, protocol.py) are imported unchanged
from the kit directory in R14_DIR. Round 15 files are not modified.
"""
from __future__ import annotations

import asyncio as aio
import bisect
import gzip
import json
import math
import os
import statistics
import struct
import sys
import time
from pathlib import Path

WIN_MS = 400
N_SLOTS = 20
WIN_NS = WIN_MS * 1_000_000
SLOT_NS = WIN_NS // N_SLOTS
DEADLINE_MS = 250.0
SETTING_TEXT = {"H5": "2550 5000", "H100": "51000 100000"}
PARENT_EXPECTED = "50000 100000"
WARM_S = 5.0


def make_controller(arm):
    """Return a fresh controller for controller-bearing arms (adaptive / shadow / live)."""
    from clients import ApcRateLiveController

    class Sparse(ApcRateLiveController):
        def classify(self, r, f, cv):
            if f >= .85:
                return 'closed'
            if f <= .72:
                return 'burst'
            return super().classify(r, f, cv)

    if arm in ("Original", "shadow_original", "live_original"):
        return ApcRateLiveController(confirm_windows=1, mode="combined")
    if arm in ("Sparse", "shadow_sparse", "live_sparse"):
        return Sparse(confirm_windows=1, mode="combined")
    if arm in ("H5", "H100", "off", "count"):
        return None
    raise ValueError("unknown arm " + str(arm))


def arm_roles(arm):
    """(base_arm, has_controller, shadow, counting, fixed_controller) for plan arm names."""
    if arm == "H5":
        return "H5", False, False, True, False
    if arm == "H100":
        return "H100", False, False, True, False
    if arm in ("Original", "Sparse"):
        return "H5", True, False, True, False
    if arm == "off":
        return "H5", False, False, False, False
    if arm == "count":
        return "H5", False, False, True, False
    if arm in ("shadow_original", "shadow_sparse"):
        return "H5", True, True, True, False
    if arm in ("live_original", "live_sparse"):
        return "H5", True, False, True, False
    raise ValueError("unknown arm " + str(arm))


def build_burst_schedule_stage(dur_s, period_ms, width_ms, reqs_per_frame, offset_ms):
    """Full-period burst schedule for one stage.

    For every frame k = 0..dur/period-1 (exact integers by design) and every
    request i = 0..reqs-1, nominal time = k*period + offset + (2i+1)*width/(2 reqs),
    taken modulo the stage duration. Times are integer nanoseconds relative to
    stage start. Pulses that cross the stage boundary are thereby split into a
    tail near the stage end and a head near zero; both pieces are kept.
    Returns (sorted_offsets_ns, meta dict)."""
    dur_ns = int(round(float(dur_s) * 1e9))
    P = int(round(period_ms * 1e6))
    W = int(round(width_ms * 1e6))
    off = int(offset_ms) * 1_000_000
    if dur_ns % P != 0:
        raise ValueError("stage duration must be a whole number of periods")
    n_frames = dur_ns // P
    out = []
    for k in range(n_frames):
        base = k * P + off
        for i in range(reqs_per_frame):
            # (2i+1)*W/(2*reqs) in ns, integer floor
            t = base + ((2 * i + 1) * W) // (2 * reqs_per_frame)
            out.append(t % dur_ns)
    out.sort()
    # count wrapped pulses (pulse start modulo duration + W > duration)
    wrapped_pulses = 0
    wrapped_requests = 0
    for k in range(n_frames):
        start = (k * P + off) % dur_ns
        if start + W > dur_ns:
            wrapped_pulses += 1
            # count requests whose nominal within-pulse position lies in the wrapped head/near-zero piece
            thr = dur_ns - start
            for i in range(reqs_per_frame):
                within = ((2 * i + 1) * W) // (2 * reqs_per_frame)
                if within >= thr:
                    wrapped_requests += 1
    if len(out) != n_frames * reqs_per_frame:
        raise AssertionError("schedule count mismatch")
    meta = {"planned_n": len(out), "n_frames": n_frames, "period_ms": period_ms, "width_ms": width_ms,
            "reqs_per_frame": reqs_per_frame, "offset_ms": offset_ms,
            "first_sched_ns": out[0], "last_sched_ns": out[-1],
            "wrapped_pulses": wrapped_pulses, "wrapped_requests": wrapped_requests}
    return out, meta


def build_stage_schedule(stage, offset_ms):
    """Return (sorted offsets ns or None, meta)."""
    if stage["kind"] == "burst":
        return build_burst_schedule_stage(stage["dur_s"], stage["period_ms"], stage["width_ms"], stage["reqs"], offset_ms)
    if stage["kind"] == "closed":
        dur_ns = int(round(float(stage["dur_s"]) * 1e9))
        return None, {"planned_n": None, "dur_ns": dur_ns, "kind": "Closed16"}
    raise ValueError("unknown stage kind " + str(stage["kind"]))


def timed_switch(child, parent, target, ref_ns, monotonic_ns=time.monotonic_ns):
    """Write child cpu.max, read it back and verify parent stayed unchanged.
    Returns timestamps relative to ref_ns."""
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
        "write_start_ns": ws - ref_ns,
        "write_end_ns": we - ref_ns,
        "readback_ns": rns - ref_ns,
        "write_ns": we - ws,
        "readback_dur_ns": rns - we,
        "actual_setting": rb_text,
        "parent_setting": parent_after or "none",
    }


def window_geometry(stage_starts_ns, stage_ends_ns, n_win):
    """Classify global 400 ms windows (all relative to ref_ns)."""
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


async def run_sequence(sock_path, adapter, cfg, cg_ctx, controller, arm, n_conns=16, shadow=False, counting=True):
    """Execute one arm-run continuously. Returns summaries, windows, records, CPU time, warm info."""
    from clients import quantile_sorted, summarize_latencies_ms

    child = cg_ctx.get("child") if cg_ctx else None
    parent = cg_ctx.get("parent") if cg_ctx else None
    stages = cfg["stages"]
    offset_ms = int(cfg.get("offset_ms", 0))
    n_stages = len(stages)
    stage_ns = [int(round(float(s["dur_s"]) * 1e9)) for s in stages]
    stage_starts = []
    acc = 0
    for d in stage_ns:
        stage_starts.append(acc)
        acc += d
    total_ns = acc
    if total_ns % WIN_NS != 0:
        raise ValueError("measured stages must sum to whole 400 ms windows")
    stage_ends = [stage_starts[i] + stage_ns[i] for i in range(n_stages)]
    n_win = total_ns // WIN_NS
    geo, covered_ns, uncovered_ns = window_geometry(stage_starts, stage_ends, n_win)
    if any(g["window_class"] != "PURE" for g in geo):
        raise AssertionError("expected all windows PURE for whole-window-aligned stages")

    # Precompute all schedules before the clock origin.
    scheds = []
    sched_metas = []
    for j, s in enumerate(stages):
        sched, meta = build_stage_schedule(s, offset_ms)
        scheds.append(sched)
        sched_metas.append(meta)

    conns = [await aio.open_unix_connection(str(sock_path)) for _ in range(n_conns)]
    warm_info = {"warm_s": 0.0, "warm_replies": 0, "warm_drain_ns": 0}
    try:
        # ---- common 5 s B200 warm-up, not measured, fixed configs in force, no controller steps
        warm_s = float(cfg.get("warm_s", WARM_S))
        if warm_s > 0:
            warm_sched, _ = build_burst_schedule_stage(warm_s, 200, 40, 600, 0)
            t0_w = time.monotonic_ns() + 20_000_000
            warm_replies = [0] * n_conns

            async def _warm(k):
                r, w = conns[k]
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
                            pending.pop(0)
                        await adapter.read_reply(r)
                        sem.release()
                        warm_replies[k] += 1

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
                        pending.append(idx)
                        cond.notify_all()
                    w.write(adapter.build_request(idx))
                    await w.drain()
                async with cond:
                    finished = True
                    cond.notify_all()
                await rx

            await aio.gather(*(_warm(k) for k in range(n_conns)))
            warm_info["warm_s"] = warm_s
            warm_info["warm_replies"] = sum(warm_replies)
            warm_info["warm_drain_ns"] = max(0, time.monotonic_ns() - (t0_w + int(round(warm_s * 1e9))))

        ref_ns = time.monotonic_ns() + 50_000_000
        stage_records = [[] for _ in range(n_stages)]
        win_lats = [[] for _ in range(n_win)]
        win_offered = [0] * n_win
        win_slots = [[0] * N_SLOTS for _ in range(n_win)] if counting else None
        win_rows = []
        timeline = [(0, (child / "cpu.max").read_text().strip() if child is not None else arm)]
        err_box = []

        def _mark_offer(s_rel_ns):
            if 0 <= s_rel_ns < total_ns:
                gw = s_rel_ns // WIN_NS
                win_offered[gw] += 1
                if counting:
                    sl = min(N_SLOTS - 1, (s_rel_ns % WIN_NS) // SLOT_NS)
                    win_slots[gw][sl] += 1

        async def _sleep_until(tgt_abs):
            while True:
                now = time.monotonic_ns()
                if now >= tgt_abs:
                    return
                rem = (tgt_abs - now) / 1e9
                if rem > 0.0004:
                    await aio.sleep(rem - 0.00015)
                else:
                    await aio.sleep(0)

        async def _worker(k):
            r, w = conns[k]
            for stg_idx, stg in enumerate(stages):
                origin = stage_starts[stg_idx]
                origin_abs = ref_ns + origin
                sched = scheds[stg_idx]
                if sched is not None:
                    # open-loop burst stage: planned arrival attribution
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
                                idx_i, a_rel, s_rel = pending.pop(0)
                            await adapter.read_reply(r)
                            d_rel = time.monotonic_ns() - ref_ns
                            sem.release()
                            stage_records[stg_idx].append((k, idx_i, a_rel, s_rel, d_rel))
                            if 0 <= d_rel < total_ns:
                                win_lats[d_rel // WIN_NS].append((d_rel - a_rel) / 1e6)

                    rx = aio.create_task(_rx())
                    for idx in range(k, len(sched), n_conns):
                        a_rel = origin + sched[idx]
                        tgt = ref_ns + a_rel
                        await _sleep_until(tgt)
                        await sem.acquire()
                        s_rel = time.monotonic_ns() - ref_ns
                        _mark_offer(s_rel)
                        async with cond:
                            pending.append((idx, a_rel, s_rel))
                            cond.notify_all()
                        w.write(adapter.build_request(idx))
                        await w.drain()
                    async with cond:
                        finished = True
                        cond.notify_all()
                    await rx
                else:
                    # closed-loop stage: each connection sends the next request immediately after reply
                    stg_end_rel = stage_ends[stg_idx]
                    await _sleep_until(ref_ns + origin)
                    idx = 0
                    while True:
                        s_abs = time.monotonic_ns()
                        s_rel = s_abs - ref_ns
                        if s_rel >= stg_end_rel:
                            break
                        _mark_offer(s_rel)
                        w.write(adapter.build_request(idx))
                        await w.drain()
                        await adapter.read_reply(r)
                        d_rel = time.monotonic_ns() - ref_ns
                        stage_records[stg_idx].append((k, idx, s_rel, s_rel, d_rel))
                        if 0 <= d_rel < total_ns:
                            win_lats[d_rel // WIN_NS].append((d_rel - s_rel) / 1e6)
                        idx += 1

        async def _supervisor():
            for gw in range(n_win):
                due = ref_ns + (gw + 1) * WIN_NS
                await _sleep_until(due)
                wakes_rel = time.monotonic_ns() - ref_ns
                delay_ns = max(0, wakes_rel - (gw + 1) * WIN_NS)
                t_s0 = time.monotonic_ns()
                lats = sorted(win_lats[gw])
                q99 = quantile_sorted(lats, 0.99)
                win_lats[gw] = []
                if counting:
                    slot_counts = win_slots[gw]
                    active_frac = sum(1 for c in slot_counts if c > 0) / N_SLOTS
                    mean_sc = sum(slot_counts) / N_SLOTS
                    slot_cv = (statistics.pstdev(slot_counts) / mean_sc) if mean_sc > 0 else 0.0
                else:
                    active_frac = 0.0
                    slot_cv = 0.0
                n_off = win_offered[gw]
                n_done = len(lats)
                t_s1 = time.monotonic_ns()
                g = geo[gw]
                row = {
                    "stage": g["stage"],
                    "mode": stages[g["stage"]]["label"],
                    "window_class": g["window_class"],
                    "stage_span": g["stage_span"],
                    "n_boundaries": g["n_boundaries"],
                    "win_global": gw,
                    "win_start_ns": gw * WIN_NS,
                    "win_end_ns": (gw + 1) * WIN_NS,
                    "wake_ns": wakes_rel,
                    "delay_ns": delay_ns,
                    "n_completed": n_done,
                    "n_offered": n_off,
                    "sched_rps": round(n_off / (WIN_MS / 1000.0), 2),
                    "comp_rps": round(n_done / (WIN_MS / 1000.0), 2),
                    "active_slot_frac": round(active_frac, 4),
                    "slot_cv": round(slot_cv, 4),
                    "q99_ms": round(q99, 4),
                    "sample_cost_ns": t_s1 - t_s0,
                    "arm": arm,
                    "classifier_mode": "none",
                    "previous": "",
                    "target": "",
                    "inferred_mode": "",
                    "action": "none",
                    "switched": False,
                    "rollback": False,
                    "decision_cost_ns": 0,
                    "actual_setting": timeline[-1][1],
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

        # ---- measured CPU clocks: only threads/process of this Python process over measured stages
        t_thread0 = time.thread_time_ns()
        t_proc0 = time.process_time_ns()
        t_wall0 = time.monotonic_ns()
        await aio.gather(_supervisor(), *(_worker(k) for k in range(n_conns)))
        t_wall1 = time.monotonic_ns()
        t_proc1 = time.process_time_ns()
        t_thread1 = time.thread_time_ns()

        stage_summaries = []
        for stg_idx, stg in enumerate(stages):
            recs = stage_records[stg_idx]
            origin = stage_starts[stg_idx]
            dur_ns = stage_ns[stg_idx]
            lats_all = [(d - a) / 1e6 for (_, _, a, s, d) in recs]
            disp_all = [max(0, s - a) / 1e6 for (_, _, a, s, d) in recs]
            resp_all = [(d - s) / 1e6 for (_, _, a, s, d) in recs]
            steady_cutoff_ns = 1_000_000_000 if min(float(x["dur_s"]) for x in stages) >= 5.0 else int(0.2 * dur_ns)
            recs_steady = [r for r in recs if (r[2] - origin) >= steady_cutoff_ns]
            recs_first = [r for r in recs if (r[2] - origin) < 1_000_000_000]
            lats_st = [(d - a) / 1e6 for (_, _, a, s, d) in recs_steady]
            lats_first = [(d - a) / 1e6 for (_, _, a, s, d) in recs_first]
            sched_ref = scheds[stg_idx]
            meta = sched_metas[stg_idx]
            d_s = dur_ns / 1e9
            tail_n = sum(1 for (_, _, a, s, d) in recs if d > origin + dur_ns)
            tail_max = max([0] + [d - (origin + dur_ns) for (_, _, a, s, d) in recs])
            first_evt = min([a for (_, _, a, s, d) in recs]) if recs else 0
            last_evt = max([a for (_, _, a, s, d) in recs]) if recs else 0
            late = sum(1 for x in lats_all if x > DEADLINE_MS)
            late_st = sum(1 for x in lats_st if x > DEADLINE_MS)
            late_first = sum(1 for x in lats_first if x > DEADLINE_MS)
            ss = {
                "stage": stg_idx,
                "mode": stg.get("label", stg["kind"]),
                "kind": stg["kind"],
                "planned": "yes" if sched_ref is not None else "no",
                "dur_s": float(stg["dur_s"]),
                "offset_ms": offset_ms,
                "stage_start_rel_ns": origin,
                "stage_end_rel_ns": origin + dur_ns,
                "first_evt_rel_ns": first_evt,
                "last_evt_rel_ns": last_evt,
                "tail_n": tail_n,
                "tail_max_ns": tail_max,
                "planned_n": len(sched_ref) if sched_ref is not None else "",
                "n": len(recs),
                "sched_n": len(sched_ref) if sched_ref is not None else "",
                "sched_rps": round(len(sched_ref) / d_s, 3) if sched_ref is not None else "",
                "comp_rps": round(len(recs) / d_s, 3),
                "rps": round(len(recs) / d_s, 3),
                "steady_cutoff_rel_ns": steady_cutoff_ns,
                "wrapped_pulses": meta.get("wrapped_pulses", ""),
                "wrapped_requests": meta.get("wrapped_requests", ""),
                "latency": summarize_latencies_ms(lats_all),
                "steady_latency": summarize_latencies_ms(lats_st),
                "first_latency": summarize_latencies_ms(lats_first),
                "dispatch": summarize_latencies_ms(disp_all),
                "response": summarize_latencies_ms(resp_all),
                "late_replies": late,
                "late_replies_steady": late_st,
                "late_replies_first1s": late_first,
                "deadline_ms": DEADLINE_MS,
            }
            stage_summaries.append(ss)
        return {"stage_summaries": stage_summaries, "windows": win_rows, "stage_records": stage_records,
                "error": err_box[0] if err_box else "", "thread_cpu_ns": t_thread1 - t_thread0,
                "process_cpu_ns": t_proc1 - t_proc0, "measured_wall_ns": t_wall1 - t_wall0,
                "warm_info": warm_info, "ref_ns": ref_ns, "stage_starts_ns": stage_starts}
    finally:
        for _, w in conns:
            w.close()
        for _, w in conns:
            try:
                await w.wait_closed()
            except Exception:
                pass


# ----------------------------------------------------------------------------
# R16RAW1 compact request-record archive
# ----------------------------------------------------------------------------
RAW_MAGIC = b"R16RAW1\n"


def _uv(buf, x):
    if x < 0:
        raise ValueError("negative varint")
    while x >= 128:
        buf.append((x & 127) | 128)
        x >>= 7
    buf.append(x)


class VarintReader:
    def __init__(self, f):
        self.f = f
        self.buf = b""
        self.pos = 0

    def _fill(self):
        b = self.f.read(1 << 20)
        if not b:
            return False
        self.buf = b
        self.pos = 0
        return True

    def byte(self):
        if self.pos >= len(self.buf):
            if not self._fill():
                raise EOFError
        v = self.buf[self.pos]
        self.pos += 1
        return v

    def varint(self):
        shift = 0
        val = 0
        while True:
            b = self.byte()
            val |= (b & 127) << shift
            if b < 128:
                return val
            shift += 7


def write_raw_archive(path, header, stage_records):
    """Write R16RAW1 gzip binary archive. Records are microseconds relative to run ref_ns (floor ns/1000).
    Per stage: varint n, then records sorted by (sched_us, conn, sent_us, done_us):
      u8 conn, varint sched_delta (0 for first record = absolute sched_us), varint disp_us=max(0,sent-sched), varint resp_us=done-sent.
    Returns (bytes_written, sha256_hex, n_records)."""
    import hashlib
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    n_total = 0
    with open(path, "wb") as rawf:
        class HashingWriter:
            def write(self, b):
                h.update(b)
                return rawf.write(b)
            def flush(self):
                return rawf.flush()
        with gzip.GzipFile(fileobj=HashingWriter(), mode="wb", compresslevel=9, mtime=0) as g:
            g.write(RAW_MAGIC)
            g.write((json.dumps(header, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii"))
            for recs in stage_records:
                tmp = []
                for (conn, idx, a, s, d) in recs:
                    a_us = a // 1000
                    s_us = s // 1000
                    d_us = d // 1000
                    if s_us < a_us or d_us < s_us:
                        raise ValueError("non-monotonic record timestamps: a=%d s=%d d=%d" % (a, s, d))
                    tmp.append((a_us, conn, s_us, d_us))
                tmp.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
                buf = bytearray()
                _uv(buf, len(tmp))
                prev_sched = 0
                # encode the first record's sched as delta from 0 (absolute us), subsequent as delta
                for (a_us, conn, s_us, d_us) in tmp:
                    buf.append(conn & 0xFF)
                    _uv(buf, a_us - prev_sched)
                    _uv(buf, s_us - a_us)
                    _uv(buf, d_us - s_us)
                    prev_sched = a_us
                    if len(buf) >= 262144:
                        g.write(buf)
                        buf = bytearray()
                if buf:
                    g.write(buf)
                n_total += len(tmp)
    size = path.stat().st_size
    return size, h.hexdigest(), n_total


def read_raw_archive(path):
    """Independent reader for R16RAW1. Yields (header, (stage_index, list_of_(conn,sched_us,sent_us,done_us)))."""
    with gzip.open(path, "rb") as g:
        magic = g.read(len(RAW_MAGIC))
        if magic != RAW_MAGIC:
            raise ValueError("bad raw magic %r" % magic)
        header = json.loads(g.readline().decode("ascii"))
        rd = VarintReader(g)
        stages = []
        for si in range(len(header["stages"])):
            n = rd.varint()
            recs = []
            prev = 0
            for j in range(n):
                conn = rd.byte()
                ds = rd.varint()
                a = prev + ds
                disp = rd.varint()
                resp = rd.varint()
                s = a + disp
                d = s + resp
                recs.append((conn, a, s, d))
                prev = a
            stages.append(recs)
    return header, stages