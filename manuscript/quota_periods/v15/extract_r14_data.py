#!/usr/bin/env python3
"""Extract verified Round 14 live feature-ablation (C_ablation) and 10-block multi-host
replication (C_live_10) summaries, per-block effects, and 400 ms controller window
trajectories into v14/data/r14_derived.json without altering any Round 14 archives.
"""

from __future__ import annotations

import csv
import io
import json
import statistics
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R14_RES = ROOT / "round14" / "results"
OUT_JSON = Path(__file__).resolve().parent / "data" / "r14_derived.json"
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)


def _read_zip_csv(z: zipfile.ZipFile, member: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(z.read(member).decode("utf-8"))))


def _extract_windows_traj(cwin: list[dict], arms: list[str], modes: list[str]) -> tuple[dict, dict]:
    sep = {}
    traj_q99 = {}
    traj_h100_pct = {}
    for arm in arms:
        for mode in modes:
            sub = [w for w in cwin if w["arm"] == arm and w["label"] == mode]
            if not sub:
                continue
            sep[f"{arm}|{mode}"] = {
                "n_windows": len(sub),
                "slot_frac_med": round(statistics.median(float(w["active_slot_frac"]) for w in sub), 3),
                "slot_cv_med": round(statistics.median(float(w["slot_cv"]) for w in sub), 3),
                "sched_rps_med": round(statistics.median(float(w["sched_rps"]) for w in sub), 1),
                "comp_rps_med": round(statistics.median(float(w["comp_rps"]) for w in sub), 1),
                "pct_H100": round(100.0 * sum(1 for w in sub if w["target"] == "H100") / len(sub), 2),
                "switches": sum(1 for w in sub if w["switched"] == "True"),
                "rollbacks": sum(1 for w in sub if w["rollback"] == "True"),
                "w0_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 0), 2),
                "w1_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 1), 2),
                "w2_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) == 2), 2),
                "w_ge5_med_ms": round(statistics.median(float(w["q99_ms"]) for w in sub if int(w["win_local"]) >= 5), 2),
            }
            by_wl = {}
            by_wl_h100 = {}
            for w in sub:
                wl = int(w["win_local"])
                by_wl.setdefault(wl, []).append(float(w["q99_ms"]))
                by_wl_h100.setdefault(wl, []).append(1.0 if w["target"] == "H100" else 0.0)
            traj_q99[f"{arm}|{mode}"] = [round(statistics.median(by_wl[i]), 3) for i in sorted(by_wl)]
            traj_h100_pct[f"{arm}|{mode}"] = [round(100.0 * statistics.mean(by_wl_h100[i]), 1) for i in sorted(by_wl_h100)]
    return sep, {"q99_ms": traj_q99, "pct_H100": traj_h100_pct}


def main() -> None:
    nodes = {
        "LEC-069": "round14_VM-16-7-debian_meta.zip",
        "LEC-058": "round14_iZwz9a7qbq8w6z0cj035o1Z_meta.zip",
    }

    hosts = {}
    tracks = {"C_ablation": {}, "C_live_10": {}}
    stage_request_totals = {}
    run_counts = {}

    for node, meta_name in nodes.items():
        ndir = R14_RES / node
        pf = json.loads((ndir / "preflight.json").read_text(encoding="utf-8"))
        summ = json.loads((ndir / "summary.json").read_text(encoding="utf-8"))
        comp = list(csv.DictReader((ndir / "comparison.csv").open(encoding="utf-8")))
        ht = dict(pf.get("host_telemetry") or {})
        ht.pop("lscpu", None)
        hosts[node] = {
            "arch": pf.get("arch"),
            "kernel": pf.get("kernel"),
            "redis": pf.get("redis"),
            "redis_lua_us": pf.get("redis_lua_us"),
            "telemetry": ht,
        }

        stage_request_totals[node] = {}
        run_counts[node] = {}
        with zipfile.ZipFile(ndir / meta_name) as z:
            for tr, tr_spec in [
                ("C_ablation", (["H5", "H100", "APC_rate_only", "APC_slot_only", "APC_combined"], ["burst", "poisson_3k", "closed"])),
                ("C_live_10", (["H5", "H100", "APC_rate_1w", "APC_rate_2w"], ["burst", "closed"])),
            ]:
                scsv_name = f"tracks/{tr}/stages.csv"
                if scsv_name not in z.namelist():
                    continue
                srows = _read_zip_csv(z, scsv_name)
                rrows = _read_zip_csv(z, f"tracks/{tr}/runs.csv")
                wrows = _read_zip_csv(z, f"tracks/{tr}/windows.csv")
                be_rows = list(csv.DictReader((ndir / f"block_effects_{tr}.csv").open(encoding="utf-8")))
                stage_request_totals[node][tr] = sum(int(x["n"]) for x in srows)
                run_counts[node][tr] = len(rrows)
                sep, trajs = _extract_windows_traj(wrows, tr_spec[0], tr_spec[1])
                tr_summ = summ["tracks"][tr]
                tracks[tr][node] = {
                    "n_runs": len(rrows),
                    "n_stages": len(srows),
                    "n_requests": stage_request_totals[node][tr],
                    "arm_table": tr_summ["arm_table"],
                    "ctrl_telemetry": tr_summ["ctrl_telemetry"],
                    "steal_pct_max": tr_summ["steal_pct_max"],
                    "contrasts": [r for r in comp if r["track"] == tr],
                    "block_effects": be_rows,
                    "window_separation": sep,
                    "window_trajectories": trajs,
                }

    out = {
        "hosts": hosts,
        "run_counts": run_counts,
        "stage_request_totals": stage_request_totals,
        "total_r14_runs": sum(sum(v.values()) for v in run_counts.values()),
        "total_r14_requests": sum(sum(v.values()) for v in stage_request_totals.values()),
        "tracks": tracks,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "wrote": str(OUT_JSON),
        "total_r14_runs": out["total_r14_runs"],
        "total_r14_requests": out["total_r14_requests"],
        "run_counts": run_counts,
        "stage_request_totals": stage_request_totals,
    }, indent=2))


if __name__ == "__main__":
    main()
