#!/usr/bin/env python3
"""Extract verified Round 13 mechanism, model error, quota/burst sensitivity,
multi-child sibling interference, mixed workload, and live rate-control summaries
into v13/data/r13_derived.json without altering any Round 13 archive files.
"""

from __future__ import annotations

import csv
import io
import json
import math
import statistics
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R13_RES = ROOT / "round13" / "results"
OUT_JSON = Path(__file__).resolve().parent / "data" / "r13_derived.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def _read_zip_csv(z: zipfile.ZipFile, member: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(z.read(member).decode("utf-8"))))


def main() -> None:
    nodes_meta = {
        "LEC-069": "round13_VM-16-7-debian_meta.zip",
        "LEC-058": "round13_iZwz9a7qbq8w6z0cj035o1Z_meta.zip",
        "LEC-018": "round13_localhost_meta.zip",
        "LEC-039": "round13_localhost_meta.zip",
    }

    burst_matrix = {}
    k_burst = {}
    m_model = {}
    w_ratio = {}
    q_sens = {}
    h_sib = {}
    b_mix = {}
    c_live = {}
    stage_request_totals = {}

    for node, meta_name in nodes_meta.items():
        ndir = R13_RES / node
        pf = json.loads((ndir / "preflight.json").read_text(encoding="utf-8"))
        summ = json.loads((ndir / "summary.json").read_text(encoding="utf-8"))
        comp = list(csv.DictReader((ndir / "comparison.csv").open(encoding="utf-8")))
        burst_matrix[node] = {
            "host": pf.get("host_telemetry", {}),
            "arch": pf.get("arch"),
            "kernel": pf.get("kernel"),
            "burst_matrix": pf.get("burst_matrix", {}),
        }

        with zipfile.ZipFile(ndir / meta_name) as z:
            tot_n = 0
            for m in z.namelist():
                if m.endswith("stages.csv"):
                    tot_n += sum(int(r["n"]) for r in _read_zip_csv(z, m))
            stage_request_totals[node] = tot_n

            if "tracks/K_burst/k_burst_runs.csv" in z.namelist():
                krows = _read_zip_csv(z, "tracks/K_burst/k_burst_runs.csv")
                by_arm = {}
                for r in krows:
                    by_arm.setdefault(r["arm"], []).append(r)
                k_burst[node] = {
                    arm: {
                        "n": len(items),
                        "med_max_gap_ms": round(statistics.median(float(x["max_gap_ms"]) for x in items), 3),
                        "med_gap_p99_ms": round(statistics.median(float(x["gap_p99_ms"]) for x in items), 3),
                        "med_throttled_usec": int(statistics.median(int(x["cg_throttled_usec"]) for x in items)),
                        "med_nr_throttled": int(statistics.median(int(x["cg_nr_throttled"]) for x in items)),
                        "med_nonvol_ctxt": int(statistics.median(int(x["nonvoluntary_ctxt_switches"]) for x in items)),
                        "med_mops": round(statistics.median(float(x["throughput_mops"]) for x in items), 2),
                        "med_steal_pct": round(statistics.median(float(x["steal_pct"]) for x in items), 3),
                    }
                    for arm, items in sorted(by_arm.items())
                }

            if "tracks/M_model/model_validation.csv" in z.namelist():
                mrows = _read_zip_csv(z, "tracks/M_model/model_validation.csv")
                by_kind = {}
                by_cell = {}
                for r in mrows:
                    k = r["kind"]
                    e = float(r["e_model_ms"])
                    by_kind.setdefault(k, []).append(e)
                    cell = f"{k}|P{int(r['period_us'])//1000}|{r['phase_label']}"
                    by_cell.setdefault(cell, []).append({
                        "t_pred_ms": float(r["t_pred_ms"]),
                        "t_meas_ms": float(r["t_meas_ms"]),
                        "e_model_ms": e,
                        "work_us": float(r["work_us"]),
                        "quota_us": float(r["quota_us"]),
                        "rel_err_pct": abs(float(r["rel_err_pct"])),
                    })
                m_model[node] = {
                    "overall_mae_ms": round(statistics.mean(abs(float(r["e_model_ms"])) for r in mrows), 3),
                    "by_kind": {
                        k: {
                            "n": len(es),
                            "mae_ms": round(statistics.mean(abs(x) for x in es), 3),
                            "med_abs_err_ms": round(statistics.median(abs(x) for x in es), 3),
                            "med_signed_err_ms": round(statistics.median(es), 3),
                        }
                        for k, es in by_kind.items()
                    },
                    "points": [
                        {
                            "kind": r["kind"],
                            "period_ms": int(r["period_us"]) // 1000,
                            "phase": r["phase_label"],
                            "work_ms": round(float(r["work_us"]) / 1000.0, 3),
                            "quota_ms": round(float(r["quota_us"]) / 1000.0, 3),
                            "t_pred_ms": round(float(r["t_pred_ms"]), 3),
                            "t_meas_ms": round(float(r["t_meas_ms"]), 3),
                            "e_model_ms": round(float(r["e_model_ms"]), 3),
                        }
                        for r in mrows
                    ],
                    "cells": {
                        c: {
                            "n": len(items),
                            "med_pred_ms": round(statistics.median(x["t_pred_ms"] for x in items), 2),
                            "med_meas_ms": round(statistics.median(x["t_meas_ms"] for x in items), 2),
                            "med_e_ms": round(statistics.median(x["e_model_ms"] for x in items), 2),
                            "mae_ms": round(statistics.mean(abs(x["e_model_ms"]) for x in items), 2),
                            "med_abs_rel_err_pct": round(statistics.median(x["rel_err_pct"] for x in items), 1),
                        }
                        for c, items in sorted(by_cell.items())
                    },
                }

            if "tracks/H_sib/runs.csv" in z.namelist():
                hrows = _read_zip_csv(z, "tracks/H_sib/runs.csv")
                hstages = _read_zip_csv(z, "tracks/H_sib/stages.csv")
                by_arm_thr = {}
                for r in hrows:
                    by_arm_thr.setdefault(r["arm"], []).append((
                        int(r["throttled_usec"]),
                        int(r["parent_throttled_usec"]),
                        int(r["sibling_usage_usec"]),
                    ))
                h_sib[node] = {
                    "cgroup_medians": {
                        a: {
                            "child_thr_s": round(statistics.median(v[0] for v in vs) / 1e6, 3),
                            "parent_thr_s": round(statistics.median(v[1] for v in vs) / 1e6, 3),
                            "sibling_cpu_s": round(statistics.median(v[2] for v in vs) / 1e6, 3),
                        }
                        for a, vs in sorted(by_arm_thr.items())
                    },
                    "contrasts": [r for r in comp if r["track"] == "H_sib"],
                    "stage_medians": {
                        f"{r['arm']}|{r['mode']}": round(statistics.median(
                            float(x["lat_p99"]) for x in hstages if x["arm"] == r["arm"] and x["mode"] == r["mode"]
                        ), 2)
                        for r in hstages
                    },
                }

            if "tracks/W_ratio/runs.csv" in z.namelist():
                wrows = _read_zip_csv(z, "tracks/W_ratio/runs.csv")
                w_cpu = {}
                for r in wrows:
                    if r["arm"] == "H5":
                        w_cpu.setdefault(r["subgroup"], []).append(int(r["cpu_usage_usec"]))
                w_ratio[node] = {
                    "wave_cpu_ms_approx": {
                        sg: round((statistics.median(vals) / 1000.0) / 75.0, 2)
                        for sg, vals in sorted(w_cpu.items(), key=lambda kv: int(kv[0]))
                    },
                    "contrasts": [r for r in comp if r["track"] == "W_ratio"],
                }

            if "tracks/Q_sens/stages.csv" in z.namelist():
                q_sens[node] = {
                    "contrasts": [r for r in comp if r["track"] == "Q_sens"],
                    "stage_rows": summ.get("tracks", {}).get("Q_sens", {}).get("stage_summary", []),
                }

            if "tracks/B_mix/stages.csv" in z.namelist():
                b_mix[node] = {
                    "contrasts": [r for r in comp if r["track"] == "B_mix"],
                    "stage_rows": summ.get("tracks", {}).get("B_mix", {}).get("stage_summary", []),
                }

            if "tracks/C_live_rate/windows.csv" in z.namelist():
                cwin = _read_zip_csv(z, "tracks/C_live_rate/windows.csv")
                c_traj = {}
                c_sep = {}
                for arm in ["H5", "H100", "APC_400ms", "APC_rate_1w", "APC_rate_2w"]:
                    for mode in ["burst", "closed"]:
                        sub = [w for w in cwin if w["arm"] == arm and w["label"] == mode]
                        c_sep[f"{arm}|{mode}"] = {
                            "slot_frac_med": round(statistics.median(float(w["active_slot_frac"]) for w in sub), 3),
                            "slot_cv_med": round(statistics.median(float(w["slot_cv"]) for w in sub), 3),
                            "sched_rps_med": round(statistics.median(float(w["sched_rps"]) for w in sub), 1),
                            "comp_rps_med": round(statistics.median(float(w["comp_rps"]) for w in sub), 1),
                            "w0_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 0), 2),
                            "w1_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 1), 2),
                            "w2_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 2), 2),
                            "w_ge5_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) >= 5), 2),
                        }
                    # Window trajectory across win_local = 0..111 for median window q99 in burst
                    b_sub = [w for w in cwin if w["arm"] == arm and w["label"] == "burst"]
                    by_wl = {}
                    for w in b_sub:
                        by_wl.setdefault(int(w["win_local"]), []).append(float(w["q99_ms"]))
                    c_traj[arm] = [round(statistics.median(by_wl[i]), 3) for i in sorted(by_wl)]
                c_live[node] = {
                    "contrasts": [r for r in comp if r["track"] == "C_live_rate"],
                    "stage_rows": summ.get("tracks", {}).get("C_live_rate", {}).get("stage_summary", []),
                    "ctrl_telemetry": summ.get("tracks", {}).get("C_live_rate", {}).get("ctrl_telemetry", {}),
                    "window_separation": c_sep,
                    "burst_window_traj_q99_ms": c_traj,
                }

    out = {
        "stage_request_totals": stage_request_totals,
        "total_r13_requests": sum(stage_request_totals.values()),
        "burst_matrix": burst_matrix,
        "k_burst": k_burst,
        "m_model": m_model,
        "w_ratio": w_ratio,
        "q_sens": q_sens,
        "h_sib": h_sib,
        "b_mix": b_mix,
        "c_live_rate": c_live,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "wrote": str(OUT_JSON),
        "total_r13_requests": out["total_r13_requests"],
        "LEC-069 M_model": out["m_model"]["LEC-069"]["by_kind"],
        "LEC-058 M_model": out["m_model"]["LEC-058"]["by_kind"],
    }, indent=2))


if __name__ == "__main__":
    main()
