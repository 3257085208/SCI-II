#!/usr/bin/env python3
"""Extract verified Round 12 mechanistic and C_fast steady-state statistics into v12/data/r12_derived.json.
Reads strictly from ../round12/results/ without modifying any raw or v11 artifacts.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import math
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
R12_RES = ROOT / "round12" / "results"
OUT_JSON = Path(__file__).resolve().parent / "data" / "r12_derived.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def geo_boot(ratios: list[float], n_boot: int = 10000, seed: int = 202612) -> dict:
    arr = np.log(np.array(ratios, dtype=float))
    est = float(math.exp(arr.mean()))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    boots = np.exp(arr[idx].mean(axis=1))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"ratio": round(est, 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "n_blocks": len(arr)}


def extract_c_fast() -> dict:
    r69 = R12_RES / "LEC-069"
    parts = sorted(r69.glob("round12_VM-16-7-debian_part*.zip"))
    stage_meta = {}
    with zipfile.ZipFile(r69 / "round12_VM-16-7-debian_meta.zip") as zm:
        for r in csv.DictReader(io.StringIO(zm.read("tracks/C_fast/stages.csv").decode())):
            stage_meta[(int(r["block"]), r["arm"], int(r["stage"]))] = r["mode"]
        wins = list(csv.DictReader(io.StringIO(zm.read("tracks/C_fast/windows.csv").decode())))

    # Per (block, arm, stage): aggregate all requests >= 0, plus window-indexed latencies for H5/H100 counterfactual replay
    per_stage = {}
    win_pkts = {}  # (blk, arm, st, wl) -> list[float]
    for p in parts:
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.startswith("traces/C_fast/") or not name.endswith(".csv.gz"):
                    continue
                stem = Path(name).name.replace(".csv.gz", "")
                blk_str, arm = stem.split("_", 1)
                blk = int(blk_str[1:])
                st_buckets = {}
                with gzip.GzipFile(fileobj=z.open(name)) as gz:
                    gz.readline()
                    for raw in gz:
                        parts_row = raw.decode().split(",")
                        st = int(parts_row[0])
                        mode = stage_meta.get((blk, arm, st))
                        sched_us = int(parts_row[3])
                        t_rel_us = sched_us - st * 30_000_000
                        if t_rel_us < 0:
                            continue
                        sent_us = int(parts_row[4])
                        done_us = int(parts_row[5])
                        lat_ms = (done_us - sched_us) / 1000.0
                        disp_ms = (sent_us - sched_us) / 1000.0
                        resp_ms = (done_us - sent_us) / 1000.0
                        if arm in ("H5", "H100"):
                            wl = min(74, t_rel_us // 400_000)
                            win_pkts.setdefault((blk, arm, st, wl), []).append((t_rel_us, lat_ms))
                        if mode != "burst":
                            continue
                        bkt = st_buckets.setdefault(st, ([], [], [], [], [], []))
                        bkt[0].append(lat_ms)
                        if t_rel_us < 1_000_000:
                            bkt[1].append(lat_ms)
                            bkt[2].append(disp_ms)
                        else:
                            bkt[3].append(lat_ms)
                            bkt[4].append(disp_ms)
                            bkt[5].append(resp_ms)
                for st, (all_lat, seam_lat, seam_disp, st_lat, st_disp, st_resp) in st_buckets.items():
                    per_stage[(blk, arm, st)] = {
                        "all_p99": float(np.percentile(all_lat, 99)),
                        "seam_p99": float(np.percentile(seam_lat, 99)),
                        "seam_disp_p99": float(np.percentile(seam_disp, 99)),
                        "steady_p99": float(np.percentile(st_lat, 99)),
                        "steady_p999": float(np.percentile(st_lat, 99.9)),
                        "steady_disp_p99": float(np.percentile(st_disp, 99)),
                        "steady_resp_p99": float(np.percentile(st_resp, 99)),
                    }

    # Closed stage baseline for H5 & H100 (for combined replay comparisons)
    closed_stage = {}
    for (blk, arm, st, wl), pkts in win_pkts.items():
        if stage_meta.get((blk, arm, st)) == "closed":
            closed_stage.setdefault((blk, arm, st), []).extend(x[1] for x in pkts)
    closed_p99 = {k: float(np.percentile(v, 99)) for k, v in closed_stage.items()}
    closed_p999 = {k: float(np.percentile(v, 99.9)) for k, v in closed_stage.items()}

    win_obs = {}
    for w in wins:
        if w["arm"] in ("H5", "H100"):
            win_obs[(int(w["block"]), w["arm"], int(w["stage"]), int(w["win_local"]))] = (
                int(w["n"]) / 0.4,
                float(w["q99_ms"]),
            )

    def run_rate_replay(confirm_win: int) -> dict:
        replay_stage = {}
        burst_wl_q99 = [[] for _ in range(75)]
        sw_burst, sw_closed, rb_burst, rb_closed = 0, 0, 0, 0
        tgt_h100_burst, tgt_h5_closed = 0, 0
        for blk in range(6):
            cur = "H5"
            cand = None
            conf = 0
            cd = 0
            bad_c = 0
            h5_c_base = [closed_p99[(blk, "H5", s)] for s in range(4) if stage_meta[(blk, "H5", s)] == "closed"]
            unsafe_thr = max(35.0, float(np.median(h5_c_base)) * 2.5)
            for st in range(4):
                mode = stage_meta[(blk, "H5", st)]
                st_all, st_steady = [], []
                for wl in range(75):
                    pkts = win_pkts.get((blk, cur, st, wl), [])
                    rps, q99_obs = win_obs[(blk, cur, st, wl)]
                    # Decoupled arrival-rate classification (immune to static burst latency threshold)
                    inferred = "burst" if rps <= 3800.0 else "closed"
                    unsafe = (cur != "H5" and rps > 4200.0 and q99_obs > unsafe_thr)
                    tgt = "H100" if inferred == "burst" else "H5"
                    desired = cur
                    if unsafe:
                        bad_c += 1
                        if bad_c >= 2:
                            desired = "H5"
                            cand, conf, cd, bad_c = None, 0, 8, 0
                            if mode == "burst": rb_burst += 1
                            else: rb_closed += 1
                    else:
                        bad_c = 0
                        if cd > 0:
                            cd -= 1
                        elif tgt != cur:
                            cand, conf = (tgt, conf + 1) if cand == tgt else (tgt, 1)
                            if conf >= confirm_win:
                                desired = tgt
                                cand, conf, cd = None, 0, 1
                        else:
                            cand, conf = None, 0
                    switched = (desired != cur)
                    if switched:
                        if mode == "burst": sw_burst += 1
                        else: sw_closed += 1
                    cur = desired
                    if mode == "burst" and cur == "H100": tgt_h100_burst += 1
                    if mode == "closed" and cur == "H5": tgt_h5_closed += 1
                    add_ms = 0.3 if switched else 0.0
                    lats_w = [lat + add_ms for _, lat in pkts]
                    st_all.extend(lats_w)
                    if mode == "burst":
                        st_steady.extend(lat + add_ms for t_rel, lat in pkts if t_rel >= 1_000_000)
                        if lats_w:
                            burst_wl_q99[wl].append(float(np.percentile(lats_w, 99)))
                replay_stage[(blk, mode, st)] = {
                    "all_p99": float(np.percentile(st_all, 99)),
                    "all_p999": float(np.percentile(st_all, 99.9)),
                    "steady_p99": float(np.percentile(st_steady if mode == "burst" else st_all, 99)),
                    "steady_p999": float(np.percentile(st_steady if mode == "burst" else st_all, 99.9)),
                }

        b_all_ratios, b_st_ratios, c_ratios, both_all_ratios, both_st_ratios = [], [], [], [], []
        for blk in range(6):
            rb_a = math.exp(np.mean([math.log(replay_stage[(blk, "burst", s)]["all_p99"]) for s in range(4) if (blk, "burst", s) in replay_stage])) / math.exp(
                np.mean([math.log(per_stage[(blk, "H5", s)]["all_p99"]) for s in range(4) if (blk, "H5", s) in per_stage])
            )
            rb_s = math.exp(np.mean([math.log(replay_stage[(blk, "burst", s)]["steady_p99"]) for s in range(4) if (blk, "burst", s) in replay_stage])) / math.exp(
                np.mean([math.log(per_stage[(blk, "H5", s)]["steady_p99"]) for s in range(4) if (blk, "H5", s) in per_stage])
            )
            rc = math.exp(np.mean([math.log(replay_stage[(blk, "closed", s)]["all_p99"]) for s in range(4) if (blk, "closed", s) in replay_stage])) / math.exp(
                np.mean([math.log(closed_p99[(blk, "H5", s)]) for s in range(4) if (blk, "H5", s) in closed_p99])
            )
            b_all_ratios.append(rb_a)
            b_st_ratios.append(rb_s)
            c_ratios.append(rc)
            both_all_ratios.append(math.sqrt(rb_a * rc))
            both_st_ratios.append(math.sqrt(rb_s * rc))

        return {
            "confirm_windows": confirm_win,
            "lag_s": round(0.4 * confirm_win, 1),
            "switches_burst": sw_burst,
            "switches_closed": sw_closed,
            "rollbacks_burst": rb_burst,
            "rollbacks_closed": rb_closed,
            "burst_in_H100_pct": round(100.0 * tgt_h100_burst / 900.0, 1),
            "closed_in_H5_pct": round(100.0 * tgt_h5_closed / 900.0, 1),
            "med_steady_burst_p99_ms": round(float(np.median([v["steady_p99"] for (_, m, _), v in replay_stage.items() if m == "burst"])), 3),
            "med_steady_burst_p999_ms": round(float(np.median([v["steady_p999"] for (_, m, _), v in replay_stage.items() if m == "burst"])), 3),
            "med_closed_p99_ms": round(float(np.median([v["all_p99"] for (_, m, _), v in replay_stage.items() if m == "closed"])), 3),
            "med_closed_p999_ms": round(float(np.median([v["all_p999"] for (_, m, _), v in replay_stage.items() if m == "closed"])), 3),
            "burst_all_vs_H5": geo_boot(b_all_ratios),
            "burst_steady_vs_H5": geo_boot(b_st_ratios),
            "closed_vs_H5": geo_boot(c_ratios),
            "both_all_vs_H5": geo_boot(both_all_ratios),
            "both_steady_vs_H5": geo_boot(both_st_ratios),
            "burst_wl_traj_q99_ms": [round(float(np.median(x)), 3) for x in burst_wl_q99],
        }

    # Exact hindsight 0s oracle using H100 on burst and H5 on closed
    oracle_all, oracle_st = [], []
    for blk in range(6):
        rb_a = math.exp(np.mean([math.log(per_stage[(blk, "H100", s)]["all_p99"]) for s in range(4) if (blk, "H100", s) in per_stage])) / math.exp(
            np.mean([math.log(per_stage[(blk, "H5", s)]["all_p99"]) for s in range(4) if (blk, "H5", s) in per_stage])
        )
        rb_s = math.exp(np.mean([math.log(per_stage[(blk, "H100", s)]["steady_p99"]) for s in range(4) if (blk, "H100", s) in per_stage])) / math.exp(
            np.mean([math.log(per_stage[(blk, "H5", s)]["steady_p99"]) for s in range(4) if (blk, "H5", s) in per_stage])
        )
        oracle_all.append(math.sqrt(rb_a * 1.0))
        oracle_st.append(math.sqrt(rb_s * 1.0))

    arms = ["H5", "H25_Bpc", "H100", "APC_400ms"]
    arms_summary = {}
    for arm in arms:
        st_rows = [v for (b, a, st), v in per_stage.items() if a == arm]
        arms_summary[arm] = {
            "med_all_p99_ms": round(float(np.median([r["all_p99"] for r in st_rows])), 3),
            "med_seam_p99_ms": round(float(np.median([r["seam_p99"] for r in st_rows])), 3),
            "med_seam_disp_p99_ms": round(float(np.median([r["seam_disp_p99"] for r in st_rows])), 3),
            "max_seam_disp_p99_ms": round(float(max(r["seam_disp_p99"] for r in st_rows)), 3),
            "med_steady_p99_ms": round(float(np.median([r["steady_p99"] for r in st_rows])), 3),
            "med_steady_p999_ms": round(float(np.median([r["steady_p999"] for r in st_rows])), 3),
            "med_steady_disp_p99_ms": round(float(np.median([r["steady_disp_p99"] for r in st_rows])), 3),
            "max_steady_disp_p99_ms": round(float(max(r["steady_disp_p99"] for r in st_rows)), 3),
            "med_steady_resp_p99_ms": round(float(np.median([r["steady_resp_p99"] for r in st_rows])), 3),
            "min_steady_p99_ms": round(float(min(r["steady_p99"] for r in st_rows)), 3),
            "max_steady_p99_ms": round(float(max(r["steady_p99"] for r in st_rows)), 3),
        }

    def blk_gmean(blk: int, arm: str, key: str) -> float:
        vals = [math.log(v[key]) for (b, a, st), v in per_stage.items() if b == blk and a == arm]
        return math.exp(sum(vals) / len(vals))

    steady_ratios = {}
    for arm in ["H25_Bpc", "H100", "APC_400ms"]:
        steady_ratios[f"{arm}_burst_steady_vs_H5"] = geo_boot(
            [blk_gmean(b, arm, "steady_p99") / blk_gmean(b, "H5", "steady_p99") for b in range(6)]
        )
        steady_ratios[f"{arm}_burst_all_vs_H5"] = geo_boot(
            [blk_gmean(b, arm, "all_p99") / blk_gmean(b, "H5", "all_p99") for b in range(6)]
        )

    # Window telemetry & trajectory
    apc_w = [w for w in wins if w["arm"] == "APC_400ms"]
    telemetry = {}
    for lbl in ["burst", "closed"]:
        sub = [w for w in apc_w if w["label"] == lbl]
        qs = [float(w["q99_ms"]) for w in sub]
        telemetry[lbl] = {
            "n_win": len(sub),
            "switches_total": sum(w["switched"] == "True" for w in sub),
            "to_H100": sum(w["switched"] == "True" and w["target"] == "H100" for w in sub),
            "rollbacks": sum(w["rollback"] == "True" for w in sub),
            "unsafe": sum(w["unsafe"] == "True" for w in sub),
            "target_H5_win": sum(w["target"] == "H5" for w in sub),
            "target_H100_win": sum(w["target"] == "H100" for w in sub),
            "med_q99_ms": round(float(np.median(qs)), 2),
        }

    # Check seam stages specifically (stage > 0 preceded by closed vs stage == 0)
    seam_by_prev = {"after_closed": [], "first_stage": []}
    with zipfile.ZipFile(r69 / "round12_VM-16-7-debian_meta.zip") as zm:
        for r in csv.DictReader(io.StringIO(zm.read("tracks/C_fast/stages.csv").decode())):
            if r["mode"] != "burst":
                continue
            b, st = int(r["block"]), int(r["stage"])
            prev_mode = stage_meta.get((b, r["arm"], st - 1))
            key = "after_closed" if prev_mode == "closed" else "first_stage"
            seam_by_prev[key].append((r["arm"], float(r["disp_p99"]), float(r["lat_p99"])))

    seam_summary = {}
    for key, vals in seam_by_prev.items():
        seam_summary[key] = {}
        for arm in arms:
            a_vals = [v for v in vals if v[0] == arm]
            seam_summary[key][arm] = {
                "stages": len(a_vals),
                "med_disp_p99_ms": round(float(np.median([x[1] for x in a_vals])), 2),
                "max_disp_p99_ms": round(float(max(x[1] for x in a_vals)), 2),
                "med_lat_p99_ms": round(float(np.median([x[2] for x in a_vals])), 2),
            }

    traj_burst = {}
    for arm in arms:
        pts = []
        for wl in range(75):
            qs = [float(w["q99_ms"]) for w in wins if w["arm"] == arm and w["label"] == "burst" and int(w["win_local"]) == wl]
            pts.append(round(float(np.median(qs)), 3))
        traj_burst[arm] = pts

    return {
        "arms_steady_ge1s": arms_summary,
        "ratios_vs_H5": steady_ratios,
        "apc_window_telemetry": telemetry,
        "seam_by_preceding_stage": seam_summary,
        "burst_window_traj_q99_ms": traj_burst,
        "counterfactual_replay": {
            "rate_2win_08s": run_rate_replay(2),
            "rate_1win_04s": run_rate_replay(1),
            "oracle_0s_both_all": geo_boot(oracle_all),
            "oracle_0s_both_steady": geo_boot(oracle_st),
        },
    }


def extract_a2_and_a1() -> dict:
    r69 = R12_RES / "LEC-069"
    with zipfile.ZipFile(r69 / "round12_VM-16-7-debian_meta.zip") as zm:
        a2_runs = list(csv.DictReader(io.StringIO(zm.read("tracks/A2/runs.csv").decode())))
        a2_stg = list(csv.DictReader(io.StringIO(zm.read("tracks/A2/stages.csv").decode())))

    st_map = {(r["block"], r["arm"]): float(r["lat_p99"]) for r in a2_stg}
    nr_thr = [float(r["nr_throttled"]) for r in a2_runs]
    thr_s = [float(r["throttled_usec"]) / 1e6 for r in a2_runs]
    p99 = [st_map[(r["block"], r["arm"])] for r in a2_runs]

    # Within-block repeated-measures correlation (block fixed effects removed)
    by_blk = {}
    by_arm = {}
    for r in a2_runs:
        blk = int(r["block"])
        x = float(r["throttled_usec"]) / 1e6
        xn = float(r["nr_throttled"])
        y = st_map[(r["block"], r["arm"])]
        by_blk.setdefault(blk, []).append((x, xn, y))
        by_arm.setdefault(r["arm"], []).append((x, xn, y))

    xs_dm, xn_dm, ys_dm = [], [], []
    per_blk_r = {}
    for blk, pts in sorted(by_blk.items()):
        bx = np.array([t[0] for t in pts])
        bn = np.array([t[1] for t in pts])
        by = np.array([t[2] for t in pts])
        per_blk_r[f"block_{blk}"] = round(float(np.corrcoef(bx, by)[0, 1]), 4)
        xs_dm.extend(bx - bx.mean())
        xn_dm.extend(bn - bn.mean())
        ys_dm.extend(by - by.mean())

    r_rm = float(np.corrcoef(xs_dm, ys_dm)[0, 1])
    rn_rm = float(np.corrcoef(xn_dm, ys_dm)[0, 1])
    df_rm = len(a2_runs) - len(by_blk) - 1
    t_rm = abs(r_rm) * math.sqrt(df_rm / max(1e-12, 1.0 - r_rm * r_rm))

    def student_t_two_sided_p(t_abs: float, df: int) -> float:
        # Exact numerical integration of Student-t PDF from 0 to t_abs
        c = math.exp(math.lgamma((df + 1) / 2.0) - math.lgamma(df / 2.0)) / math.sqrt(df * math.pi)
        steps = 2000
        h = t_abs / steps
        acc = 0.0
        for i in range(steps + 1):
            xi = i * h
            fx = c * ((1.0 + (xi * xi) / df) ** (-(df + 1) / 2.0))
            w = 1.0 if i in (0, steps) else (4.0 if i % 2 == 1 else 2.0)
            acc += w * fx
        cdf_half = (h / 3.0) * acc
        return max(0.0, 2.0 * (0.5 - cdf_half))

    p_rm = student_t_two_sided_p(t_rm, df_rm)
    arm_means_x = [float(np.mean([t[0] for t in v])) for v in by_arm.values()]
    arm_means_y = [float(np.mean([t[2] for t in v])) for v in by_arm.values()]
    arm_mean_r = float(np.corrcoef(arm_means_x, arm_means_y)[0, 1])

    # 1ms sampler tick rate & 200ms cycle profile from parts 27/28
    parts = [r69 / "round12_VM-16-7-debian_part27.zip", r69 / "round12_VM-16-7-debian_part28.zip"]
    arm_tick = {}
    for p in parts:
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.startswith("tracks/A2/timeline_") or not name.endswith(".csv.gz"):
                    continue
                stem = Path(name).name.replace("timeline_", "").replace(".csv.gz", "")
                _, arm = stem.split("_", 1)
                with gzip.GzipFile(fileobj=z.open(name)) as gz:
                    hdr = gz.readline()
                    prev_nr = None
                    ticks, thr_ticks = 0, 0
                    for raw in gz:
                        row = raw.decode().split(",")
                        t_us = int(row[0])
                        nr = int(row[3])
                        if 0 <= t_us < 10_000_000:
                            if prev_nr is not None:
                                ticks += 1
                                if nr > prev_nr:
                                    thr_ticks += 1
                            prev_nr = nr
                    arm_tick.setdefault(arm, []).append(thr_ticks / max(ticks, 1))

    # A1 jitter min gap from parts 01..03
    gap_list_all = []
    for p in [r69 / f"round12_VM-16-7-debian_part0{i}.zip" for i in (1, 2, 3)]:
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.startswith("traces/A1/") or "jitter" not in name or not name.endswith(".csv.gz"):
                    continue
                starts = {}
                with gzip.GzipFile(fileobj=z.open(name)) as gz:
                    gz.readline()
                    for raw in gz:
                        cols = raw.decode().split(",")
                        idx = int(cols[2])
                        sched_us = int(cols[3])
                        if sched_us < 0:
                            continue
                        frame = idx // 600
                        if frame not in starts or sched_us < starts[frame]:
                            starts[frame] = sched_us
                ordered = [starts[k] / 1000.0 for k in sorted(starts)]
                diffs = [ordered[i + 1] - ordered[i] for i in range(len(ordered) - 1)]
                gap_list_all.append({
                    "file": Path(name).name,
                    "n_gaps": len(diffs),
                    "min_gap_ms": round(min(diffs), 2),
                    "lt_140ms": sum(1 for d in diffs if d < 140.0),
                    "lt_150ms": sum(1 for d in diffs if d < 150.0),
                })

    return {
        "a2": {
            "n_runs": len(a2_runs),
            "corr_nr_throttled_p99": round(float(np.corrcoef(nr_thr, p99)[0, 1]), 4),
            "corr_throttled_s_p99": round(float(np.corrcoef(thr_s, p99)[0, 1]), 4),
            "rm_corr_throttled_s_p99": round(r_rm, 4),
            "rm_corr_nr_throttled_p99": round(rn_rm, 4),
            "rm_df": df_rm,
            "rm_t_stat": round(t_rm, 3),
            "rm_p_value": float(f"{p_rm:.3e}"),
            "per_block_corr_throttled_s_p99": per_blk_r,
            "arm_mean_corr": round(arm_mean_r, 4),
            "throttled_1ms_tick_pct": {k: round(100.0 * float(np.mean(v)), 2) for k, v in sorted(arm_tick.items())},
        },
        "a1_jitter": {
            "n_files": len(gap_list_all),
            "min_gap_ms_overall": min(x["min_gap_ms"] for x in gap_list_all),
            "per_run_lt_140ms_med": int(np.median([x["lt_140ms"] for x in gap_list_all])),
            "per_run_lt_150ms_med": int(np.median([x["lt_150ms"] for x in gap_list_all])),
            "sample_n_gaps": gap_list_all[0]["n_gaps"],
            "sample_lt_140ms": gap_list_all[0]["lt_140ms"],
            "total_gaps": sum(x["n_gaps"] for x in gap_list_all),
            "total_lt_140ms": sum(x["lt_140ms"] for x in gap_list_all),
        },
    }


def extract_node_anomalies() -> dict:
    out = {}
    for node, mzip in [
        ("LEC-069", "round12_VM-16-7-debian_meta.zip"),
        ("LEC-058", "round12_iZwz9a7qbq8w6z0cj035o1Z_meta.zip"),
    ]:
        out[node] = {}
        with zipfile.ZipFile(R12_RES / node / mzip) as zm:
            for name in zm.namelist():
                if not name.startswith("tracks/") or not name.endswith("/stages.csv"):
                    continue
                tk = name.split("/")[1]
                rows = list(csv.DictReader(io.StringIO(zm.read(name).decode())))
                b_rows = [r for r in rows if r["mode"] == "burst"]
                hi = [
                    {
                        "block": int(r["block"]),
                        "arm": r["arm"],
                        "disp_p99": round(float(r["disp_p99"]), 2),
                        "resp_p99": round(float(r["resp_p99"]), 2),
                        "lat_p99": round(float(r["lat_p99"]), 2),
                    }
                    for r in b_rows
                    if float(r["disp_p99"]) > 10.0
                ]
                out[node][tk] = {
                    "total_stages": len(rows),
                    "burst_stages": len(b_rows),
                    "disp_gt_10ms_count": len(hi),
                    "max_disp_p99_ms": round(max((float(r["disp_p99"]) for r in b_rows), default=0.0), 2),
                    "cases": hi,
                }
    return out


def main() -> None:
    res = {
        "c_fast": extract_c_fast(),
        "mechanisms": extract_a2_and_a1(),
        "stage_disp_check": extract_node_anomalies(),
    }
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"wrote {OUT_JSON}")
    print("C_fast counterfactual:", json.dumps({k: v for k, v in res["c_fast"]["counterfactual_replay"].items() if k != "burst_wl_traj_q99_ms"}, indent=2))
    print("Mechanisms A2:", json.dumps(res["mechanisms"]["a2"], indent=2))


if __name__ == "__main__":
    main()
