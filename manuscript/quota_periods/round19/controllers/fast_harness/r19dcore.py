"""Round 19 live harness core derived from Round 18 frozen core. Retains the passive online Meter from round17/online_meter.py fed at every actual client send/reply event, the round17 Policy/Guard rules, synchronous
Guard shadow logging in every arm, and explicit window deadline/decision/write/
readback/effect-proxy accounting."""
from __future__ import annotations

import asyncio as aio
import gzip
import json
import math
import statistics
import struct
import time
import time as _time
from collections import deque
from pathlib import Path

from online_meter import Meter
from policy import Policy

WIN_MS = 400
N_SLOTS = 20
WIN_NS = WIN_MS * 1_000_000
WIN_US = WIN_MS * 1_000
SLOT_NS = WIN_NS // N_SLOTS
SLOT_US = WIN_US // N_SLOTS
DEADLINE_MS = 250.0
SETTING_TEXT = {"H5": "2550 5000", "H100": "51000 100000"}
TEXT_TO_SETTING = {v: k for k, v in SETTING_TEXT.items()}
PARENT_EXPECTED = "50000 100000"
WARM_S = 5.0
POLICY_RULES = {"Original": "original", "Sparse": "sparse", "busy_only": "busy_only"}
SUPPORTED_RULES = set(POLICY_RULES.values()) | {"guard", "boundary", "busy50", "busy100", "busy200", "p6", "p7"}


def base_arm(arm, cfg=None):
    """Base cgroup setting before any controller/scheduled action. R19 arms must specify initial in cfg."""
    if cfg is not None:
        init = cfg.get("initial", "H5")
        if init not in ("H5", "H100"):
            raise ValueError("bad initial setting " + str(init))
        return init
    if arm == "H100":
        return "H100"
    if arm in ("H5", "Original", "Sparse", "busy_only"):
        return "H5"
    raise ValueError("unknown arm " + str(arm))


def make_controllers(arm, cfg=None):
    """Return (live_policy_or_None, guard/shadow policy or None). Fresh per run.
    R19 cfg fields: controller (rule name), guard_shadow(bool), guard_rule(default guard), guard_threshold."""
    if cfg is None:
        live = Policy(POLICY_RULES[arm], threshold=.95) if arm in POLICY_RULES else None
        return live, Policy("guard", threshold=.95)
    rule = cfg.get("controller")
    if rule is not None and rule not in SUPPORTED_RULES:
        raise ValueError("unsupported controller " + str(rule))
    live = Policy(rule, threshold=float(cfg.get("threshold", .95)), **cfg.get("controller_args", {})) if rule else None
    guard = None
    if cfg.get("guard_shadow", True):
        grule = cfg.get("guard_rule", "guard")
        if grule not in SUPPORTED_RULES:
            raise ValueError("unsupported guard rule " + str(grule))
        guard = Policy(grule, threshold=float(cfg.get("guard_threshold", .95)), **cfg.get("guard_args", {}))
    return live, guard


def build_burst_schedule_stage(dur_s, period_ms, width_ms, reqs_per_frame, offset_ms):
    """Exact full-period stage burst schedule, identical formula to Round 16."""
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
            t = base + ((2 * i + 1) * W) // (2 * reqs_per_frame)
            out.append(t % dur_ns)
    out.sort()
    wrapped_pulses = 0
    wrapped_requests = 0
    for k in range(n_frames):
        start = (k * P + off) % dur_ns
        if start + W > dur_ns:
            wrapped_pulses += 1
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
    if stage["kind"] == "burst":
        return build_burst_schedule_stage(stage["dur_s"], stage["period_ms"], stage["width_ms"], stage["reqs"], offset_ms)
    if stage["kind"] in ("closed", "closed_think"):
        dur_ns = int(round(float(stage["dur_s"]) * 1e9))
        return None, {"planned_n": None, "dur_ns": dur_ns, "kind": stage["kind"]}
    raise ValueError("unknown stage kind " + str(stage["kind"]))


def timed_switch(child, parent, target, ref_ns, monotonic_ns=time.monotonic_ns):
    """Write child cpu.max, verify readback, verify parent unchanged; return relative-ns times."""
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
        "readback_text": rb_text,
        "actual_setting": TEXT_TO_SETTING[rb_text],
        "parent_setting": parent_after or "none",
    }


class RollingBusy:
    """Exact trailing-window fraction of time with >=1 outstanding request, updated at actual events in microseconds."""
    def __init__(self, window_us):
        self.window_us = int(window_us)
        self.pending = 0
        self.busy_start = None
        self.closed = deque()
    def event(self, t_us, delta):
        t_us = int(t_us)
        before = self.pending
        self.pending += int(delta)
        if self.pending < 0:
            raise RuntimeError("RollingBusy negative pending")
        if before == 0 and self.pending > 0:
            self.busy_start = t_us
        elif before > 0 and self.pending == 0:
            self.closed.append((self.busy_start, t_us))
            self.busy_start = None
    def ratio(self, t_us):
        lo = int(t_us) - self.window_us
        while self.closed and self.closed[0][1] < lo:
            self.closed.popleft()
        total = 0
        for s, e in self.closed:
            total += max(0, min(e, int(t_us)) - max(s, lo))
        if self.pending > 0 and self.busy_start is not None:
            total += max(0, int(t_us) - max(self.busy_start, lo))
        return min(1.0, max(0.0, total / self.window_us))


class WindowCache:
    """Cache of Meter-returned completed windows keyed by increasing end time (us).
    Every returned window is consumed exactly once in order; regression/duplicate/
    missing windows are hard errors."""
    def __init__(self):
        self.pending = []
        self.consumed_up_to = None
        self.total_returned = 0
        self.total_consumed = 0

    def add(self, wins):
        for w in wins:
            if len(w) != 3:
                raise RuntimeError("bad meter window tuple")
            end_us, busy, pending = int(w[0]), float(w[1]), int(w[2])
            if end_us <= 0 or end_us % WIN_US != 0:
                raise RuntimeError("bad meter window end_us %r" % (end_us,))
            if not (0.0 <= busy <= 1.0):
                raise RuntimeError("meter busy out of range %r" % (busy,))
            if pending < 0:
                raise RuntimeError("meter negative pending %r" % (pending,))
            if self.pending and end_us <= self.pending[-1][0]:
                raise RuntimeError("meter window end not increasing: prev=%d new=%d" % (self.pending[-1][0], end_us))
            if self.consumed_up_to is not None and end_us <= self.consumed_up_to:
                raise RuntimeError("duplicate/replayed window end %d already consumed up to %d" % (end_us, self.consumed_up_to))
            self.pending.append((end_us, busy, pending))
            self.total_returned += 1

    def pop_expected(self, expected_end_us):
        if not self.pending:
            raise RuntimeError("missed window: empty cache while expecting %d" % expected_end_us)
        end_us, busy, pending = self.pending.pop(0)
        if end_us != expected_end_us:
            raise RuntimeError("window end mismatch: got %d expected %d" % (end_us, expected_end_us))
        if self.consumed_up_to is not None and end_us <= self.consumed_up_to:
            raise RuntimeError("window consumed twice/backwards: %d after %d" % (end_us, self.consumed_up_to))
        self.consumed_up_to = end_us
        self.total_consumed += 1
        return end_us, busy, pending

    def drain_after(self, formal_end_us):
        out = []
        while self.pending:
            end_us, busy, pending = self.pending.pop(0)
            if end_us <= formal_end_us:
                raise RuntimeError("unconsumed formal window %d after supervisor end %d" % (end_us, formal_end_us))
            if self.consumed_up_to is not None and end_us <= self.consumed_up_to:
                raise RuntimeError("postrun window order violation")
            self.consumed_up_to = end_us
            self.total_consumed += 1
            out.append((end_us, busy, pending))
        return out


async def run_sequence(sock_path, adapter, cfg, cg_ctx, arm, n_conns=16, shadow=False, counting=True):
    """Execute one arm-run. Online Meter is fed at actual send/reply events and
    by supervisor advance; its returned windows are cached by end time and consumed
    once. Controllers see only completed-window features; never stage labels."""
    from clients import quantile_sorted, summarize_latencies_ms

    child = cg_ctx.get("child") if cg_ctx else None
    parent = cg_ctx.get("parent") if cg_ctx else None
    stages = cfg["stages"]
    offset_ms = int(cfg.get("offset_ms", 0))
    n_stages = len(stages)
    if n_stages < 1:
        raise ValueError("need at least one stage per arm-run")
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
    total_us = total_ns // 1000
    stage_win = [stage_ns[i] // WIN_NS for i in range(n_stages)]
    if any(stage_ns[i] % WIN_NS != 0 for i in range(n_stages)):
        raise ValueError("each stage must contain whole 400 ms windows")
    stage_of_gw = []
    for i in range(n_stages):
        stage_of_gw.extend([i] * stage_win[i])
    if len(stage_of_gw) != n_win:
        raise AssertionError("window/stage geometry mismatch")

    scheds = []
    sched_metas = []
    for j, s in enumerate(stages):
        sched, meta = build_stage_schedule(s, offset_ms)
        scheds.append(sched)
        sched_metas.append(meta)

    conns = [await aio.open_unix_connection(str(sock_path)) for _ in range(n_conns)]
    warm_info = {"warm_s": 0.0, "warm_expected": 0, "warm_replies": 0, "warm_drain_ns": 0}
    try:
        # ---- common 5 s B200 warm-up, not measured; no warm events enter measured Meter
        warm_s = float(cfg.get("warm_s", WARM_S))
        if warm_s > 0:
            warm_sched, _ = build_burst_schedule_stage(warm_s, 200, 40, 600, 0)
            t0_w = time.monotonic_ns() + 20_000_000
            warm_replies = [0] * n_conns

            async def _warm(k):
                r, w = conns[k]
                sem = aio.Semaphore(64)
                q = aio.Queue()

                async def _warm_rx():
                    while True:
                        item = await q.get()
                        if item is None:
                            return
                        await adapter.read_reply(r)
                        sem.release()
                        warm_replies[k] += 1

                rx = aio.create_task(_warm_rx())
                for idx in range(k, len(warm_sched), n_conns):
                    tgt = t0_w + warm_sched[idx]
                    while time.monotonic_ns() < tgt:
                        rem = (tgt - time.monotonic_ns()) / 1e9
                        if rem > 0.0004:
                            await aio.sleep(rem - 0.00015)
                        else:
                            await aio.sleep(0)
                    await sem.acquire()
                    q.put_nowait(idx)
                    w.write(adapter.build_request(idx))
                    await w.drain()
                q.put_nowait(None)
                await rx

            await aio.gather(*(_warm(k) for k in range(n_conns)))
            warm_info["warm_s"] = warm_s
            warm_info["warm_expected"] = len(warm_sched)
            warm_info["warm_replies"] = sum(warm_replies)
            warm_info["warm_drain_ns"] = max(0, time.monotonic_ns() - (t0_w + int(round(warm_s * 1e9))))
            if sum(warm_replies) != len(warm_sched):
                raise RuntimeError("warm-up reply count mismatch: %d != %d" % (sum(warm_replies), len(warm_sched)))

        # ---- fresh measured clock and fresh Meter: no warm-up pending/window residue
        ref_ns = time.monotonic_ns() + 50_000_000
        meter = Meter(start=0)
        cache = WindowCache()
        if meter.pending != 0 or meter.last != 0 or meter.end != WIN_US:
            raise RuntimeError("fresh Meter is not clean")
        want_initial = base_arm(arm, cfg)
        initial_setting = TEXT_TO_SETTING[(child / "cpu.max").read_text().strip()] if child is not None else want_initial
        if initial_setting != want_initial:
            raise RuntimeError("initial cgroup setting %r != base arm %r" % (initial_setting, want_initial))
        current_setting = initial_setting
        last_effective_ns = 0
        timeline = [(0, initial_setting)]
        switch_events = []
        control_events = []
        mon = cfg.get("monitor", "full")
        if mon not in ("M0", "M1", "M2", "M3", "full"):
            raise ValueError("bad monitor mode " + str(mon))
        use_meter = (mon != "M0")
        forced_write_mode = cfg.get("forced_write_mode", "")
        if forced_write_mode not in ("", "every_window"):
            raise ValueError("bad forced_write_mode " + str(forced_write_mode))
        scheduled = list(cfg.get("scheduled_switches", []))

        stage_records = [[] for _ in range(n_stages)]
        win_offered = [0] * n_win
        win_slots = [[0] * N_SLOTS for _ in range(n_win)]
        win_completed = [0] * n_win
        win_lats = [[] for _ in range(n_win)]
        win_late = [0] * n_win
        win_rows = []
        err_box = []
        meter_stats = {"event_calls": 0, "advance_calls": 0, "event_plus": 0, "event_minus": 0,
                       "max_meter_last_us": 0, "drain_windows_after_formal": 0,
                       "meter_event_cost_ns": 0, "meter_advance_cost_ns": 0, "monitor_mode": mon}

        live_policy, guard_policy = make_controllers(arm, cfg)
        fast_mode = bool(live_policy is not None and int(cfg.get("decision_ms", 400)) != 400 and child is not None)
        decision_ms = int(cfg.get("decision_ms", 400)) if fast_mode else 400
        window_ms = int(cfg.get("window_ms", decision_ms))
        decision_us = decision_ms * 1000; window_us = window_ms * 1000
        rb = RollingBusy(window_us) if fast_mode else None
        sendq = deque() if fast_mode else None

        def _now_rel_us():
            return (time.monotonic_ns() - ref_ns) // 1000

        def _feed_event(t_us, delta):
            if not use_meter:
                return None
            t_us = int(t_us)
            if fast_mode:
                rb.event(t_us, delta)
                if delta == 1:
                    sendq.append(t_us)
                    while sendq and sendq[0] < t_us - window_us:
                        sendq.popleft()
            _c0 = _time.perf_counter_ns()
            out = meter.event(t_us, delta)
            _c1 = _time.perf_counter_ns()
            meter_stats["meter_event_cost_ns"] += (_c1 - _c0)
            cache.add(out)
            meter_stats["event_calls"] += 1
            if delta == 1:
                meter_stats["event_plus"] += 1
            else:
                meter_stats["event_minus"] += 1
            if t_us > meter_stats["max_meter_last_us"]:
                meter_stats["max_meter_last_us"] = t_us
            return out

        def _advance(t_us):
            if not use_meter:
                return None
            t_us = int(t_us)
            _c0 = _time.perf_counter_ns()
            out = meter.advance(t_us)
            _c1 = _time.perf_counter_ns()
            meter_stats["meter_advance_cost_ns"] += (_c1 - _c0)
            cache.add(out)
            meter_stats["advance_calls"] += 1
            if t_us > meter_stats["max_meter_last_us"]:
                meter_stats["max_meter_last_us"] = t_us
            return out

        def _mark_send(s_us):
            gw = s_us // WIN_US
            if 0 <= gw < n_win:
                win_offered[gw] += 1
                sl = min(N_SLOTS - 1, (s_us % WIN_US) // SLOT_US)
                win_slots[gw][sl] += 1

        def _mark_reply(d_us, a_rel_ns, d_rel_ns):
            gw = d_us // WIN_US
            if 0 <= gw < n_win:
                lat_ms = (d_rel_ns - a_rel_ns) / 1e6
                win_completed[gw] += 1
                win_lats[gw].append(lat_ms)
                if lat_ms > DEADLINE_MS:
                    win_late[gw] += 1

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
                    sem = aio.Semaphore(64)
                    q = aio.Queue()

                    async def _rx():
                        while True:
                            item = await q.get()
                            if item is None:
                                return
                            idx_i, a_rel, s_rel = item
                            await adapter.read_reply(r)
                            d_abs = time.monotonic_ns()
                            d_rel = d_abs - ref_ns
                            d_us = d_rel // 1000
                            _feed_event(d_us, -1)
                            _mark_reply(d_us, a_rel, d_rel)
                            sem.release()
                            stage_records[stg_idx].append((k, idx_i, a_rel, s_rel, d_rel))

                    rx = aio.create_task(_rx())
                    for idx in range(k, len(sched), n_conns):
                        a_rel = origin + sched[idx]
                        tgt = ref_ns + a_rel
                        await _sleep_until(tgt)
                        await sem.acquire()
                        w.write(adapter.build_request(idx))
                        s_abs = time.monotonic_ns()
                        s_rel = s_abs - ref_ns
                        s_us = s_rel // 1000
                        if s_us < 0:
                            raise RuntimeError("negative send timestamp before measured origin")
                        _feed_event(s_us, 1)
                        _mark_send(s_us)
                        q.put_nowait((idx, a_rel, s_rel))
                        await w.drain()
                    q.put_nowait(None)
                    await rx
                else:
                    stg_end_rel = stage_ends[stg_idx]
                    await _sleep_until(ref_ns + origin)
                    idx = 0
                    while True:
                        s_abs = time.monotonic_ns()
                        s_rel = s_abs - ref_ns
                        if s_rel >= stg_end_rel:
                            break
                        w.write(adapter.build_request(idx))
                        s_us = s_rel // 1000
                        if s_us < 0:
                            raise RuntimeError("negative closed send timestamp")
                        _feed_event(s_us, 1)
                        _mark_send(s_us)
                        await w.drain()
                        await adapter.read_reply(r)
                        d_abs = time.monotonic_ns()
                        d_rel = d_abs - ref_ns
                        d_us = d_rel // 1000
                        _feed_event(d_us, -1)
                        _mark_reply(d_us, s_rel, d_rel)
                        stage_records[stg_idx].append((k, idx, s_rel, s_rel, d_rel))
                        idx += 1
                        _think_ms = float(stg.get("think_ms", 0.0) or 0.0)
                        if _think_ms > 0:
                            await aio.sleep(_think_ms / 1000.0)

        async def _fast_controller_loop():
            nonlocal current_setting, last_effective_ns
            total_ns = stage_ends[-1]
            k = 1
            while True:
                due_us = k * decision_us
                if due_us * 1000 >= total_ns:
                    break
                due_rel_ns = due_us * 1000
                await _sleep_until(ref_ns + due_rel_ns)
                wake_rel_ns = time.monotonic_ns() - ref_ns
                tb0 = time.monotonic_ns()
                b = rb.ratio(due_us)
                rate = len(sendq) / (window_us / 1e6)
                prev = "H100" if live_policy.h100 else "H5"
                if live_policy.rule in ("p6", "p7"):
                    want, changed, _info = live_policy.step(rate, 0.0, 0.0, b, rb.pending > 0, extra={"busy_window": b, "pending": rb.pending, "window_ms": window_ms})
                else:
                    want, changed = live_policy.step(rate, 0.0, 0.0, b, rb.pending > 0, extra={"busy_window": b})
                tb1 = time.monotonic_ns()
                target = "H100" if want else "H5"
                ev = {"tick": k, "tick_ms": due_us / 1000.0, "mode": "fast", "at_ms": due_us / 1000.0,
                      "due_rel_ns": due_rel_ns, "wake_rel_ns": wake_rel_ns, "schedule_wake_late_ns": wake_rel_ns - due_rel_ns,
                      "decision_start_ns": tb0 - ref_ns, "decision_end_ns": tb1 - ref_ns, "decision_cost_ns": tb1 - tb0,
                      "previous": prev, "target": target, "switched": bool(changed), "busy_short": b, "rate": rate,
                      "pending": rb.pending, "window_ms": window_ms}
                if changed:
                    sw = timed_switch(child, parent, target, ref_ns)
                    current_setting = sw["actual_setting"]; last_effective_ns = sw["readback_ns"]
                    timeline.append((sw["readback_ns"], sw["actual_setting"]))
                    ev.update(sw); ev["kind"] = "fast_control"
                    switch_events.append(ev)
                control_events.append(ev)
                k += 1

        async def _scheduled_actions():
            nonlocal current_setting, last_effective_ns
            for spec in sorted(scheduled, key=lambda s: (int(s.get("stage", 0)), float(s.get("at_ms", 0)))):
                stg_i = int(spec.get("stage", 0)); at_ms = float(spec.get("at_ms", 0.0)); target = spec.get("target", "H5")
                if target not in SETTING_TEXT:
                    raise ValueError("bad scheduled target " + str(target))
                tgt_abs = ref_ns + stage_starts[stg_i] + int(round(at_ms * 1e6))
                await _sleep_until(tgt_abs)
                due_rel_ns = tgt_abs - ref_ns
                wake_rel_ns = time.monotonic_ns() - ref_ns
                sw = timed_switch(child, parent, target, ref_ns)
                current_setting = sw["actual_setting"]
                last_effective_ns = sw["readback_ns"]
                ev = {"stage": stg_i, "at_ms": at_ms, "target": target, "due_rel_ns": due_rel_ns,
                      "wake_rel_ns": wake_rel_ns, "schedule_wake_late_ns": wake_rel_ns - due_rel_ns, **sw}
                switch_events.append(ev)
                timeline.append((sw["readback_ns"], sw["actual_setting"]))

        async def _supervisor():
            nonlocal current_setting, last_effective_ns
            for gw in range(n_win):
                due_rel_ns = (gw + 1) * WIN_NS
                await _sleep_until(ref_ns + due_rel_ns)
                wake_abs = time.monotonic_ns()
                wake_rel = wake_abs - ref_ns
                wake_us = wake_rel // 1000
                _advance(wake_us)
                expected_us = (gw + 1) * WIN_US
                if use_meter:
                    end_us, busy, pending = cache.pop_expected(expected_us)
                else:
                    end_us, busy, pending = expected_us, "", 0
                t_s0 = time.monotonic_ns()
                lats = win_lats[gw]
                lats.sort()
                q99 = quantile_sorted(lats, 0.99)
                max_lat = lats[-1] if lats else 0.0
                win_lats[gw] = []
                slot_counts = win_slots[gw]
                if counting:
                    active_frac = sum(1 for c in slot_counts if c > 0) / N_SLOTS
                    mean_sc = sum(slot_counts) / N_SLOTS
                    slot_cv = (statistics.pstdev(slot_counts) / mean_sc) if mean_sc > 0 else 0.0
                else:
                    active_frac = 0.0
                    slot_cv = 0.0
                n_off = win_offered[gw]
                n_done = len(lats) if False else win_completed[gw]
                late_n = win_late[gw]
                rate = n_off / (WIN_MS / 1000.0)
                boundary = (pending > 0) if use_meter else False
                t_s1 = time.monotonic_ns()
                gidx = stage_of_gw[gw]
                row = {
                    "stage": gidx, "mode": stages[gidx]["label"], "win_global": gw,
                    "win_start_ns": gw * WIN_NS, "win_end_ns": (gw + 1) * WIN_NS,
                    "deadline_ns": (gw + 1) * WIN_NS,
                    "win_start_us": gw * WIN_US, "win_end_us": (gw + 1) * WIN_US,
                    "wake_ns": wake_rel, "delay_ns": wake_rel - (gw + 1) * WIN_NS,
                    "driver_late_ns": max(0, wake_rel - (gw + 1) * WIN_NS),
                    "n_completed": n_done, "n_offered": n_off,
                    "sched_rps": round(rate, 2), "comp_rps": round(n_done / (WIN_MS / 1000.0), 2),
                    "active_slot_frac": round(active_frac, 4), "slot_cv": round(slot_cv, 4),
                    "busy": round(busy, 9) if use_meter else "", "pending_end": pending if use_meter else "", "boundary": bool(boundary),
                    "q99_ms": round(q99, 4), "late_replies": late_n, "max_latency_ms": round(max_lat, 4),
                    "sample_cost_ns": t_s1 - t_s0, "arm": arm,
                    "classifier_mode": "", "previous": "", "target": "", "inferred_mode": "",
                    "action": "none", "switched": False, "rollback": False,
                    "decision_start_ns": 0, "decision_end_ns": 0, "decision_cost_ns": 0,
                    "guard_previous": "", "guard_target": "", "guard_switched": False, "guard_rollback": False,
                    "guard_decision_start_ns": 0, "guard_decision_end_ns": 0, "guard_decision_cost_ns": 0,
                    "guard_action": "none", "guard_shadow": bool(guard_policy is not None),
                    "write_start_ns": "", "write_end_ns": "", "readback_ns": "", "write_ns": "", "readback_dur_ns": "",
                    "readback_text": "", "parent_setting": "",
                    "actual_setting": current_setting, "effective_proxy_ns": last_effective_ns,
                    "effective_proxy_delay_ns": "", "action_effective_proxy_ns": "",
                    "shadow": bool(shadow), "counting": bool(counting),
                }
                # ---- synchronous Guard/shadow decision (same features; no write/readback; never feeds live state)
                extra = {"pending": pending, "boundary": boundary}
                if guard_policy is not None:
                    gprev = "H100" if guard_policy.h100 else "H5"
                    tg0 = time.monotonic_ns()
                    if guard_policy.rule in ("p6", "p7"):
                        gwant, gchanged, _ = guard_policy.step(rate, active_frac, slot_cv, busy, boundary, extra=extra)
                    else:
                        gwant, gchanged = guard_policy.step(rate, active_frac, slot_cv, busy, boundary)
                    tg1 = time.monotonic_ns()
                    gtarget = "H100" if gwant else "H5"
                    growback = (gprev == "H100" and gtarget == "H5")
                    row.update({"guard_previous": gprev, "guard_target": gtarget,
                                "guard_switched": bool(gchanged), "guard_rollback": bool(growback),
                                "guard_decision_start_ns": tg0 - ref_ns, "guard_decision_end_ns": tg1 - ref_ns,
                                "guard_decision_cost_ns": tg1 - tg0,
                                "guard_action": "shadow_no_write" if gchanged else "none"})
                # ---- live controller (only for adaptive arms; fast-tick arms decide in _fast_controller_loop)
                if fast_mode:
                    row.update({"classifier_mode": live_policy.rule, "previous": current_setting, "target": current_setting,
                                "switched": False, "rollback": False, "actual_setting": current_setting,
                                "effective_proxy_ns": last_effective_ns})
                elif live_policy is not None:
                    prev = "H100" if live_policy.h100 else "H5"
                    td0 = time.monotonic_ns()
                    if live_policy.rule in ("p6", "p7"):
                        want, changed, _ = live_policy.step(rate, active_frac, slot_cv, busy, boundary, extra=extra)
                    else:
                        want, changed = live_policy.step(rate, active_frac, slot_cv, busy, boundary)
                    td1 = time.monotonic_ns()
                    target = "H100" if want else "H5"
                    rollback = (prev == "H100" and target == "H5")
                    row.update({"classifier_mode": live_policy.rule, "previous": prev, "target": target,
                                "switched": bool(changed), "rollback": bool(rollback),
                                "decision_start_ns": td0 - ref_ns, "decision_end_ns": td1 - ref_ns,
                                "decision_cost_ns": td1 - td0})
                    if changed:
                        sw = timed_switch(child, parent, target, ref_ns)
                        row.update({k: sw[k] for k in ("write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "readback_text", "parent_setting", "actual_setting")})
                        row["action"] = "write_" + target
                        current_setting = sw["actual_setting"]
                        last_effective_ns = sw["readback_ns"]
                        row["effective_proxy_ns"] = last_effective_ns
                        row["effective_proxy_delay_ns"] = last_effective_ns - (gw + 1) * WIN_NS
                        row["action_effective_proxy_ns"] = last_effective_ns
                        timeline.append((sw["readback_ns"], sw["actual_setting"]))
                    else:
                        row["actual_setting"] = current_setting
                        row["effective_proxy_ns"] = last_effective_ns
                else:
                    row.update({"classifier_mode": "fixed", "previous": current_setting, "target": current_setting,
                                "switched": False, "rollback": False, "actual_setting": current_setting,
                                "effective_proxy_ns": last_effective_ns})
                # ---- B2 M3 / B3 S1: forced repeated write of the same setting at every 400 ms window boundary
                if forced_write_mode == "every_window" and child is not None:
                    sw = timed_switch(child, parent, current_setting, ref_ns)
                    row.update({k: sw[k] for k in ("write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "readback_text", "parent_setting", "actual_setting")})
                    row["action"] = "write_same_" + current_setting
                    last_effective_ns = sw["readback_ns"]
                    row["effective_proxy_ns"] = last_effective_ns
                    row["effective_proxy_delay_ns"] = last_effective_ns - (gw + 1) * WIN_NS
                    row["action_effective_proxy_ns"] = last_effective_ns
                    switch_events.append({"stage": gidx, "at_ms": (gw + 1) * WIN_MS, "target": current_setting,
                                          "kind": "forced_same_window", "due_rel_ns": (gw + 1) * WIN_NS,
                                          "wake_rel_ns": sw["write_end_ns"], "schedule_wake_late_ns": "", **sw})
                win_rows.append(row)

        t_thread0 = time.thread_time_ns()
        t_proc0 = time.process_time_ns()
        t_wall0 = time.monotonic_ns()
        tasks = [_supervisor(), *(_worker(k) for k in range(n_conns))]
        if scheduled:
            tasks.append(_scheduled_actions())
        if fast_mode:
            tasks.append(_fast_controller_loop())
        await aio.gather(*tasks)
        t_wall1 = time.monotonic_ns()
        t_proc1 = time.process_time_ns()
        t_thread1 = time.thread_time_ns()

        # ---- final drain: pending must be zero, cache windows after formal end consumed exactly once
        final_us = _now_rel_us()
        _advance(final_us)
        if use_meter:
            if meter.pending != 0:
                raise RuntimeError("measured residual pending=%d after drain" % meter.pending)
            if cache.total_consumed != n_win:
                raise RuntimeError("supervisor consumed %d windows != %d" % (cache.total_consumed, n_win))
            drain_wins = cache.drain_after(total_us)
            if cache.total_consumed != cache.total_returned:
                raise RuntimeError("window cache returned %d consumed %d" % (cache.total_returned, cache.total_consumed))
        else:
            drain_wins = []
        meter_stats["drain_windows_after_formal"] = len(drain_wins)
        meter_stats["cache_returned"] = cache.total_returned
        meter_stats["cache_consumed"] = cache.total_consumed
        meter_stats["meter_last_us"] = meter.last
        meter_stats["meter_final_pending"] = meter.pending
        meter_stats["meter_final_end_us"] = meter.end
        meter_stats["window_count"] = n_win
        if len(win_rows) != n_win:
            raise RuntimeError("window row count mismatch %d != %d" % (len(win_rows), n_win))

        stage_summaries = []
        for stg_idx, stg in enumerate(stages):
            recs = stage_records[stg_idx]
            origin = stage_starts[stg_idx]
            dur_ns = stage_ns[stg_idx]
            lats_all = [(d - a) / 1e6 for (_, _, a, s, d) in recs]
            disp_all = [max(0, s - a) / 1e6 for (_, _, a, s, d) in recs]
            resp_all = [(d - s) / 1e6 for (_, _, a, s, d) in recs]
            steady_cutoff_ns = 1_000_000_000
            recs_steady = [r for r in recs if (r[2] - origin) >= steady_cutoff_ns]
            recs_first = [r for r in recs if (r[2] - origin) < steady_cutoff_ns]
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
                "stage": stg_idx, "mode": stg.get("label", stg["kind"]), "kind": stg["kind"],
                "planned": "yes" if sched_ref is not None else "no", "dur_s": float(stg["dur_s"]), "offset_ms": offset_ms,
                "stage_start_rel_ns": origin, "stage_end_rel_ns": origin + dur_ns,
                "first_evt_rel_ns": first_evt, "last_evt_rel_ns": last_evt, "tail_n": tail_n, "tail_max_ns": tail_max,
                "planned_n": len(sched_ref) if sched_ref is not None else "", "n": len(recs),
                "sched_n": len(sched_ref) if sched_ref is not None else "",
                "sched_rps": round(len(sched_ref) / d_s, 3) if sched_ref is not None else "",
                "comp_rps": round(len(recs) / d_s, 3), "rps": round(len(recs) / d_s, 3),
                "steady_cutoff_rel_ns": steady_cutoff_ns,
                "wrapped_pulses": meta.get("wrapped_pulses", ""), "wrapped_requests": meta.get("wrapped_requests", ""),
                "latency": summarize_latencies_ms(lats_all), "steady_latency": summarize_latencies_ms(lats_st),
                "first_latency": summarize_latencies_ms(lats_first),
                "dispatch": summarize_latencies_ms(disp_all), "response": summarize_latencies_ms(resp_all),
                "late_replies": late, "late_replies_steady": late_st, "late_replies_first1s": late_first,
                "deadline_ms": DEADLINE_MS,
            }
            stage_summaries.append(ss)
        return {"stage_summaries": stage_summaries, "windows": win_rows, "stage_records": stage_records,
                "error": err_box[0] if err_box else "", "thread_cpu_ns": t_thread1 - t_thread0,
                "process_cpu_ns": t_proc1 - t_proc0, "measured_wall_ns": t_wall1 - t_wall0,
                "warm_info": warm_info, "ref_ns": ref_ns, "stage_starts_ns": stage_starts,
                "meter_stats": meter_stats, "timeline": timeline, "switch_events": switch_events, "control_events": control_events, "final_setting": current_setting}
    finally:
        for _, w in conns:
            w.close()
        for _, w in conns:
            try:
                await w.wait_closed()
            except Exception:
                pass


# ----------------------------------------------------------------------------
# R18RAW1 compact request-record archive (same record layout as R16RAW1, new magic)
# ----------------------------------------------------------------------------
RAW_MAGIC = b"R19RAW1\n"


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
    """Write R19RAW1 gzip archive: per stage varint n then records sorted by (a_us, conn, s_us, d_us):
    u8 conn, varint sched_delta, varint disp_us, varint resp_us. Times are microseconds relative to ref_ns."""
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
                    if a_us < 0 or s_us < a_us or d_us < s_us:
                        raise ValueError("non-monotonic record timestamps: a=%d s=%d d=%d" % (a, s, d))
                    tmp.append((a_us, conn, s_us, d_us))
                tmp.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
                buf = bytearray()
                _uv(buf, len(tmp))
                prev_sched = 0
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