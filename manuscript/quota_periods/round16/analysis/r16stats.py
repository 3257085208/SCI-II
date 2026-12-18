#!/usr/bin/env python3
"""Round 16 statistics (numpy + pandas). Usage:
  r16stats.py --node LEC-069 --results <results/LEC-069> --raw <raw/LEC-069> --out <data/LEC-069>
All inference is at complete-block level. Seed 202616. See PROTOCOL.md section 4-5."""
from __future__ import annotations
import argparse, bisect, json, math
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 202616
BOOT = 50000
MODES3 = ["B350", "B200", "Closed16"]
BOOT_IDX = {}
SIGN = {}


def bidx(n):
    if n not in BOOT_IDX:
        BOOT_IDX[n] = np.random.default_rng(SEED).integers(0, n, size=(BOOT, n))
    return BOOT_IDX[n]


def signmat(n):
    if n not in SIGN:
        k = np.arange(1 << n, dtype=np.int64)[:, None]
        SIGN[n] = (((k >> np.arange(n)) & 1) * 2 - 1).astype(np.int8)
    return SIGN[n]


def geo(x):
    x = np.asarray(x, dtype=float)
    return float(np.exp(np.mean(np.log(x))))


def paired_stats(cand, base, blocks):
    """cand, base: aligned arrays of block-level arm values. Returns dict and per-block ratios."""
    r = np.asarray(cand, dtype=float) / np.asarray(base, dtype=float)
    x = np.log(r)
    n = len(r)
    idx = bidx(n)
    boot = np.exp(x[idx].mean(1))
    S = signmat(n).astype(np.int32)
    sums = S @ x
    obs = float(x.sum())
    p2 = float(np.mean(np.abs(sums) >= abs(obs) - 1e-10))
    p1 = float(np.mean(sums <= obs + 1e-10))
    order = np.argsort(x)
    q1, q3 = np.percentile(r, [25, 75])
    worst_i = int(order[-1]); best_i = int(order[0])
    return {
        "n_blocks": n, "geo_mean_ratio": float(np.exp(x.mean())),
        "median_ratio": float(np.median(r)), "q1": float(q1), "q3": float(q3), "iqr": float(q3 - q1),
        "ci95_lo": float(np.percentile(boot, 2.5)), "ci95_hi": float(np.percentile(boot, 97.5)),
        "ci90_one_sided_lo": float(np.percentile(boot, 5)),
        "improved_blocks": int(np.sum(r < 1)), "worsened_blocks": int(np.sum(r > 1)),
        "worst_block": int(blocks[worst_i]), "worst_ratio": float(r[worst_i]),
        "best_block": int(blocks[best_i]), "best_ratio": float(r[best_i]),
        "signflip_p_two_sided": p2, "signflip_p_one_sided_improve": p1,
        "per_block_ratios": ";".join("%d:%.6f" % (int(b), float(v)) for b, v in zip(blocks, r)),
    }


def mode_arm_table(stages, track, metric):
    """Return DataFrame index=(arm,block) columns=mode plus COMPOSITE; geometric mean over stages of a mode."""
    t = stages[stages.track == track].copy()
    t["logv"] = np.log(t[metric].astype(float))
    g = t.groupby(["arm", "block", "mode"])["logv"].mean().reset_index()
    val = g.pivot(index=["arm", "block"], columns="mode", values="logv")
    comp = val.mean(axis=1)  # equal weight over the three modes present (B350,B200,Closed16)
    out = val.copy()
    out["COMPOSITE"] = comp
    return np.exp(out)


def zfill_or_run(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=fields).to_csv(path, index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", required=True)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pilot", action="store_true")
    a = ap.parse_args()
    node = a.node
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    tracks = ["PILOT", "PILOT_OVERHEAD"] if a.pilot else ["transition", "control200", "overhead"]
    stages_l, win_l, runs_l = [], [], []
    for tr in tracks:
        p = a.results / "tracks" / tr
        if not (p / "stages.csv").exists():
            continue
        stages_l.append(pd.read_csv(p / "stages.csv"))
        win_l.append(pd.read_csv(p / "windows.csv"))
        runs_l.append(pd.read_csv(p / "runs.csv"))
    stages = pd.concat(stages_l, ignore_index=True)
    windows = pd.concat(win_l, ignore_index=True)
    runs = pd.concat(runs_l, ignore_index=True)
    summary = {"node": node, "tracks": {}, "generated_with": "r16stats.py seed=%d boot=%d" % (SEED, BOOT)}
    for tr in tracks:
        rs = runs[runs.track == tr]; ss = stages[stages.track == tr]; ws = windows[windows.track == tr]
        if len(rs) == 0:
            continue
        summary["tracks"][tr] = {
            "arm_runs": int(len(rs)), "stages": int(len(ss)), "windows": int(len(ws)),
            "requests": int(ss.n.sum()), "raw_records": int(rs.raw_records.sum()),
            "failed_rows": int(len(rs[rs.error.astype(str).str.len() > 0])),
            "steal_pct_max": float(pd.to_numeric(rs.steal_pct, errors="coerce").max()),
            "measured_wall_s_sum": float(rs.measured_wall_s.astype(float).sum()),
            "modes": sorted(ss["mode"].unique().tolist()),
            "arms": sorted(rs["arm"].unique().tolist()),
        }
    summary["total_requests"] = int(stages.n.sum())
    summary["total_windows"] = int(len(windows))
    summary["total_raw_records"] = int(runs.raw_records.sum())
    summary["raw_bytes_sum"] = int(runs.raw_bytes.sum())

    out_rows = []
    if not a.pilot:
        # ================= transition main =================
        T = stages[stages.track == "transition"]
        D = windows[windows.track == "transition"]
        blocks = sorted(T.block.unique())
        contrasts = [("Sparse", "H100"), ("Sparse", "H5"), ("Sparse", "Original"), ("Original", "H100"), ("Original", "H5"), ("H5", "H100")]
        endpoints = [("COMPOSITE", "lat_p99", "p99"), ("COMPOSITE", "lat_p999", "p999"), ("COMPOSITE", "lat_p50", "p50"),
                     ("COMPOSITE", "lat_p95", "p95"), ("COMPOSITE", "lat_max", "max"), ("COMPOSITE", "steady_p99", "steady_p99"),
                     ("COMPOSITE", "first1s_p99", "first1s_p99")]
        for m in MODES3:
            endpoints += [(m, "lat_p99", "p99"), (m, "lat_p999", "p999"), (m, "steady_p99", "steady_p99")]
        tables = {}
        for _, col, _ in endpoints:
            if col not in tables:
                tables[col] = mode_arm_table(T, "transition", col)
        paired_rows, be_rows = [], []
        for ci, (cand, base) in enumerate(contrasts):
            cname = "%s/%s" % (cand, base)
            for mode, col, metric in endpoints:
                tab = tables[col]
                ca = np.array([tab.loc[(cand, b), mode] for b in blocks], dtype=float)
                ba = np.array([tab.loc[(base, b), mode] for b in blocks], dtype=float)
                st = paired_stats(ca, ba, blocks)
                row = {"host": node, "contrast": cname, "mode": mode, "metric": metric, **st}
                paired_rows.append(row)
                for b, c, bb in zip(blocks, ca, ba):
                    be_rows.append({"host": node, "contrast": cname, "mode": mode, "metric": metric, "block": int(b), "cand": float(c), "base": float(bb), "ratio": float(c / bb)})
        paired = pd.DataFrame(paired_rows)
        paired.to_csv(out / "paired_transition.csv", index=False)
        pd.DataFrame(be_rows).to_csv(out / "block_effects_transition.csv", index=False)

        # primary two-host Holm will be done in a separate combine step; write raw primary rows here
        prim = paired[(paired.contrast == "Sparse/H100") & (paired["mode"] == "COMPOSITE") & (paired.metric == "p99")].iloc[0].to_dict()
        summary["primary_transition"] = {k: prim[k] for k in ("contrast", "mode", "metric", "geo_mean_ratio", "ci95_lo", "ci95_hi", "signflip_p_two_sided", "signflip_p_one_sided_improve", "improved_blocks", "n_blocks", "worst_block", "worst_ratio")}

        # ---- closed-loop window throughput non-inferiority
        cl = D[D["mode"] == "Closed16"]
        agg = cl.groupby(["arm", "block"]).agg(nc=("n_completed", "sum"), nw=("n_completed", "size")).reset_index()
        agg["wt_rps"] = agg.nc / (agg.nw * 0.4)
        tr_rows = []
        for cand, base in [("Sparse", "H100"), ("Sparse", "H5"), ("Sparse", "Original"), ("Original", "H100"), ("H5", "H100")]:
            ca = np.array([agg[(agg.arm == cand) & (agg.block == b)].wt_rps.iloc[0] for b in blocks])
            ba = np.array([agg[(agg.arm == base) & (agg.block == b)].wt_rps.iloc[0] for b in blocks])
            st = paired_stats(ca, ba, blocks)
            st.update({"host": node, "contrast": "%s/%s" % (cand, base), "metric": "closed_window_throughput_rps", "mean_cand_rps": float(ca.mean()), "mean_base_rps": float(ba.mean()), "noninf_margin": 0.98, "noninf_pass": bool(st["ci90_one_sided_lo"] >= 0.98)})
            tr_rows.append(st)
        pd.DataFrame(tr_rows).to_csv(out / "throughput_transition.csv", index=False)
        # stage planned/achieved throughput by arm/mode
        tp = T.groupby(["arm", "mode"]).agg(stages=("comp_rps", "size"), geo_comp_rps=("comp_rps", lambda s: float(np.exp(np.mean(np.log(s))))),
                                             mean_comp_rps=("comp_rps", "mean"), planned_rps=("sched_rps", lambda s: pd.to_numeric(s, errors="coerce").dropna().mean() if pd.to_numeric(s, errors="coerce").notna().any() else np.nan)).reset_index()
        tp.to_csv(out / "stage_throughput.csv", index=False)

        # ---- switches and exposure (all tracks combined later)
        sw_rows = []
        for tr in tracks:
            w = windows[windows.track == tr]
            sw = w[(w.switched == True) & (w.shadow == False)].copy()
            if len(sw) == 0:
                continue
            for (block, arm), g in sw.groupby(["block", "arm"]):
                raw_path = a.raw / tr / ("b%02d_%s.r16.gz" % (int(block), arm))
                if not raw_path.exists():
                    raise FileNotFoundError(str(raw_path))
                from rawfmt import read_raw
                hdr, st_recs = read_raw(raw_path)
                sent = [r[2] for recs in st_recs for r in recs]
                done = [r[3] for recs in st_recs for r in recs]
                sent.sort(); done.sort()
                for _, row in g.sort_values("win_global").iterrows():
                    wake_us = int(row.wake_ns) // 1000
                    rb_us = int(row.readback_ns) // 1000
                    inflight = bisect.bisect_left(sent, wake_us) - bisect.bisect_right(done, wake_us)
                    sent_between = bisect.bisect_left(sent, rb_us) - bisect.bisect_left(sent, wake_us)
                    sw_rows.append({
                        "host": node, "track": tr, "block": int(block), "arm": arm, "stage": int(row.stage), "mode": row["mode"],
                        "win_global": int(row.win_global), "previous": row.previous, "target": row.target, "rollback": bool(row.rollback),
                        "decision_mode": row.inferred_mode, "wake_ns": int(row.wake_ns), "delay_ns": int(row.delay_ns),
                        "write_start_ns": int(row.write_start_ns), "write_end_ns": int(row.write_end_ns), "write_ns": int(row.write_ns),
                        "readback_ns": int(row.readback_ns), "readback_dur_ns": int(row.readback_dur_ns), "readback_time_ms": float(row.readback_ns) / 1e6,
                        "actual_setting": row.actual_setting, "exposure_inflight_at_wake": int(inflight), "exposure_sent_between": int(sent_between),
                        "exposure_overlap": int(inflight + sent_between), "window_q99_ms": float(row.q99_ms),
                    })
        swdf = pd.DataFrame(sw_rows)
        if len(swdf):
            swdf.to_csv(out / "switches.csv", index=False)
            srows = []
            for tr in tracks:
                sub = swdf[swdf.track == tr]
                if len(sub) == 0: continue
                wtr = windows[windows.track == tr]
                for arm in sorted(sub.arm.unique()):
                    groups = [(arm, "ALL", sub[sub.arm == arm], float(runs[(runs.track == tr) & (runs.arm == arm)].measured_wall_s.astype(float).sum()) / 60.0)]
                    for mode in sorted(sub[sub.arm == arm]["mode"].unique()):
                        mode_min = float(len(wtr[(wtr.arm == arm) & (wtr["mode"] == mode)])) * 0.4 / 60.0
                        groups.append((arm, mode, sub[(sub.arm == arm) & (sub["mode"] == mode)], mode_min))
                    for arm, mode, g, denom_min in groups:
                        if len(g) == 0: continue
                        srows.append({
                        "host": node, "track": tr, "arm": arm, "mode": mode, "n_switches": int(len(g)), "n_rollbacks": int(g.rollback.sum()),
                        "switches_per_measured_min": float(len(g)) / denom_min if denom_min > 0 else float("nan"),
                        "readback_time_ms_median": float(g.readback_time_ms.median()), "readback_time_ms_p95": float(g.readback_time_ms.quantile(0.95)), "readback_time_ms_max": float(g.readback_time_ms.max()),
                        "readback_dur_us_median": float(g.readback_dur_ns.median()) / 1e3, "readback_dur_us_p95": float(g.readback_dur_ns.quantile(0.95)) / 1e3,
                        "write_us_median": float(g.write_ns.median()) / 1e3, "write_us_p95": float(g.write_ns.quantile(0.95)) / 1e3,
                        "exposure_overlap_sum": int(g.exposure_overlap.sum()), "exposure_overlap_median": float(g.exposure_overlap.median()), "exposure_overlap_max": int(g.exposure_overlap.max()),
                        "exposure_sent_sum": int(g.exposure_sent_between.sum()), "exposure_sent_max": int(g.exposure_sent_between.max()),
                    })
            pd.DataFrame(srows).to_csv(out / "switch_summary.csv", index=False)

        # ---- first-second cost table
        fs_rows = []
        for tr in tracks:
            s = stages[stages.track == tr]
            for (arm, mode), g in s.groupby(["arm", "mode"]):
                fs_rows.append({"host": node, "track": tr, "arm": arm, "mode": mode, "n_stages": int(len(g)),
                                "geo_first1s_p99": geo(g.first1s_p99), "geo_steady_p99": geo(g.steady_p99),
                                "mean_first1s_p99": float(g.first1s_p99.mean()), "mean_steady_p99": float(g.steady_p99.mean()),
                                "mean_excess_ms": float((g.first1s_p99 - g.steady_p99).mean()),
                                "mean_ratio": float((g.first1s_p99 / g.steady_p99).mean()),
                                "geo_ratio": float(np.exp(np.mean(np.log(g.first1s_p99 / g.steady_p99))))})
        pd.DataFrame(fs_rows).to_csv(out / "first_second_cost.csv", index=False)

        # ================= control200 =================
        C = stages[stages.track == "control200"]
        MB = T[T["mode"] == "B200"][["arm", "block", "lat_p99", "steady_p99", "lat_p999", "lat_p50", "comp_rps", "first1s_p99"]].copy()
        MB["context"] = np.where(MB.block % 2 == 0, "main_even", "main_odd")
        CC = C[["arm", "block", "lat_p99", "steady_p99", "lat_p999", "lat_p50", "comp_rps", "first1s_p99"]].copy()
        CC["context"] = "cold"
        both = pd.concat([CC, MB], ignore_index=True)
        ctx_rows, ratio_rows = [], []
        for (ctx, arm), g in both.groupby(["context", "arm"]):
            for met in ("lat_p99", "steady_p99", "lat_p999", "lat_p50", "comp_rps", "first1s_p99"):
                v = g[met].astype(float).values
                bl = g.block.values
                n = len(v)
                idx = bidx(n)
                logs = np.log(v)
                boot = np.exp(logs[idx].mean(1))
                ctx_rows.append({"host": node, "context": ctx, "arm": arm, "metric": met, "n_blocks": n,
                                 "geo_mean": float(np.exp(logs.mean())), "ci95_lo": float(np.percentile(boot, 2.5)), "ci95_hi": float(np.percentile(boot, 97.5)),
                                 "mean": float(v.mean()), "median": float(np.median(v)),
                                 "blocks": ";".join("%d:%.4f" % (int(b), float(x)) for b, x in zip(bl, v))})
        for ctx in ("cold", "main_even", "main_odd"):
            g = both[both.context == ctx]
            bl = sorted(g.block.unique())
            if not bl:
                continue
            for met in ("lat_p99", "steady_p99", "lat_p999", "first1s_p99"):
                for cand, base in [("Sparse", "H100"), ("Sparse", "Original"), ("Original", "H100")]:
                    ca = np.array([g[(g.arm == cand) & (g.block == b)][met].iloc[0] for b in bl], dtype=float)
                    ba = np.array([g[(g.arm == base) & (g.block == b)][met].iloc[0] for b in bl], dtype=float)
                    st = paired_stats(ca, ba, bl)
                    st.update({"host": node, "context": ctx, "metric": met, "contrast": "%s/%s" % (cand, base)})
                    ratio_rows.append(st)
        pd.DataFrame(ctx_rows).to_csv(out / "control200_context.csv", index=False)
        pd.DataFrame(ratio_rows).to_csv(out / "control200_ratios.csv", index=False)

        # decision agreement windows
        Dwin = windows[windows.track == "transition"]
        Cwin = windows[windows.track == "control200"]
        dec_rows, dec_block_rows = [], []
        for tag, wdf in [("control200", Cwin), ("transition_B200", Dwin[Dwin["mode"] == "B200"])]:
            for (block,), gb in wdf.groupby(["block"]):
                if tag == "transition_B200":
                    ctx = "main_even" if block % 2 == 0 else "main_odd"
                else:
                    ctx = "cold"
                o = gb[gb.arm == "Original"].set_index("win_global").sort_index()
                s = gb[gb.arm == "Sparse"].set_index("win_global").sort_index()
                if len(o) == 0 or len(s) == 0:
                    continue
                joined = o[["target", "previous", "q99_ms", "n_completed", "comp_rps", "stage"]].join(
                    s[["target", "previous", "q99_ms", "n_completed", "comp_rps", "stage"]], lsuffix="_o", rsuffix="_s", how="inner")
                joined["diff_target"] = joined.target_o != joined.target_s
                joined["diff_prev"] = joined.previous_o != joined.previous_s
                dec_block_rows.append({"host": node, "source": tag, "context": ctx, "block": int(block), "n_windows": int(len(joined)),
                                       "n_diff_target": int(joined.diff_target.sum()), "n_diff_prev": int(joined.diff_prev.sum()),
                                       "n_same_both": int((~joined.diff_target & ~joined.diff_prev).sum()),
                                       "q99_orig_mean": float(joined.q99_ms_o.mean()), "q99_sparse_mean": float(joined.q99_ms_s.mean()),
                                       "q99_orig_diffwin_mean": float(joined[joined.diff_target].q99_ms_o.mean()) if joined.diff_target.any() else float("nan"),
                                       "q99_sparse_diffwin_mean": float(joined[joined.diff_target].q99_ms_s.mean()) if joined.diff_target.any() else float("nan"),
                                       "completed_orig_sum": int(joined.n_completed_o.sum()), "completed_sparse_sum": int(joined.n_completed_s.sum())})
        # aggregate by context and subset
        for tag, wdf in [("control200", Cwin), ("transition_B200", Dwin[Dwin["mode"] == "B200"])]:
            rows = list(wdf.groupby("block"))
            for block, gb in rows:
                ctx = "cold" if tag == "control200" else ("main_even" if block % 2 == 0 else "main_odd")
                o = gb[gb.arm == "Original"].set_index("win_global").sort_index()
                s = gb[gb.arm == "Sparse"].set_index("win_global").sort_index()
                if len(o) == 0 or len(s) == 0: continue
                joined = o[["target", "previous", "q99_ms", "n_completed"]].join(s[["target", "previous", "q99_ms", "n_completed"]], lsuffix="_o", rsuffix="_s", how="inner")
                joined["diff_target"] = joined.target_o != joined.target_s
                joined["diff_prev"] = joined.previous_o != joined.previous_s
                joined["context"] = ctx
                joined["block"] = int(block)
                for subset, mask in [("all", pd.Series(True, index=joined.index)), ("same_both", ~joined.diff_target & ~joined.diff_prev),
                                     ("diff_target", joined.diff_target), ("same_target", ~joined.diff_target), ("diff_prev", joined.diff_prev), ("same_prev", ~joined.diff_prev)]:
                    sub = joined[mask]
                    if len(sub) == 0: continue
                    dec_rows.append({"host": node, "source": tag, "context": ctx, "subset": subset, "n_windows": int(len(sub)),
                                     "q99_orig_mean": float(sub.q99_ms_o.mean()), "q99_orig_median": float(sub.q99_ms_o.median()), "q99_orig_p95": float(sub.q99_ms_o.quantile(0.95)),
                                     "q99_sparse_mean": float(sub.q99_ms_s.mean()), "q99_sparse_median": float(sub.q99_ms_s.median()), "q99_sparse_p95": float(sub.q99_ms_s.quantile(0.95)),
                                     "completed_orig_mean": float(sub.n_completed_o.mean()), "completed_sparse_mean": float(sub.n_completed_s.mean())})
        pd.DataFrame(dec_block_rows).to_csv(out / "control200_decision_blocks.csv", index=False)
        pd.DataFrame(dec_rows).to_csv(out / "control200_decisions.csv", index=False)

        # ================= overhead =================
        R = runs[runs.track == "overhead"].copy()
        W = windows[windows.track == "overhead"].copy()
        W["is_write"] = (W.switched == True) & (W.shadow == False)
        wagg = []
        for (block, arm), g in W.groupby(["block", "arm"]):
            gw = g[g.is_write]
            wagg.append({"block": int(block), "arm": arm, "n_windows": int(len(g)),
                         "sum_sample_ms": float(g.sample_cost_ns.sum()) / 1e6, "mean_sample_us": float(g.sample_cost_ns.mean()) / 1e3,
                         "p95_sample_us": float(g.sample_cost_ns.quantile(0.95)) / 1e3, "max_sample_us": float(g.sample_cost_ns.max()) / 1e3,
                         "sum_decision_ms": float(g.decision_cost_ns.sum()) / 1e6, "mean_decision_us": float(g.decision_cost_ns.mean()) / 1e3,
                         "p95_decision_us": float(g.decision_cost_ns.quantile(0.95)) / 1e3, "max_decision_us": float(g.decision_cost_ns.max()) / 1e3,
                         "write_count_switches": int(len(gw)),
                         "mean_write_us": float(gw.write_ns.mean()) / 1e3 if len(gw) else float("nan"), "p95_write_us": float(gw.write_ns.quantile(0.95)) / 1e3 if len(gw) else float("nan"),
                         "mean_readback_us": float(gw.readback_dur_ns.mean()) / 1e3 if len(gw) else float("nan"), "p95_readback_us": float(gw.readback_dur_ns.quantile(0.95)) / 1e3 if len(gw) else float("nan"),
                         "sum_write_ms": float(gw.write_ns.sum()) / 1e6, "sum_readback_ms": float(gw.readback_dur_ns.sum()) / 1e6,
                         "write_plus_rb_ms": float((gw.write_ns.sum() + gw.readback_dur_ns.sum())) / 1e6,
                         "switches_shadow_desired": int((g.switched == True).sum())})
        wa = pd.DataFrame(wagg)
        R2 = R.merge(wa, on=["block", "arm"], how="left", validate="one_to_one")
        req_by = stages[stages.track == "overhead"].groupby(["block", "arm"]).n.sum().rename("n_requests").reset_index()
        R2 = R2.merge(req_by, on=["block", "arm"], how="left", validate="one_to_one")
        R2["thread_ms"] = R2.thread_cpu_ns.astype(float) / 1e6
        R2["proc_ms"] = R2.process_cpu_ns.astype(float) / 1e6
        R2["redis_ms"] = R2.redis_usr_ms.astype(float) + R2.redis_sys_ms.astype(float)
        R2["wall_s"] = R2.measured_wall_s.astype(float)
        R2["thread_pct_one_core"] = R2.thread_ms / (R2.wall_s * 1000.0) * 100.0
        R2["proc_pct_one_core"] = R2.proc_ms / (R2.wall_s * 1000.0) * 100.0
        R2["redis_pct_one_core"] = R2.redis_ms / (R2.wall_s * 1000.0) * 100.0
        R2["write_plus_rb_ms_per_min"] = R2.write_plus_rb_ms / (R2.wall_s / 60.0)
        keep = ["node", "track", "block", "order", "arm", "thread_ms", "proc_ms", "redis_ms", "wall_s", "thread_pct_one_core", "proc_pct_one_core", "redis_pct_one_core",
                "n_requests", "n_windows", "sum_sample_ms", "mean_sample_us", "p95_sample_us", "max_sample_us", "sum_decision_ms", "mean_decision_us", "p95_decision_us", "max_decision_us",
                "write_count_switches", "switches_shadow_desired", "mean_write_us", "p95_write_us", "mean_readback_us", "p95_readback_us", "sum_write_ms", "sum_readback_ms", "write_plus_rb_ms", "write_plus_rb_ms_per_min", "steal_pct", "idle_pct"]
        R2[keep].sort_values(["block", "arm"]).to_csv(out / "overhead_runs.csv", index=False)
        # direct timing summary per arm
        tim_rows = []
        for arm, g in W.groupby("arm"):
            gw = g[g.is_write]
            tim_rows.append({"host": node, "arm": arm, "windows": int(len(g)), "switches": int(len(gw)),
                             "sample_cost_us_mean": float(g.sample_cost_ns.mean()) / 1e3, "sample_cost_us_median": float(g.sample_cost_ns.median()) / 1e3,
                             "sample_cost_us_p95": float(g.sample_cost_ns.quantile(0.95)) / 1e3, "sample_cost_us_max": float(g.sample_cost_ns.max()) / 1e3,
                             "decision_cost_us_mean": float(g.decision_cost_ns.mean()) / 1e3, "decision_cost_us_median": float(g.decision_cost_ns.median()) / 1e3,
                             "decision_cost_us_p95": float(g.decision_cost_ns.quantile(0.95)) / 1e3, "decision_cost_us_max": float(g.decision_cost_ns.max()) / 1e3,
                             "write_us_mean": float(gw.write_ns.mean()) / 1e3 if len(gw) else float("nan"), "write_us_median": float(gw.write_ns.median()) / 1e3 if len(gw) else float("nan"),
                             "write_us_p95": float(gw.write_ns.quantile(0.95)) / 1e3 if len(gw) else float("nan"),
                             "readback_us_mean": float(gw.readback_dur_ns.mean()) / 1e3 if len(gw) else float("nan"), "readback_us_median": float(gw.readback_dur_ns.median()) / 1e3 if len(gw) else float("nan"),
                             "readback_us_p95": float(gw.readback_dur_ns.quantile(0.95)) / 1e3 if len(gw) else float("nan"),
                             "switch_total_us_mean": float((gw.write_ns + gw.readback_dur_ns).mean()) / 1e3 if len(gw) else float("nan"),
                             "write_plus_rb_ms_per_min_mean": float(R2[R2.arm == arm].write_plus_rb_ms_per_min.mean()),
                             "thread_ms_mean": float(R2[R2.arm == arm].thread_ms.mean()), "redis_ms_mean": float(R2[R2.arm == arm].redis_ms.mean()),
                             "requests_sum": int(R2[R2.arm == arm].n_requests.sum())})
        pd.DataFrame(tim_rows).to_csv(out / "overhead_timings.csv", index=False)
        # paired increments
        pairs = [("count", "off"), ("shadow_original", "count"), ("shadow_sparse", "count"), ("shadow_original", "off"), ("shadow_sparse", "off"),
                 ("live_original", "shadow_original"), ("live_sparse", "shadow_sparse"), ("live_original", "count"), ("live_sparse", "count")]
        metrics = ["thread_ms", "proc_ms", "redis_ms", "sum_sample_ms", "sum_decision_ms", "sum_write_ms", "sum_readback_ms", "write_plus_rb_ms", "wall_s"]
        inc_rows = []
        blk = sorted(R2.block.unique())
        for cand, base in pairs:
            for met in metrics:
                ca = np.array([R2[(R2.arm == cand) & (R2.block == b)][met].iloc[0] for b in blk], dtype=float)
                ba = np.array([R2[(R2.arm == base) & (R2.block == b)][met].iloc[0] for b in blk], dtype=float)
                d = ca - ba
                n = len(d); idx = bidx(n)
                boot = d[idx].mean(1)
                wmean = float(R2[R2.arm == cand].wall_s.mean())
                reqmean = float(R2[R2.arm == cand].n_requests.mean())
                swmean = float(R2[R2.arm == cand].write_count_switches.mean())
                inc_rows.append({"host": node, "contrast": "%s-%s" % (cand, base), "metric": met, "n_blocks": n,
                                 "mean_cand": float(ca.mean()), "mean_base": float(ba.mean()), "mean_diff_ms": float(d.mean()), "median_diff_ms": float(np.median(d)),
                                 "ci95_lo_ms": float(np.percentile(boot, 2.5)), "ci95_hi_ms": float(np.percentile(boot, 97.5)),
                                 "fraction_of_one_core_pct": (float(d.mean()) / (wmean * 1000.0) * 100.0) if met not in ("wall_s",) else float("nan"),
                                 "per_window_us": (float(d.mean()) * 1000.0 / 210.0) if met not in ("wall_s",) else float("nan"),
                                 "per_million_requests_ms": (float(d.mean()) / reqmean * 1e6) if (met not in ("wall_s",) and reqmean) else float("nan"),
                                 "per_switch_us": (float(d.mean()) * 1000.0 / swmean) if (met in ("sum_write_ms", "sum_readback_ms", "write_plus_rb_ms") and swmean > 0) else float("nan"),
                                 "blocks_diff": ";".join("%d:%.6f" % (int(b), float(x)) for b, x in zip(blk, d))})
        pd.DataFrame(inc_rows).to_csv(out / "overhead_increments.csv", index=False)
        # arm means summary
        arm_sum = R2.groupby("arm").agg(thread_ms_mean=("thread_ms", "mean"), proc_ms_mean=("proc_ms", "mean"), redis_ms_mean=("redis_ms", "mean"), wall_s_mean=("wall_s", "mean"),
                                        requests_mean=("n_requests", "mean"), sample_sum_ms_mean=("sum_sample_ms", "mean"), decision_sum_ms_mean=("sum_decision_ms", "mean"),
                                        write_plus_rb_ms_mean=("write_plus_rb_ms", "mean"), switches_mean=("write_count_switches", "mean")).reset_index()
        arm_sum.to_csv(out / "overhead_arm_means.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print("stats written to", out, "requests", summary["total_requests"], "windows", summary["total_windows"])


if __name__ == "__main__":
    main()