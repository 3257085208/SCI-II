#!/usr/bin/env python3
"""Independent offline audit for Round 18 R18RAW1 raw archives vs result CSVs.
Does not import r18core or policy; decodes raw with its own varint decoder and replays
Policy/Guard rules independently from raw-derived window features. No stage labels feed policies."""
from __future__ import annotations
import argparse, csv, ctypes as ct, gzip, hashlib, json, math, sys, time
from pathlib import Path
import numpy as np

WIN_US = 400000; SLOT_US = 20000; N_WIN_STAGE = 140; N_STAGES = 4; N_WIN = 560; DEADLINE_MS = 250.0
SETTING_TEXT = {"H5": "2550 5000", "H100": "51000 100000"}

def load_lib(so_path):
    lib = ct.CDLL(str(so_path))
    lib.decode.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_void_p, ct.c_void_p, ct.c_int, ct.c_int64]
    lib.decode.restype = ct.c_int
    return lib

def decode_raw(lib, path, expected_records):
    blob = path.read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    data = gzip.decompress(blob)
    magic, hdr_b, payload = data.split(b"\n", 2)
    if magic != b"R18RAW1": raise ValueError("bad raw magic %r" % magic)
    hdr = json.loads(hdr_b.decode("ascii"))
    nst = len(hdr["stages"])
    counts = np.zeros(nst, dtype=np.int64)
    arr = np.empty((int(expected_records), 3), dtype=np.int64)
    rc = lib.decode(payload, len(payload), arr.ctypes.data, counts.ctypes.data, nst, int(expected_records))
    if rc != 0: raise RuntimeError("raw decode failed rc=%d" % rc)
    stages = []
    off = 0
    for c in counts.tolist():
        stages.append(arr[off:off + c].copy()); off += c
    if off != expected_records: raise RuntimeError("decoded count mismatch")
    return hdr, stages, sha, len(blob)

_sched_cache = {}
def expected_schedule_us(label, dur_s, period_ms, width_ms, reqs, offset_ms):
    key = (label, float(dur_s), int(period_ms), int(width_ms), int(reqs), int(offset_ms))
    if key in _sched_cache: return _sched_cache[key]
    dur_ns = int(round(float(dur_s) * 1e9))
    P = int(round(period_ms * 1e6)); W = int(round(width_ms * 1e6)); off = int(offset_ms) * 1_000_000
    if dur_ns % P != 0: raise ValueError("non-integer periods")
    n_frames = dur_ns // P
    out = []
    for k in range(n_frames):
        base = k * P + off
        for i in range(reqs):
            out.append((base + ((2 * i + 1) * W) // (2 * reqs)) % dur_ns)
    out.sort()
    arr = np.array([x // 1000 for x in out], dtype=np.int64)
    if len(arr) != n_frames * reqs: raise AssertionError("schedule count")
    _sched_cache[key] = arr
    return arr

class ReplayPolicy:
    def __init__(self, rule, threshold=.95):
        self.rule = rule; self.threshold = threshold; self.h100 = False; self.cooldown = 0
    def step(self, rate, active, cv, busy, boundary):
        if active >= .85 or rate >= 4200: want = False
        elif rate <= 3800 and (active <= .72 or cv >= 1): want = True
        else: want = self.h100
        if self.rule != "original" and active <= .72: want = True
        if self.rule == "guard" and busy >= self.threshold: want = False
        if self.rule == "boundary" and boundary: want = False
        if self.rule == "busy_only": want = busy < self.threshold
        before = self.h100
        if before and not want:
            self.h100 = False; self.cooldown = 3
        elif self.cooldown:
            self.cooldown -= 1
        elif want and not before:
            self.h100 = True; self.cooldown = 1
        return self.h100, before != self.h100

def bval(x): return str(x).strip().lower() == "true"
def ival(x): return None if x is None or str(x).strip() == "" else int(float(x))
def fval(x): return None if x is None or str(x).strip() == "" else float(x)

def read_csv(path):
    with open(path, newline="") as f: return list(csv.DictReader(f))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", required=True)
    ap.add_argument("--track", required=True)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--lib", type=Path, default=Path("/tmp/r18decode.so"))
    ap.add_argument("--no-fail-on-mismatch", action="store_true")
    a = ap.parse_args()
    lib = load_lib(a.lib)
    plan = [x for x in json.loads(a.plan.read_text()) if x["node"] == a.node and x["track"] == a.track]
    plan.sort(key=lambda x: (x["block"], x["order"]))
    tdir = a.results / "tracks" / a.track
    runs = read_csv(tdir / "runs.csv")
    stages_rows = read_csv(tdir / "stages.csv")
    win_rows = read_csv(tdir / "windows.csv")
    fails = read_csv(tdir / "failures.csv") if (tdir / "failures.csv").exists() else []
    idx_path = a.raw / "raw_index.csv"
    raw_index = read_csv(idx_path) if idx_path.exists() else []
    counters = {k: 0 for k in ["plan_mismatch", "raw_sha", "raw_bytes", "raw_index", "header_mismatch", "stage_count", "schedule", "record_order", "stage_metrics", "stage_p99", "window_count", "window_busy", "window_pending", "window_offered", "window_completed", "window_late", "window_q99", "target", "guard_target", "readback", "actual_setting", "clock_order", "cache_count", "warm", "residual", "metric_other"]}
    max_busy_err = 0.0; max_q99_err = 0.0; max_stage_err = 0.0; max_pending_err = 0
    busy_guard_target_mm = 0; busy_guard_switch_mm = 0
    run_rows_out = []
    examples = []
    def fail(cat, msg):
        counters[cat] = counters.get(cat, 0) + 1
        if len(examples) < 30: examples.append({"category": cat, "detail": msg[:300]})
    if fails: fail("metric_other", "failures.csv has %d rows" % len(fails))
    # plan vs runs/raw_index alignment
    run_keys = [(int(r["block"]), int(r["order"]), r["arm"], r["direction"]) for r in runs]
    plan_keys = [(int(p["block"]), int(p["order"]), p["arm"], p["direction"]) for p in plan]
    if run_keys != plan_keys: fail("plan_mismatch", "runs.csv keys != plan: n_runs=%d n_plan=%d" % (len(run_keys), len(plan_keys)))
    idx_by_file = {r["file"]: r for r in raw_index}
    if len(raw_index) != len(runs): fail("raw_index", "raw_index rows %d != runs %d" % (len(raw_index), len(runs)))
    seen_win = 0; seen_stage = 0; total_raw_rows = 0; raw_files = 0
    for run in runs:
        key = (int(run["block"]), int(run["order"]), run["arm"], run["direction"])
        label_key = "%s/b%d/o%d/%s" % (a.node, key[0], key[1], key[2])
        arm = run["arm"]; direction = run["direction"]; base = "H100" if arm == "H100" else "H5"
        raw_f = a.raw / run["raw_file"]
        expected_records = int(run["raw_records"])
        if not raw_f.exists():
            fail("raw_bytes", label_key + " missing raw file"); continue
        hdr, st, sha, nbytes = decode_raw(lib, raw_f, expected_records); raw_files += 1
        if sha != run["raw_sha256"]: fail("raw_sha", label_key + " sha mismatch")
        if nbytes != int(run["raw_bytes"]): fail("raw_bytes", label_key + " bytes mismatch")
        ri = idx_by_file.get(run["raw_file"])
        if ri is None or ri["sha256"] != sha or int(ri["bytes"]) != nbytes or int(ri["records"]) != expected_records or ri["node"] != a.node: fail("raw_index", label_key + " index mismatch")
        # header check
        for k in ("node", "track", "block", "order", "arm", "direction"):
            hv = hdr.get(k)
            if str(hv) != str(run[k]): fail("header_mismatch", label_key + " header %s %r != %r" % (k, hv, run[k]))
        if len(hdr.get("stages", [])) != N_STAGES or len(st) != N_STAGES: fail("stage_count", label_key + " stages header/raw")
        # plan item for this run
        pi = next((p for p in plan if (int(p["block"]), int(p["order"]), p["arm"], p["direction"]) == key), None)
        if pi is None: fail("plan_mismatch", label_key + " not in plan"); continue
        # run-level counters / warm / meter / driver
        if run.get("driver_cpus") != "1": fail("metric_other", label_key + " driver_cpus=%r" % run.get("driver_cpus"))
        if int(run.get("warm_replies") or -1) != 15000 or int(run.get("warm_expected") or -1) != 15000: fail("warm", label_key + " warm replies %s/%s" % (run.get("warm_replies"), run.get("warm_expected")))
        if int(run.get("meter_final_pending") or -1) != 0: fail("residual", label_key + " final pending %s" % run.get("meter_final_pending"))
        if int(run.get("meter_window_count") or -1) != N_WIN: fail("window_count", label_key + " meter_window_count %s" % run.get("meter_window_count"))
        if int(run.get("meter_cache_returned") or -1) != int(run.get("meter_cache_consumed") or -2): fail("cache_count", label_key + " cache returned/consumed %s/%s" % (run.get("meter_cache_returned"), run.get("meter_cache_consumed")))
        if int(run.get("meter_cache_consumed") or -1) != N_WIN + int(run.get("meter_drain_windows_after_formal") or 0): fail("cache_count", label_key + " consumed != 560+drain")
        if int(run.get("meter_event_calls") or -1) != 2 * expected_records or int(run.get("meter_event_plus") or -1) != expected_records or int(run.get("meter_event_minus") or -1) != expected_records: fail("metric_other", label_key + " meter event counts %s/%s/%s vs records %d" % (run.get("meter_event_calls"), run.get("meter_event_plus"), run.get("meter_event_minus"), expected_records))
        if run.get("initial_setting") != base or run.get("final_setting") not in ("H5", "H100"): fail("actual_setting", label_key + " initial/final setting")
        if fval(run.get("steal_pct") or 0) is None: fail("metric_other", label_key + " missing steal_pct")
        # stage rows for this run
        sruns = [r for r in stages_rows if int(r["block"]) == key[0] and int(r["order"]) == key[1]]
        if len(sruns) != N_STAGES: fail("stage_count", label_key + " stages rows %d" % len(sruns))
        min_off = int(pi["offset_ms"])
        # stage-level raw checks + p99
        stage_origin_us = []; acc_us = 0; stage_dur_us = []
        raw_rows_run = 0
        for si in range(min(N_STAGES, len(st))):
            g = st[si]; n = len(g); raw_rows_run += n
            stg = pi["stages"][si] if si < len(pi["stages"]) else {}
            lab = stg.get("label"); kind = stg.get("kind"); dur_s = float(stg.get("dur_s", 56.0)); dur_us = int(round(dur_s * 1e6))
            stage_origin_us.append(acc_us); stage_dur_us.append(dur_us); origin = acc_us; acc_us += dur_us
            srow = next((r for r in sruns if int(r["stage"]) == si), None)
            if srow is None: fail("stage_count", label_key + " missing stage row %d" % si); continue
            if srow.get("mode") != lab or srow.get("kind") != kind: fail("metric_other", label_key + " stage %d label/kind mismatch" % si)
            a_, s_, d_ = g[:, 0], g[:, 1], g[:, 2]
            if n == 0: fail("stage_count", label_key + " stage %d empty" % si)
            if (a_ < 0).any() or (s_ < a_).any() or (d_ < s_).any(): fail("record_order", label_key + " stage %d negative ordering" % si)
            if n > 1 and (np.diff(a_) < 0).any(): fail("record_order", label_key + " stage %d a not sorted" % si)
            if [st[si].shape[1]] != [3]: fail("record_order", label_key + " bad shape")
            if hdr["stages"][si].get("label") != lab or hdr["stages"][si].get("kind") != kind: fail("header_mismatch", label_key + " stage header %d" % si)
            if int(srow.get("n") or -1) != n: fail("stage_count", label_key + " stage %d n %s != raw %d" % (si, srow.get("n"), n))
            if kind == "burst":
                exp_rel = expected_schedule_us(lab, dur_s, stg["period_ms"], stg["width_ms"], stg["reqs"], min_off)
                exp_a = exp_rel + origin
                if n != len(exp_a): fail("schedule", label_key + " stage %d burst n %d != planned %d" % (si, n, len(exp_a)))
                elif not np.array_equal(a_, exp_a): fail("schedule", label_key + " stage %d planned arrival multiset mismatch" % si)
                if int(srow.get("planned_n") or -1) != len(exp_a) or int(srow.get("sched_n") or -1) != len(exp_a): fail("schedule", label_key + " stage %d planned_n/sched_n" % si)
            else:
                if not np.array_equal(a_, s_): fail("record_order", label_key + " stage %d closed a!=s" % si)
                if n and (a_[0] < origin or a_[-1] >= origin + dur_us): fail("record_order", label_key + " stage %d closed send outside stage" % si)
                if srow.get("planned") != "no": fail("metric_other", label_key + " stage %d closed planned flag" % si)
            # stage latency stats
            lat_ms = (d_ - a_).astype(np.float64) / 1000.0
            q99 = float(np.quantile(lat_ms, .99)) if n else 0.0
            steady_mask = (a_ - origin) >= 1_000_000; first_mask = (a_ - origin) < 1_000_000
            qst = float(np.quantile(lat_ms[steady_mask], .99)) if steady_mask.any() else 0.0
            qfst = float(np.quantile(lat_ms[first_mask], .99)) if first_mask.any() else 0.0
            errs99 = abs(q99 - float(srow["lat_p99"]))
            max_stage_err = max(max_stage_err, errs99)
            if errs99 > 0.003: fail("stage_p99", label_key + " stage %d p99 raw %.4f table %s err %.4f" % (si, q99, srow["lat_p99"], errs99))
            for field, val, tol in (("steady_p99", qst, 0.003), ("first1s_p99", qfst, 0.003)):
                if abs(val - float(srow[field])) > tol: fail("stage_metrics", label_key + " stage %d %s raw %.4f table %s" % (si, field, val, srow[field]))
            if int(srow["steady_n"]) != int(steady_mask.sum()) or int(srow["first1s_n"]) != int(first_mask.sum()): fail("stage_metrics", label_key + " stage %d steady_n/first1s_n" % si)
            late_stage = int(((d_ - a_) > 250000).sum())
            if abs(late_stage - int(srow["late_replies"])) > 1: fail("window_late", label_key + " stage %d late %d vs %s" % (si, late_stage, srow["late_replies"]))
            if int(srow.get("raw_records", -1)) != int(run["raw_records"]) if "raw_records" in srow else False: pass
        total_raw_rows += raw_rows_run
        if raw_rows_run != expected_records: fail("stage_count", label_key + " sum stage raw %d != raw_records %d" % (raw_rows_run, expected_records))
        # ---- offline per-window reconstruction from raw events and replay
        s_all = np.concatenate([g[:, 1] for g in st]) if st else np.zeros(0, dtype=np.int64)
        d_all = np.concatenate([g[:, 2] for g in st]) if st else np.zeros(0, dtype=np.int64)
        a_all = np.concatenate([g[:, 0] for g in st]) if st else np.zeros(0, dtype=np.int64)
        N = len(s_all)
        times = np.concatenate([s_all, d_all])
        order = np.argsort(times, kind="stable")
        t = times[order]
        cnt = np.cumsum(np.where(order < N, 1, -1))
        if len(cnt) and (cnt.min() < 0 or cnt[-1] != 0): fail("record_order", label_key + " raw event pending negative/nonzero end")
        if len(t):
            dt = np.diff(t); y = (cnt[:-1] > 0).astype(np.int64)
            area = np.zeros(len(t), dtype=np.int64)
            if len(t) > 1: area[1:] = np.cumsum(dt * y)
        else: area = np.zeros(0, dtype=np.int64)
        def integral_at(x):
            k = int(np.searchsorted(t, x, side="left"))
            if k == 0: return 0
            i = k - 1
            return int(area[i]) + int(x - t[i]) * (1 if cnt[i] > 0 else 0)
        def pending_at(x):
            k = int(np.searchsorted(t, x, side="left"))
            return 0 if k == 0 else int(cnt[k - 1])
        slots = np.bincount(s_all // SLOT_US, minlength=N_WIN * 20)[:N_WIN * 20].reshape(N_WIN, 20)
        n_off_arr = slots.sum(1)
        active_arr = (slots > 0).mean(1)
        mean_slot = slots.mean(1)
        cv_arr = np.where(mean_slot > 0, slots.std(1, ddof=0) / np.maximum(mean_slot, 1e-12), 0.0)
        n_done_arr = np.bincount(d_all // WIN_US, minlength=N_WIN + 2)[:N_WIN]
        late_arr = np.bincount(d_all[(d_all - a_all) > 250000] // WIN_US, minlength=N_WIN + 2)[:N_WIN]
        dw = d_all // WIN_US; lat_ms_all = (d_all - a_all).astype(np.float64) / 1000.0
        # q99 per completion window
        ord_d = np.argsort(dw, kind="stable"); dws = dw[ord_d]; lats_sorted = lat_ms_all[ord_d]
        offs = np.searchsorted(dws, np.arange(N_WIN + 1))
        rows_run = [r for r in win_rows if int(r["block"]) == key[0] and int(r["order"]) == key[1]]
        seen_win += len(rows_run)
        if len(rows_run) != N_WIN: fail("window_count", label_key + " window rows %d" % len(rows_run))
        rows_run.sort(key=lambda r: int(r["win_global"]))
        live = ReplayPolicy({"Original": "original", "Sparse": "sparse", "busy_only": "busy_only"}.get(arm)) if arm not in ("H5", "H100") else None
        guard = ReplayPolicy("guard", .95)
        cur = base; last_eff = 0; live_writes = 0; live_rb = 0; guard_sw = 0; guard_rb = 0
        bg_tm = 0; bg_sm = 0
        for gi, row in enumerate(rows_run):
            g = int(row["win_global"])
            if g != gi: fail("window_count", label_key + " win_global not contiguous at %d got %d" % (gi, g)); continue
            x0 = g * WIN_US; x1 = (g + 1) * WIN_US
            busy_raw = (integral_at(x1) - integral_at(x0)) / float(WIN_US)
            pend_raw = pending_at(x1)
            ne = int(n_off_arr[g]); nc = int(n_done_arr[g]); late = int(late_arr[g])
            q99w = float(np.quantile(lats_sorted[offs[g]:offs[g + 1]], .99)) if offs[g + 1] > offs[g] else 0.0
            be = abs(busy_raw - float(row["busy"])); max_busy_err = max(max_busy_err, be)
            if be > 2e-9: fail("window_busy", label_key + " gw %d busy raw %.9f row %s err %.2g" % (g, busy_raw, row["busy"], be))
            pe = abs(pend_raw - int(row["pending_end"])); max_pending_err = max(max_pending_err, pe)
            if pe != 0: fail("window_pending", label_key + " gw %d pending raw %d row %s" % (g, pend_raw, row["pending_end"]))
            if int(row["n_offered"]) != ne: fail("window_offered", label_key + " gw %d offered %s raw %d" % (g, row["n_offered"], ne))
            if int(row["n_completed"]) != nc: fail("window_completed", label_key + " gw %d completed %s raw %d" % (g, row["n_completed"], nc))
            if abs(int(row["late_replies"]) - late) > 0:
                # allow only a request exactly at raw microsecond boundary to differ by 1
                if abs(int(row["late_replies"]) - late) > 1: fail("window_late", label_key + " gw %d late %s raw %d" % (g, row["late_replies"], late))
            qe = abs(q99w - float(row["q99_ms"])); max_q99_err = max(max_q99_err, qe)
            if qe > 0.004: fail("window_q99", label_key + " gw %d q99 raw %.4f row %s" % (g, q99w, row["q99_ms"]))
            # basic geometry/clock
            if int(row["deadline_ns"]) != x1 * 1000 or int(row["win_end_ns"]) != x1 * 1000 or int(row["win_start_ns"]) != x0 * 1000: fail("clock_order", label_key + " gw %d window ns geometry" % g)
            wake = int(row["wake_ns"]); dl = x1 * 1000
            if wake < dl: fail("clock_order", label_key + " gw %d wake before deadline" % g)
            if int(row["driver_late_ns"]) != max(0, wake - dl) or int(row["delay_ns"]) != wake - dl: fail("clock_order", label_key + " gw %d late/delay fields" % g)
            if int(row["sample_cost_ns"]) < 0: fail("clock_order", label_key + " gw %d negative sample cost" % g)
            mode_g = row["mode"]; stage_idx = g // N_WIN_STAGE
            if mode_g != pi["stages"][stage_idx]["label"] or int(row["stage"]) != stage_idx: fail("metric_other", label_key + " gw %d mode/stage mismatch" % g)
            rate = ne / 0.4; busy = busy_raw; boundary = pend_raw > 0
            active = float(active_arr[g]); cv = float(cv_arr[g])
            # Guard shadow replay
            gprev_before = guard.h100; gprev = "H100" if gprev_before else "H5"
            gwant, gchanged = guard.step(rate, active, cv, busy, boundary)
            gtarget = "H100" if gwant else "H5"; grollback = (gprev == "H100" and gtarget == "H5")
            if row["guard_previous"] != gprev or row["guard_target"] != gtarget or bval(row["guard_switched"]) != bool(gchanged) or bval(row["guard_rollback"]) != bool(grollback): fail("guard_target", label_key + " gw %d guard replay mismatch row %s/%s/%s/%s expected %s/%s/%s/%s" % (g, row["guard_previous"], row["guard_target"], row["guard_switched"], row["guard_rollback"], gprev, gtarget, gchanged, grollback))
            if row["guard_action"] != ("shadow_no_write" if gchanged else "none") or not bval(row["guard_shadow"]): fail("guard_target", label_key + " gw %d guard action/shadow" % g)
            if int(row["guard_decision_cost_ns"]) < 0 or int(row["guard_decision_end_ns"]) < int(row["guard_decision_start_ns"]): fail("clock_order", label_key + " gw %d guard decision timing" % g)
            if gchanged: guard_sw += 1
            if grollback: guard_rb += 1
            # live replay
            if live is None:
                if row["classifier_mode"] != "fixed" or row["previous"] != base or row["target"] != base or bval(row["switched"]) or bval(row["rollback"]): fail("target", label_key + " gw %d fixed arm fields" % g)
                exp_target = base; exp_sw = False; exp_rb = False; live_prev = base
            else:
                live_prev_b = live.h100; live_prev = "H100" if live_prev_b else "H5"
                want, changed = live.step(rate, active, cv, busy, boundary)
                exp_target = "H100" if want else "H5"; exp_sw = bool(changed); exp_rb = (live_prev == "H100" and exp_target == "H5")
                if row["previous"] != live_prev or row["target"] != exp_target or bval(row["switched"]) != exp_sw or bval(row["rollback"]) != exp_rb: fail("target", label_key + " gw %d live replay mismatch row %s/%s/%s/%s expected %s/%s/%s/%s" % (g, row["previous"], row["target"], row["switched"], row["rollback"], live_prev, exp_target, exp_sw, exp_rb))
                if row["classifier_mode"] != {"Original": "original", "Sparse": "sparse", "busy_only": "busy_only"}[arm]: fail("target", label_key + " gw %d classifier_mode" % g)
                ds = int(row["decision_start_ns"]); de = int(row["decision_end_ns"]); dc = int(row["decision_cost_ns"])
                if ds < wake or de < ds or dc != de - ds or int(row["guard_decision_end_ns"]) > ds: fail("clock_order", label_key + " gw %d decision timing" % g)
            if arm == "busy_only":
                if row["target"] != gtarget: bg_tm += 1
                if bval(row["switched"]) != bool(gchanged): bg_sm += 1
            # readback / actual / effective proxy timeline
            if bval(row["switched"]):
                tgt = row["target"]
                if tgt != exp_target: fail("target", label_key + " gw %d switched target mismatch" % g)
                ws = ival(row["write_start_ns"]); we = ival(row["write_end_ns"]); rb = ival(row["readback_ns"]); wr = ival(row["write_ns"]); rd = ival(row["readback_dur_ns"]); ep = ival(row["effective_proxy_ns"]); epd = ival(row["effective_proxy_delay_ns"]); aep = ival(row["action_effective_proxy_ns"])
                if None in (ws, we, rb, wr, rd, ep, epd, aep): fail("readback", label_key + " gw %d missing write/readback fields" % g); continue
                if not (ws >= int(row["decision_end_ns"]) >= ds >= wake and we >= ws and rb >= we): fail("clock_order", label_key + " gw %d write/readback ordering" % g)
                if wr != we - ws or rd != rb - we: fail("readback", label_key + " gw %d write/readback duration mismatch" % g)
                if row["readback_text"] != SETTING_TEXT[tgt] or row["parent_setting"] != "50000 100000": fail("readback", label_key + " gw %d readback text/parent mismatch" % g)
                if row["action"] != "write_" + tgt: fail("actual_setting", label_key + " gw %d action %s" % (g, row["action"]))
                if row["actual_setting"] != tgt: fail("actual_setting", label_key + " gw %d actual_setting %s expected %s" % (g, row["actual_setting"], tgt))
                if ep != rb or epd != rb - dl or aep != rb: fail("readback", label_key + " gw %d effective proxy fields" % g)
                cur = tgt; last_eff = rb; live_writes += 1
                if exp_rb: live_rb += 1
            else:
                for k in ("write_start_ns", "write_end_ns", "readback_ns", "write_ns", "readback_dur_ns", "readback_text", "parent_setting", "action_effective_proxy_ns", "effective_proxy_delay_ns"):
                    if str(row.get(k, "")).strip() != "": fail("readback", label_key + " gw %d nonswitch has %s=%r" % (g, k, row.get(k)))
                if row["action"] != "none": fail("actual_setting", label_key + " gw %d nonswitch action %s" % (g, row["action"]))
                if row["actual_setting"] != cur: fail("actual_setting", label_key + " gw %d actual %s expected %s" % (g, row["actual_setting"], cur))
                if ival(row["effective_proxy_ns"]) != last_eff: fail("readback", label_key + " gw %d effective_proxy_ns %s expected %d" % (g, row["effective_proxy_ns"], last_eff))
                if live is not None and (exp_sw or row["target"] != cur): fail("target", label_key + " gw %d nonswitch target/cur mismatch" % g)
        if live_writes != int(run.get("n_writes") or -1): fail("actual_setting", label_key + " n_writes run %s replay %d" % (run.get("n_writes"), live_writes))
        if live_rb != int(run.get("n_rollbacks") or -1): fail("actual_setting", label_key + " n_rollbacks run %s replay %d" % (run.get("n_rollbacks"), live_rb))
        if guard_sw != int(run.get("guard_switches") or -1): fail("guard_target", label_key + " guard_switches run %s replay %d" % (run.get("guard_switches"), guard_sw))
        if guard_rb != int(run.get("guard_rollbacks") or -1): fail("guard_target", label_key + " guard_rollbacks run %s replay %d" % (run.get("guard_rollbacks"), guard_rb))
        if arm == "busy_only":
            busy_guard_target_mm += bg_tm; busy_guard_switch_mm += bg_sm
            if bg_tm != int(run.get("busy_guard_target_mismatch_windows") or -1): fail("guard_target", label_key + " busy_guard_target_mismatch record %s replay %d" % (run.get("busy_guard_target_mismatch_windows"), bg_tm))
            if bg_sm != int(run.get("busy_guard_switch_mismatch_windows") or -1): fail("guard_target", label_key + " busy_guard_switch_mismatch record %s replay %d" % (run.get("busy_guard_switch_mismatch_windows"), bg_sm))
        run_rows_out.append({"block": key[0], "order": key[1], "arm": arm, "direction": direction, "raw_records": raw_rows_run, "windows": len(rows_run), "writes": live_writes, "rollbacks": live_rb, "guard_switches": guard_sw, "busy_guard_target_mismatch_windows": bg_tm, "busy_guard_switch_mismatch_windows": bg_sm, "final_setting": cur})
    report = {"node": a.node, "track": a.track, "plan_items": len(plan), "runs_checked": len(runs), "raw_files_checked": raw_files, "raw_rows_checked": total_raw_rows, "windows_checked": seen_win, "failures_csv_rows": len(fails), "mismatches": counters, "max_busy_err": max_busy_err, "max_pending_err": max_pending_err, "max_window_q99_err_ms": max_q99_err, "max_stage_p99_err_ms": max_stage_err, "busy_only_guard_target_mismatch_windows": busy_guard_target_mm, "busy_only_guard_switch_mismatch_windows": busy_guard_switch_mm, "runs": run_rows_out, "examples": examples}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / ("%s_%s_audit.json" % (a.node, a.track))).write_text(json.dumps(report, indent=2) + "\n")
    print("AUDIT", a.node, a.track, "runs", len(runs), "raw_rows", total_raw_rows, "windows", seen_win, "mismatch_sum", sum(counters.values()), "max_busy_err", max_busy_err, "max_pending_err", max_pending_err, "max_q99_err_ms", max_q99_err, "max_stage_err_ms", max_stage_err, "busy_guard_target_mm", busy_guard_target_mm, "busy_guard_switch_mm", busy_guard_switch_mm)
    if sum(counters.values()) and not a.no_fail_on_mismatch:
        print("MISMATCH_EXAMPLES", json.dumps(examples[:10]))
        sys.exit(1)

if __name__ == "__main__":
    main()