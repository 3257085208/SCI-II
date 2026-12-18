#!/usr/bin/env python3
"""Round 18 formal analysis from node results CSVs. Block is the only inference unit."""
from __future__ import annotations
import argparse, csv, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 17018; B = 20000; N_BLOCKS = 20; ARMS = ["H5", "H100", "Original", "Sparse", "busy_only"]
MODE_ORDER = ["B350", "Closed16", "B200", "Closed16"]

def boot_vals(log_ratios, seed=SEED, B=B):
    log_ratios = np.asarray(log_ratios, dtype=float)
    n = len(log_ratios)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(B, n))
    return np.exp(log_ratios[idx].mean(axis=1))

def summarize_ratio(ratios, seed=SEED):
    ratios = np.asarray(ratios, dtype=float)
    lr = np.log(ratios)
    vals = boot_vals(lr, seed=seed)
    return {
        "n_blocks": int(len(ratios)),
        "geo_mean_ratio": float(np.exp(lr.mean())),
        "ci95_lo": float(np.quantile(vals, 0.025)),
        "ci95_hi": float(np.quantile(vals, 0.975)),
        "upper95_one_sided": float(np.quantile(vals, 0.95)),
        "lower95_one_sided": float(np.quantile(vals, 0.05)),
        "median_ratio": float(np.median(ratios)),
        "mean_log_ratio": float(lr.mean()),
        "sd_log_ratio": float(lr.std(ddof=1)) if len(ratios) > 1 else 0.0,
        "min_ratio": float(ratios.min()), "max_ratio": float(ratios.max()),
        "improved_blocks": int((ratios < 1).sum()), "worsened_blocks": int((ratios > 1).sum()),
    }

def load_track(results_root, node, track):
    p = results_root / node / "tracks" / track
    runs = pd.read_csv(p / "runs.csv")
    stages = pd.read_csv(p / "stages.csv")
    windows = pd.read_csv(p / "windows.csv")
    fails = pd.read_csv(p / "failures.csv") if (p / "failures.csv").exists() else pd.DataFrame()
    for df in (runs, stages, windows):
        if "direction" not in df.columns: df["direction"] = ""
    return runs, stages, windows, fails

def list_switches(windows, node):
    w = windows[windows["switched"].astype(str).str.lower() == "true"].copy()
    w = w.sort_values(["block", "order", "arm", "win_global"])
    cols = ["track", "node", "block", "order", "arm", "direction", "stage", "mode", "win_global", "win_start_ns", "win_end_ns", "deadline_ns",
            "wake_ns", "delay_ns", "driver_late_ns", "previous", "target", "rollback", "classifier_mode", "action",
            "decision_start_ns", "decision_end_ns", "decision_cost_ns", "write_start_ns", "write_end_ns", "readback_ns", "write_ns",
            "readback_dur_ns", "readback_text", "parent_setting", "actual_setting", "effective_proxy_ns", "effective_proxy_delay_ns",
            "guard_previous", "guard_target", "guard_switched", "guard_rollback"]
    out = w[cols].copy()
    out["node"] = node
    return out

def arch_recovery(windows):
    """Per arm-run Closed16 stage recovery diagnostics. Returns list of dicts."""
    out = []
    for (node, block, order, arm, direction), g in windows.groupby(["node", "block", "order", "arm", "direction"], sort=True):
        g = g.sort_values("win_global")
        sw = g[g["switched"].astype(str).str.lower() == "true"]
        # initial setting timeline (base arm) and readbacks
        base = "H100" if arm == "H100" else "H5"
        events = [(0, base, "initial")] + [(int(r["readback_ns"]), r["target"], "write") for _, r in sw.iterrows()]
        events.sort(key=lambda x: x[0])
        for stg in sorted(int(x) for x in g.loc[g["mode"] == "Closed16", "stage"].unique()):
            rows = g[g["stage"] == stg]
            if rows.empty: continue
            s0 = int(rows["win_start_ns"].iloc[0]); s1 = int(rows["win_end_ns"].iloc[-1]) + 400_000_000
            pre = [e for e in events if e[0] <= s0]
            entry_setting = pre[-1][1] if pre else base
            in_stage = [e for e in events if s0 < e[0] <= s1]
            entry_h100 = entry_setting == "H100"
            first_h100_ns = s0 if entry_h100 else next((e[0] for e in in_stage if e[1] == "H100"), None)
            ever_h100 = first_h100_ns is not None
            # entry recovery: first H5 readback in stage after s0 (when entry H100)
            rec_entry_ns = next((e[0] for e in in_stage if e[1] == "H5"), None) if entry_h100 else None
            rec_ever_ns = None; rec_ever_sec = None; rec_entry_sec = None
            if entry_h100:
                rec_entry_sec = (rec_entry_ns - s0) / 1e9 if rec_entry_ns is not None else None
            if ever_h100:
                rec_ever_ns = next((e[0] for e in in_stage if e[1] == "H5" and e[0] > first_h100_ns), None)
                rec_ever_sec = (rec_ever_ns - first_h100_ns) / 1e9 if rec_ever_ns is not None else None
            out.append({"node": node, "block": int(block), "order": int(order), "arm": arm, "direction": direction, "stage": stg,
                        "entry_setting": entry_setting, "entered_H100": bool(entry_h100), "ever_H100": bool(ever_h100),
                        "first_H100_ns": first_h100_ns if first_h100_ns is not None else "",
                        "first_switchback_ns": rec_entry_ns if rec_entry_ns is not None else "",
                        "first_switchback_s_from_stage_start": rec_entry_sec if rec_entry_sec is not None else "",
                        "recovered_entry": bool(rec_entry_ns is not None) if entry_h100 else "",
                        "recovered_ever": bool(rec_ever_ns is not None) if ever_h100 else "",
                        "ever_switchback_s_from_first_H100": rec_ever_sec if rec_ever_sec is not None else ""})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True, help="round18 local root containing results/<node>/tracks/main")
    ap.add_argument("--track", default="main")
    ap.add_argument("--nodes", default="LEC-069,LEC-058")
    args = ap.parse_args()
    root = args.root; results_root = root / "results"; data_root = root / "data"; data_root.mkdir(exist_ok=True)
    nodes = [x.strip() for x in args.nodes.split(",") if x.strip()]
    all_summary = {"track": args.track, "seed": SEED, "bootstrap_resamples": B, "nodes": {}}
    for node in nodes:
        runs, stages, windows, fails = load_track(results_root, node, args.track)
        nd = data_root / node; nd.mkdir(parents=True, exist_ok=True)
        # stage table check: 4 stages per arm-run
        stages = stages.copy()
        if len(stages) != len(runs) * 4: raise RuntimeError("%s stage rows %d != 4*runs %d" % (node, len(stages), len(runs)))
        stages["stage"] = stages["stage"].astype(int)
        stages["block"] = stages["block"].astype(int); stages["order"] = stages["order"].astype(int)
        runs["block"] = runs["block"].astype(int); runs["order"] = runs["order"].astype(int)
        windows["block"] = windows["block"].astype(int); windows["order"] = windows["order"].astype(int); windows["stage"] = windows["stage"].astype(int); windows["win_global"] = windows["win_global"].astype(int)
        # arm-block stage and composites
        comp_rows = []
        for (block, order, arm, direction), g in stages.groupby(["block", "order", "arm", "direction"], sort=True):
            g = g.sort_values("stage")
            p = [float(x) for x in g["lat_p99"].tolist()]
            if len(p) != 4: raise RuntimeError("stage count for %s b%d arm %s" % (node, block, arm))
            g4 = float(np.exp(np.mean(np.log(p))))
            closed_stage_ids = sorted(int(x) for x in g.loc[g["mode"] == "Closed16", "stage"].unique())
            if len(closed_stage_ids) != 2: raise RuntimeError("expected two Closed16 stages per run, got %r" % (closed_stage_ids,))
            gc = float(np.exp(np.mean(np.log([p[i] for i in closed_stage_ids]))))
            wr = windows[(windows["block"] == block) & (windows["order"] == order) & (windows["arm"] == arm)]
            closed_w = wr[wr["mode"] == "Closed16"]
            rates_stage = []
            for stg in closed_stage_ids:
                ws = wr[(wr["stage"] == stg) & (wr["mode"] == "Closed16")]
                if len(ws) != 140: raise RuntimeError("closed stage window count %d" % len(ws))
                rates_stage.append(float(ws["n_completed"].sum()) / (len(ws) * 0.4))
            gc_rate = float(np.sqrt(rates_stage[0] * rates_stage[1]))
            pooled_rate = float(closed_w["n_completed"].sum() / (len(closed_w) * 0.4))
            comp_frac = float(closed_w["n_completed"].sum() / max(1, closed_w["n_offered"].sum()))
            comp_rows.append({"node": node, "block": int(block), "order": int(order), "arm": arm, "direction": direction,
                              "p99_s0": p[0], "p99_s1": p[1], "p99_s2": p[2], "p99_s3": p[3],
                              "G4_p99": g4, "Gc_closed_p99": gc, "closed_rate_s1": rates_stage[0], "closed_rate_s3": rates_stage[1],
                              "Gc_closed_rate": gc_rate, "pooled_closed_rate": pooled_rate, "closed_completed_over_offered": comp_frac})
        comp = pd.DataFrame(comp_rows)
        comp.to_csv(nd / "arm_block_metrics.csv", index=False)
        # parameterize over arms/baselines/bootstrap
        def pivot(col): return comp.pivot(index="block", columns="arm", values=col).sort_index()
        G4 = pivot("G4_p99"); GC = pivot("Gc_closed_p99"); GR = pivot("Gc_closed_rate"); PR = pivot("pooled_closed_rate"); CF = pivot("closed_completed_over_offered")
        # primary and secondary ratio tables
        ratio_rows = []
        for contrast, num, den, metric, colp in [
            ("busy_only/Original", "busy_only", "Original", "G4_p99_primary", G4),
            ("busy_only/H5", "busy_only", "H5", "G4_p99_secondary", G4),
            ("busy_only/H100", "busy_only", "H100", "G4_p99_secondary", G4),
            ("busy_only/Sparse", "busy_only", "Sparse", "G4_p99_secondary", G4),
            ("Original/H5", "Original", "H5", "G4_p99_secondary", G4),
            ("Original/H100", "Original", "H100", "G4_p99_secondary", G4),
            ("Sparse/H5", "Sparse", "H5", "G4_p99_secondary", G4),
            ("Sparse/H100", "Sparse", "H100", "G4_p99_secondary", G4),
            ("busy_only/H5", "busy_only", "H5", "Gc_closed_p99", GC),
            ("busy_only/H100", "busy_only", "H100", "Gc_closed_p99", GC),
            ("busy_only/Original", "busy_only", "Original", "Gc_closed_p99", GC),
            ("busy_only/Sparse", "busy_only", "Sparse", "Gc_closed_p99", GC),
            ("busy_only/H5", "busy_only", "H5", "Gc_closed_rate", GR),
            ("busy_only/H100", "busy_only", "H100", "Gc_closed_rate", GR),
            ("busy_only/Original", "busy_only", "Original", "Gc_closed_rate", GR),
            ("busy_only/Sparse", "busy_only", "Sparse", "Gc_closed_rate", GR),
            ("busy_only/H5", "busy_only", "H5", "pooled_closed_rate_secondary", PR),
            ("busy_only/H5", "busy_only", "H5", "closed_completed_over_offered_secondary", CF),
        ]:
            if num not in colp.columns or den not in colp.columns:
                raise RuntimeError("missing arm in pivot %s/%s" % (num, den))
            ratios = (colp[num] / colp[den]).values
            s = summarize_ratio(ratios)
            ratio_rows.append({"node": node, "contrast": contrast, "metric": metric, **s})
        rt = pd.DataFrame(ratio_rows)
        rt.to_csv(nd / "ratio_bootstrap.csv", index=False)
        # per-mode and per-position summaries (forward and reverse stages have different order)
        bm_rows = []
        stg2 = stages.copy(); stg2["node"] = node
        for (block, order, arm, direction, mode), g in stg2.groupby(["block", "order", "arm", "direction", "mode"], sort=True):
            vals = g["lat_p99"].astype(float).values
            bm_rows.append({"node": node, "block": int(block), "order": int(order), "arm": arm, "direction": direction, "mode": mode,
                            "n_stage_values": len(vals), "G_mode_p99": float(np.exp(np.mean(np.log(vals))))})
        bm = pd.DataFrame(bm_rows); bm.to_csv(nd / "block_mode_p99.csv", index=False)
        stage_arm_rows = []
        for mode in ["B350", "B200", "Closed16"]:
            mat = bm[bm["mode"] == mode].pivot_table(index="block", columns="arm", values="G_mode_p99")
            for arm in ARMS:
                vals = mat[arm].astype(float).values
                stage_arm_rows.append({"node": node, "mode": mode, "arm": arm, "n_blocks": len(vals),
                                       "geo_mean_p99_ms": float(np.exp(np.mean(np.log(vals)))),
                                       "median_p99_ms": float(np.median(vals)), "min_p99_ms": float(vals.min()), "max_p99_ms": float(vals.max())})
            for base in ["H5", "H100", "Original", "Sparse"]:
                s = summarize_ratio(mat["busy_only"].astype(float).values / mat[base].astype(float).values)
                stage_arm_rows.append({"node": node, "mode": mode, "arm": "busy_only/" + base, "n_blocks": len(mat),
                                       "geo_mean_p99_ms": float("nan"), "median_p99_ms": float("nan"), "min_p99_ms": float("nan"), "max_p99_ms": float("nan"),
                                       **s})
        pd.DataFrame(stage_arm_rows).to_csv(nd / "stage_p99_summary.csv", index=False)
        # all ordered mode contrasts for completeness
        stage_contr = []
        for mode in ["B350", "B200", "Closed16"]:
            mat = bm[bm["mode"] == mode].pivot_table(index="block", columns="arm", values="G_mode_p99")
            for a in ARMS:
                for b in ARMS:
                    if a == b: continue
                    s = summarize_ratio(mat[a].astype(float).values / mat[b].astype(float).values)
                    stage_contr.append({"node": node, "mode": mode, "contrast": a + "/" + b, **s})
        pd.DataFrame(stage_contr).to_csv(nd / "stage_p99_all_contrasts.csv", index=False)
        # stage-position arm means by direction (actual stage order): 4 positions x forward/reverse x 5 arms
        pos_rows = []
        for (direction, stage, mode, arm), g in stg2.groupby(["direction", "stage", "mode", "arm"], sort=True):
            vals = g["lat_p99"].astype(float).values
            pos_rows.append({"node": node, "direction": direction, "stage": int(stage), "mode": mode, "arm": arm, "n_blocks": len(vals),
                             "geo_mean_p99_ms": float(np.exp(np.mean(np.log(vals)))), "median_p99_ms": float(np.median(vals)),
                             "min_p99_ms": float(vals.min()), "max_p99_ms": float(vals.max())})
        pd.DataFrame(pos_rows).to_csv(nd / "stage_position_summary.csv", index=False)
        # switches and recovery
        sw = list_switches(windows, node); sw.to_csv(nd / "switches.csv", index=False)
        sw_sum = sw.groupby(["node", "arm"]).agg(n_switches=("win_global", "size"), n_rollbacks=("rollback", lambda x: int(x.astype(str).str.lower().eq("true").sum())), max_write_ns=("write_ns", "max"), median_write_ns=("write_ns", "median"), median_readback_ns=("readback_dur_ns", "median"), max_readback_ns=("readback_dur_ns", "max"), median_effective_delay_ns=("effective_proxy_delay_ns", "median")).reset_index() if len(sw) else pd.DataFrame(columns=["node", "arm"])
        sw_sum.to_csv(nd / "switch_summary.csv", index=False)
        rec = arch_recovery(windows)
        recdf = pd.DataFrame(rec); recdf.to_csv(nd / "recovery_stage_rows.csv", index=False)
        rec_sum = []
        for (arm,), g in recdf.groupby(["arm"], dropna=False) if len(recdf) else []:
            ent = g[g["entered_H100"] == True]; ever = g[g["ever_H100"] == True]
            def stat(sub, key):
                vals = pd.to_numeric(sub[key], errors="coerce").dropna() if len(sub) else pd.Series(dtype=float)
                return (float(vals.median()) if len(vals) else None, float(vals.mean()) if len(vals) else None, float(vals.max()) if len(vals) else None)
            em = stat(ent, "first_switchback_s_from_stage_start"); evm = stat(ever, "ever_switchback_s_from_first_H100")
            rec_sum.append({"node": node, "arm": arm, "closed_stages_total": int(len(g)), "entered_H100_n": int(len(ent)),
                            "entered_H100_recovered_n": int((ent["recovered_entry"] == True).sum()) if len(ent) else 0,
                            "entered_H100_unrecovered_n": int((ent["recovered_entry"] == False).sum()) if len(ent) else 0,
                            "unrecovered_prop_entry": (float((ent["recovered_entry"] == False).sum()) / len(ent)) if len(ent) else None,
                            "entry_switchback_median_s": em[0], "entry_switchback_mean_s": em[1], "entry_switchback_max_s": em[2],
                            "ever_H100_n": int(len(ever)), "ever_H100_recovered_n": int((ever["recovered_ever"] == True).sum()) if len(ever) else 0,
                            "ever_H100_unrecovered_n": int((ever["recovered_ever"] == False).sum()) if len(ever) else 0,
                            "unrecovered_prop_ever": (float((ever["recovered_ever"] == False).sum()) / len(ever)) if len(ever) else None,
                            "ever_switchback_median_s": evm[0], "ever_switchback_mean_s": evm[1], "ever_switchback_max_s": evm[2]})
        pd.DataFrame(rec_sum).to_csv(nd / "recovery_summary.csv", index=False)
        # late summary from stage rows
        late_rows = []
        for (arm, mode), g in stages.groupby(["arm", "mode"], sort=True):
            late_rows.append({"node": node, "arm": arm, "mode": mode, "stage_rows": len(g), "total_requests": int(g["n"].sum()),
                              "late_replies": int(g["late_replies"].sum()), "late_steady": int(g["late_replies_steady"].sum()),
                              "late_first1s": int(g["late_replies_first1s"].sum()),
                              "late_per_million": float(g["late_replies"].sum() / max(1, g["n"].sum()) * 1e6),
                              "geo_mean_p99_ms": float(np.exp(np.mean(np.log(g["lat_p99"].astype(float))))),
                              "median_run_late": float(g["late_replies"].median()), "max_run_late": int(g["late_replies"].max())})
        pd.DataFrame(late_rows).to_csv(nd / "late_summary.csv", index=False)
        # CPU + monitoring summary per arm
        runs2 = runs.copy(); runs2["node"] = node
        runs2["direction"] = runs2.get("direction", "")
        runs2.to_csv(nd / "runs_enriched.csv", index=False)
        cpu_rows = []
        for arm, g in runs.groupby("arm", sort=True):
            cpu_rows.append({"node": node, "arm": arm, "runs": int(len(g)),
                             "thread_cpu_s_mean": float(g["thread_cpu_ns"].mean() / 1e9), "thread_cpu_s_median": float(g["thread_cpu_ns"].median() / 1e9),
                             "process_cpu_s_mean": float(g["process_cpu_ns"].mean() / 1e9), "redis_cpu_s_mean": float((g["redis_usr_ms"] + g["redis_sys_ms"]).mean() / 1000.0),
                             "measured_wall_s_mean": float(g["measured_wall_s"].mean()), "idle_pct_mean": float(g["idle_pct"].mean()), "steal_pct_mean": float(g["steal_pct"].mean()), "steal_pct_max": float(g["steal_pct"].max()),
                             "max_driver_late_ns_max": int(g["max_driver_late_ns"].max()) if "max_driver_late_ns" in g else None,
                             "max_driver_late_ms_max": float(g["max_driver_late_ns"].max() / 1e6) if "max_driver_late_ns" in g else None,
                             "max_write_us_max": float(g["max_write_ns"].max() / 1000.0) if "max_write_ns" in g else None, "max_readback_us_max": float(g["max_readback_dur_ns"].max() / 1000.0) if "max_readback_dur_ns" in g else None,
                             "meter_events_total": int(g["meter_event_calls"].sum()), "meter_windows_total": int(g["meter_window_count"].sum()),
                             "raw_records_total": int(g["raw_records"].sum()), "raw_bytes_total": int(g["raw_bytes"].sum()),
                             "warm_replies_total": int(g["warm_replies"].sum())})
        pd.DataFrame(cpu_rows).to_csv(nd / "cpu_summary.csv", index=False)
        # per-window supervisor/decision timings from windows
        tim = []
        for arm, g in windows.groupby("arm", sort=True):
            gw = g[g["mode"].isin(["B350", "Closed16", "B200"])]
            tim.append({"node": node, "arm": arm, "windows": int(len(gw)), "sample_cost_ns_mean": float(gw["sample_cost_ns"].mean()), "sample_cost_ns_p95": float(gw["sample_cost_ns"].quantile(.95)),
                        "live_decision_cost_ns_mean": float(gw["decision_cost_ns"].mean()), "live_decision_cost_ns_p95": float(gw["decision_cost_ns"].quantile(.95)),
                        "guard_decision_cost_ns_mean": float(gw["guard_decision_cost_ns"].mean()), "guard_decision_cost_ns_p95": float(gw["guard_decision_cost_ns"].quantile(.95)),
                        "max_driver_late_ns": int(gw["driver_late_ns"].max()), "windows_late_over_1ms": int((gw["driver_late_ns"] > 1_000_000).sum()),
                        "windows_late_over_10ms": int((gw["driver_late_ns"] > 10_000_000).sum())})
        pd.DataFrame(tim).to_csv(nd / "monitoring_timing_summary.csv", index=False)
        # data-quality / missing counts
        plan_counts = {"expected_arm_blocks": N_BLOCKS * len(ARMS), "observed_arm_blocks": int(len(comp)), "expected_stages": N_BLOCKS * len(ARMS) * 4, "observed_stages": int(len(stages)), "expected_windows": N_BLOCKS * len(ARMS) * 560, "observed_windows": int(len(windows)), "failures_rows": int(len(fails)), "missing_arm_blocks": [], "complete_20_blocks": bool(set(comp["block"]) == set(range(N_BLOCKS)) and len(comp) == N_BLOCKS * len(ARMS))}
        if len(comp) != N_BLOCKS * len(ARMS):
            have = set(zip(comp["block"], comp["arm"]))
            plan_counts["missing_arm_blocks"] = ["b%d:%s" % (b, a) for b in range(N_BLOCKS) for a in ARMS if (b, a) not in have]
        (nd / "data_quality.json").write_text(json.dumps(plan_counts, indent=2) + "\n")
        # host verdict
        def getrow(contrast, metric):
            r = rt[(rt["contrast"] == contrast) & (rt["metric"] == metric)]
            if len(r) != 1: raise RuntimeError("ratio row missing %s %s" % (contrast, metric))
            return r.iloc[0].to_dict()
        prim = getrow("busy_only/Original", "G4_p99_primary")
        closedp = getrow("busy_only/H5", "Gc_closed_p99")
        closedr = getrow("busy_only/H5", "Gc_closed_rate")
        verdict = {"primary_upper_lt_1": bool(prim["ci95_hi"] < 1.0), "closed_p99_upper_lt_1_05": bool(closedp["upper95_one_sided"] < 1.05), "closed_completion_lower_gt_0_98": bool(closedr["lower95_one_sided"] > 0.98), "complete_20_blocks": plan_counts["complete_20_blocks"], "pass": bool(prim["ci95_hi"] < 1.0 and closedp["upper95_one_sided"] < 1.05 and closedr["lower95_one_sided"] > 0.98 and plan_counts["complete_20_blocks"])}
        all_summary["nodes"][node] = {"n_blocks": int(comp["block"].nunique()), "verdict": verdict, "primary_busy_only_vs_Original_G4_p99": prim, "closed_p99_busy_only_vs_H5": closedp, "closed_completion_rate_busy_only_vs_H5": closedr}
    all_summary["protocol_satisfied"] = bool(all(v["verdict"]["pass"] for v in all_summary["nodes"].values())) if len(nodes) == 2 else False
    (data_root / "stats_summary.json").write_text(json.dumps(all_summary, indent=2) + "\n")
    print(json.dumps(all_summary, indent=2))

if __name__ == "__main__":
    main()