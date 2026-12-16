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

    # Per (block, arm, stage): aggregate burst requests >= 0, seam < 1s, steady >= 1s
    per_stage = {}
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
                        if stage_meta.get((blk, arm, st)) != "burst":
                            continue
                        sched_us = int(parts_row[3])
                        t_rel_us = sched_us - st * 30_000_000
                        if t_rel_us < 0:
                            continue
                        sent_us = int(parts_row[4])
                        done_us = int(parts_row[5])
                        lat_ms = (done_us - sched_us) / 1000.0
                        disp_ms = (sent_us - sched_us) / 1000.0
                        resp_ms = (done_us - sent_us) / 1000.0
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
    for b in range(6):
        for arm in arms:
            for st in range(4):
                if stage_meta[(b, arm, st)] != "burst":
                    continue
                # find max_disp for this stage from stages.csv? Read directly from meta:
                pass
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
    print("C_fast steady arms:", json.dumps(res["c_fast"]["arms_steady_ge1s"], indent=2))
    print("C_fast steady ratios:", json.dumps(res["c_fast"]["ratios_vs_H5"], indent=2))
    print("C_fast seam:", json.dumps(res["c_fast"]["seam_by_preceding_stage"], indent=2))
    print("C_fast telemetry:", json.dumps(res["c_fast"]["apc_window_telemetry"], indent=2))
    print("Mechanisms:", json.dumps(res["mechanisms"], indent=2))


if __name__ == "__main__":
    main()
