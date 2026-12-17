#!/usr/bin/env python3
"""Independent Round 16 audit: rebuilds stage/window results from every R16RAW1 request record,
verifies raw hashes/headers/schedules/timestamps, replays controllers, recomputes block effects.
Does not import r16stats.py. Usage:
  r16audit.py --node LEC-069 --results <results/LEC-069> --raw <raw/LEC-069> --data <data/LEC-069> --plan freeze/plan.json --out audit/LEC-069
"""
from __future__ import annotations
import argparse, hashlib, json, math, statistics, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
import pandas as pd
import gzip

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rawfmt import read_raw

WIN_US = 400000
SLOT_US = 20000
N_SLOTS = 20
MODES = ["B350", "B200", "Closed16"]


def quantile_sorted(xs, q):
    if not xs:
        return 0.0
    if len(xs) == 1:
        return xs[0]
    pos = q * (len(xs) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] * (1 - frac) + xs[hi] * frac


def summarize(lats):
    if not lats:
        return {"n": 0, "mean": 0.0, "p50": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0, "p999": 0.0, "max": 0.0}
    s = sorted(lats)
    return {"n": len(s), "mean": sum(s) / len(s), "p50": quantile_sorted(s, .5), "p90": quantile_sorted(s, .9),
            "p95": quantile_sorted(s, .95), "p99": quantile_sorted(s, .99), "p999": quantile_sorted(s, .999), "max": s[-1]}


def expected_sched_us(dur_s, period_ms, width_ms, reqs, offset_ms):
    dur_ns = int(round(dur_s * 1e9)); P = int(round(period_ms * 1e6)); W = int(round(width_ms * 1e6)); off = int(offset_ms) * 1000000
    n = dur_ns // P
    out = []
    for k in range(n):
        for i in range(reqs):
            t = (k * P + off + ((2 * i + 1) * W) // (2 * reqs)) % dur_ns
            out.append(t // 1000)
    out.sort()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--node", required=True)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--r14", type=Path, default=Path("/root/r14"))
    ap.add_argument("--tracks", default="transition,control200,overhead")
    ap.add_argument("--max-runs", type=int, default=0)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(a.r14))
    from clients import ApcRateLiveController

    class Sparse(ApcRateLiveController):
        def classify(self, r, f, cv):
            if f >= .85:
                return 'closed'
            if f <= .72:
                return 'burst'
            return super().classify(r, f, cv)

    plan = [it for it in json.loads(a.plan.read_text()) if it["node"] == a.node and it["track"] in a.tracks.split(",")]
    order_map = {"transition": 0, "control200": 1, "overhead": 2}
    plan.sort(key=lambda x: (order_map.get(x["track"], 9), x["block"], x["order"]))
    tracks = sorted(set(x["track"] for x in plan))
    runs_all, stages_all, wins_all = [], [], []
    for tr in tracks:
        p = a.results / "tracks" / tr
        runs_all.append(pd.read_csv(p / "runs.csv")); stages_all.append(pd.read_csv(p / "stages.csv")); wins_all.append(pd.read_csv(p / "windows.csv"))
    runs = pd.concat(runs_all, ignore_index=True); stages = pd.concat(stages_all, ignore_index=True); wins = pd.concat(wins_all, ignore_index=True)
    run_idx = runs.set_index(["track", "block", "order", "arm"])
    st_idx = stages.set_index(["track", "block", "order", "arm", "stage"])
    wn_idx = wins.set_index(["track", "block", "order", "arm"])

    rep = {"node": a.node, "tracks": tracks, "runs_checked": 0, "raw_files_checked": 0, "raw_rows_checked": 0,
           "raw_sha_mismatches": 0, "header_mismatches": 0, "plan_mismatches": 0, "planned_count_mismatches": 0, "schedule_multiset_mismatches": 0,
           "timestamp_order_violations": 0, "stage_metric_max_abs_err_ms": 0.0, "stage_quantile_mismatch_count": 0, "stage_count_mismatches": 0, "late_count_mismatches": 0,
           "window_offered_mismatches": 0, "window_completed_mismatches": 0, "window_q99_max_abs_err_ms": 0.0, "window_q99_diff_windows": 0, "windows_checked": 0,
           "controller_replay_runs": 0, "controller_replay_windows": 0, "controller_replay_mismatches": 0, "controller_rawobs_replay_mismatches": 0,
           "stage_quantile_errors": [], "window_count_mismatch_examples": []}
    recomputed_stage_rows = []
    raw_stage_vals = defaultdict(list)  # (track, block, arm, mode) -> raw p99 values
    raw_stage_p99 = defaultdict(dict)
    mism_examples = []
    items = plan[:a.max_runs] if a.max_runs else plan
    for it in items:
        tr, block, order, arm = it["track"], it["block"], it["order"], it["arm"]
        key = (tr, block, order, arm)
        if key not in run_idx.index:
            rep["plan_mismatches"] += 1
            mism_examples.append(("missing run", key)); continue
        runrow = run_idx.loc[key]
        raw_path = a.raw / tr / ("b%02d_%s.r16.gz" % (block, arm))
        sha = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        if sha != runrow.raw_sha256:
            rep["raw_sha_mismatches"] += 1
        header, st_raw = read_raw(raw_path)
        rep["raw_files_checked"] += 1
        rep["runs_checked"] += 1
        if (header.get("node"), header.get("track"), header.get("block"), header.get("order"), header.get("arm")) != (a.node, tr, block, order, arm):
            rep["header_mismatches"] += 1
        if int(header.get("offset_ms")) != int(it["offset_ms"]) or int(header.get("seed")) != int(it["seed"]):
            rep["plan_mismatches"] += 1
        nrows = sum(len(x) for x in st_raw)
        rep["raw_rows_checked"] += nrows
        if nrows != int(runrow.raw_records):
            rep["planned_count_mismatches"] += 1
        stage_rows = stages[(stages.track == tr) & (stages.block == block) & (stages.order == order) & (stages.arm == arm)].sort_values("stage")
        # ---------- per stage rebuild from raw records
        for si, recs in enumerate(st_raw):
            srow = stage_rows[stage_rows.stage == si].iloc[0]
            dur_s = float(srow.dur_s); dur_us = int(round(dur_s * 1e6))
            origin_us = int(srow.stage_start_rel_ns) // 1000
            if len(recs) != int(srow.n):
                rep["stage_count_mismatches"] += 1
            if si >= len(header["stages"]):
                rep["header_mismatches"] += 1; continue
            hs = header["stages"][si]
            if hs.get("label") != srow["mode"]:
                rep["header_mismatches"] += 1
            # schedule / timestamp checks
            if srow.kind == "burst":
                exp = expected_sched_us(dur_s, float(hs["period_ms"]), float(hs["width_ms"]), int(hs["reqs"]), int(header["offset_ms"]))
                if len(exp) != int(srow.planned_n):
                    rep["planned_count_mismatches"] += 1
                got = sorted(r[1] - origin_us for r in recs)
                if got != exp:
                    rep["schedule_multiset_mismatches"] += 1
                    if len(mism_examples) < 5:
                        mism_examples.append(("schedule", key, si, len(exp), len(got), next((k for k in range(min(len(exp), len(got))) if exp[k] != got[k]), None)))
                for (c, a_u, s_u, d_u) in recs:
                    if not (origin_us <= a_u < origin_us + dur_us):
                        rep["timestamp_order_violations"] += 1; break
                    if s_u < a_u or d_u < s_u:
                        rep["timestamp_order_violations"] += 1; break
            else:
                for (c, a_u, s_u, d_u) in recs:
                    if s_u != a_u or not (origin_us <= s_u < origin_us + dur_us) or d_u < s_u:
                        rep["timestamp_order_violations"] += 1; break
            # rebuild latency metrics
            lats = [(d - a) / 1000.0 for (c, a, s, d) in recs]
            cutoff_us = int(srow.steady_cutoff_rel_ns) // 1000
            lats_st = [(d - a) / 1000.0 for (c, a, s, d) in recs if (a - origin_us) >= cutoff_us]
            lats_first = [(d - a) / 1000.0 for (c, a, s, d) in recs if (a - origin_us) < 1000000]
            disp = [max(0, s - a) / 1000.0 for (c, a, s, d) in recs]
            resp = [(d - s) / 1000.0 for (c, a, s, d) in recs]
            sm = summarize(lats); ss = summarize(lats_st); sf = summarize(lats_first); sd = summarize(disp); sr = summarize(resp)
            checks = {"lat_mean": sm["mean"], "lat_p50": sm["p50"], "lat_p90": sm["p90"], "lat_p95": sm["p95"], "lat_p99": sm["p99"], "lat_p999": sm["p999"], "lat_max": sm["max"],
                      "steady_n": ss["n"], "steady_mean": ss["mean"], "steady_p50": ss["p50"], "steady_p95": ss["p95"], "steady_p99": ss["p99"], "steady_p999": ss["p999"], "steady_max": ss["max"],
                      "first1s_n": sf["n"], "first1s_p99": sf["p99"], "first1s_p95": sf["p95"], "first1s_max": sf["max"],
                      "disp_p50": sd["p50"], "disp_p99": sd["p99"], "resp_p50": sr["p50"], "resp_p99": sr["p99"]}
            for k, v in checks.items():
                tv = float(srow[k])
                if k in ("steady_n", "first1s_n"):
                    if int(tv) != int(v): rep["stage_count_mismatches"] += 1
                    continue
                err = abs(float(v) - tv)
                if err > rep["stage_metric_max_abs_err_ms"]:
                    rep["stage_metric_max_abs_err_ms"] = err
                if err > 0.01:
                    rep["stage_quantile_mismatch_count"] += 1
                    if len(rep["stage_quantile_errors"]) < 10:
                        rep["stage_quantile_errors"].append({"key": key, "stage": si, "metric": k, "reported": tv, "raw": float(v), "err": err})
            late_raw = sum(1 for x in lats if x > 250.0)
            if abs(late_raw - int(srow.late_replies)) > 2:
                rep["late_count_mismatches"] += 1
            if abs((len(recs) - len(lats_st)) - int(srow.steady_n)) > 0:
                pass
            recomputed_stage_rows.append({"host": a.node, "track": tr, "block": block, "order": order, "arm": arm, "stage": si, "mode": srow["mode"], "kind": srow.kind,
                                          "n": len(recs), "raw_p99": sm["p99"], "table_p99": float(srow.lat_p99), "raw_steady_p99": ss["p99"], "table_steady_p99": float(srow.steady_p99),
                                          "raw_first1s_p99": sf["p99"], "table_first1s_p99": float(srow.first1s_p99)})
            raw_stage_vals[(tr, block, arm, it["stages"][si]["label"])].append(sm["p99"])
        # ---------- window rebuild from raw
        wsub = wn_idx.loc[key].sort_values("win_global")
        n_win = len(wsub)
        total_us = n_win * WIN_US
        n_off = [0] * n_win; n_comp = [0] * n_win
        slot = [[0] * N_SLOTS for _ in range(n_win)]
        wl = [[] for _ in range(n_win)]
        for si, recs in enumerate(st_raw):
            for (c, a_u, s_u, d_u) in recs:
                if 0 <= s_u < total_us:
                    gw = s_u // WIN_US
                    if gw < n_win:
                        n_off[gw] += 1; slot[gw][(s_u % WIN_US) // SLOT_US] += 1
                if 0 <= d_u < total_us:
                    gw = d_u // WIN_US
                    if gw < n_win:
                        n_comp[gw] += 1; wl[gw].append((d_u - a_u) / 1000.0)
        n_completed_col = wsub.n_completed.astype(int).values; n_offered_col = wsub.n_offered.astype(int).values; q99_col = wsub.q99_ms.astype(float).values
        row_gws = wsub.win_global.astype(int).values
        raw_obs = []
        for j, gw in enumerate(row_gws):
            rep["windows_checked"] += 1
            if n_off[gw] != n_offered_col[j]:
                rep["window_offered_mismatches"] += 1
                if len(rep["window_count_mismatch_examples"]) < 8: rep["window_count_mismatch_examples"].append({"key": key, "gw": int(gw), "kind": "offered", "raw": n_off[gw], "row": int(n_offered_col[j])})
            if n_comp[gw] != n_completed_col[j]:
                rep["window_completed_mismatches"] += 1
                if len(rep["window_count_mismatch_examples"]) < 8: rep["window_count_mismatch_examples"].append({"key": key, "gw": int(gw), "kind": "completed", "raw": n_comp[gw], "row": int(n_completed_col[j])})
            qraw = quantile_sorted(sorted(wl[gw]), .99) if wl[gw] else 0.0
            e = abs(qraw - q99_col[j])
            if e > rep["window_q99_max_abs_err_ms"]: rep["window_q99_max_abs_err_ms"] = e
            if e > 0.01:
                rep["window_q99_diff_windows"] += 1
            af = sum(1 for x in slot[gw] if x > 0) / N_SLOTS
            mean_sc = sum(slot[gw]) / N_SLOTS
            cv = (statistics.pstdev(slot[gw]) / mean_sc) if mean_sc > 0 else 0.0
            raw_obs.append((n_comp[gw], n_off[gw], af, cv, qraw))
        # ---------- controller replay (logged observations canonical + raw-derived diagnostic)
        if arm in ("Original", "Sparse", "shadow_original", "shadow_sparse", "live_original", "live_sparse"):
            ctrl = Sparse(confirm_windows=1, mode="combined") if "sparse" in arm.lower() else ApcRateLiveController(confirm_windows=1, mode="combined")
            ctrl_raw = Sparse(confirm_windows=1, mode="combined") if "sparse" in arm.lower() else ApcRateLiveController(confirm_windows=1, mode="combined")
            rep["controller_replay_runs"] += 1
            wrong = 0; wrong_raw = 0
            for j, gw in enumerate(row_gws):
                row = wsub.iloc[j]
                d, info = ctrl.step(int(n_completed_col[j]), int(n_offered_col[j]), float(row.active_slot_frac), float(row.slot_cv), float(row.q99_ms), 0.4)
                rep["controller_replay_windows"] += 1
                if (str(row.previous), str(row.target), bool(row.switched), bool(row.rollback), str(row.inferred_mode)) != (str(info["previous"]), str(info["target"]), bool(info["switched"]), bool(info["rollback"]), str(info["inferred_mode"])):
                    wrong += 1
                ro = raw_obs[j]
                d2, info2 = ctrl_raw.step(int(ro[0]), int(ro[1]), ro[2], ro[3], ro[4], 0.4)
                if (str(row.previous), str(row.target), bool(row.switched), bool(row.rollback), str(row.inferred_mode)) != (str(info2["previous"]), str(info2["target"]), bool(info2["switched"]), bool(info2["rollback"]), str(info2["inferred_mode"])):
                    wrong_raw += 1
            rep["controller_replay_mismatches"] += wrong
            rep["controller_rawobs_replay_mismatches"] += wrong_raw
            if wrong and len(mism_examples) < 8:
                mism_examples.append(("controller", key, wrong))
    # ---------- primary block recomputation from raw-rebuilt stage p99 values
    if "transition" in tracks and a.tracks and "transition" in a.tracks.split(","):
        blocks = sorted(set(it["block"] for it in items if it["track"] == "transition"))
        block_ratios = []
        prim_rows = []
        for b in blocks:
            comp = {}
            for arm in ("H100", "Sparse"):
                mode_logs = {}
                for m in MODES:
                    vals = raw_stage_vals.get(("transition", b, arm, m), [])
                    if not vals:
                        raise RuntimeError("missing raw p99 values for %s b%d %s %s" % (arm, b, m))
                    mode_logs[m] = float(np.mean(np.log(vals)))
                comp[arm] = float(np.exp(np.mean(list(mode_logs.values()))))
            block_ratios.append(comp["Sparse"] / comp["H100"])
            prim_rows.append({"host": a.node, "block": b, "composite_H100": comp["H100"], "composite_Sparse": comp["Sparse"], "ratio": comp["Sparse"] / comp["H100"]})
        geo = float(np.exp(np.mean(np.log(block_ratios))))
        prim = {"raw_recomputed_geo_ratio": geo, "n_blocks": len(blocks), "per_block_ratios": ";".join("%d:%.6f" % (b, r) for b, r in zip(blocks, block_ratios))}
        pd.DataFrame(prim_rows).to_csv(a.out / "recomputed_primary.csv", index=False)
        try:
            pt = pd.read_csv(a.data / "paired_transition.csv")
            row = pt[(pt.contrast == "Sparse/H100") & (pt["mode"] == "COMPOSITE") & (pt.metric == "p99")].iloc[0]
            prim["stats_geo_ratio"] = float(row.geo_mean_ratio)
            prim["stats_ci95_lo"] = float(row.ci95_lo); prim["stats_ci95_hi"] = float(row.ci95_hi)
            prim["stats_signflip_p_two_sided"] = float(row.signflip_p_two_sided)
            prim["abs_diff"] = abs(geo - float(row.geo_mean_ratio))
            prim["rel_diff"] = abs(geo - float(row.geo_mean_ratio)) / float(row.geo_mean_ratio)
            prim["ok"] = bool(prim["rel_diff"] < 0.002)
            # per-block comparison
            per_tab = {}
            for part in str(row.per_block_ratios).split(";"):
                k, v = part.split(":"); per_tab[int(k)] = float(v)
            prim["max_block_rel_diff"] = max(abs(block_ratios[i] - per_tab[b]) / per_tab[b] for i, b in enumerate(blocks))
        except Exception as e:
            prim["compare_error"] = repr(e)
        rep["primary"] = prim
    rep["stage_quantile_errors"] = rep["stage_quantile_errors"][:10]
    rep["window_count_mismatch_examples"] = rep["window_count_mismatch_examples"][:8]
    rep["mismatch_examples"] = mism_examples
    pd.DataFrame(recomputed_stage_rows).to_csv(a.out / "recomputed_stages.csv", index=False)
    (a.out / "audit_report.json").write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n")
    print("AUDIT", a.node, "runs", rep["runs_checked"], "rows", rep["raw_rows_checked"], "stage_err_ms", rep["stage_metric_max_abs_err_ms"],
          "sched_mism", rep["schedule_multiset_mismatches"], "win_off_mism", rep["window_offered_mismatches"], "win_comp_mism", rep["window_completed_mismatches"],
          "ctrl_mism", rep["controller_replay_mismatches"], "ctrl_raw_mism", rep["controller_rawobs_replay_mismatches"], "primary", rep.get("primary"))




if __name__ == "__main__":
    main()