#!/usr/bin/env python3
"""Round 15 paired-block statistics (pure stdlib). Unit of inference = block.
Usage: r15stats.py --dir results/LEC-069 --node LEC-069 --track A --out data/LEC-069 [--boot 50000]"""
import argparse, csv, json, math, random, statistics, zlib
from pathlib import Path

CONTRASTS = [
    ("APC_sparse_vs_APC_orig", "APC_sparse", "APC_orig"),
    ("APC_sparse_vs_H5", "APC_sparse", "H5"),
    ("APC_orig_vs_H5", "APC_orig", "H5"),
    ("APC_rate_only_vs_H5", "APC_rate_only", "H5"),
    ("APC_rate_only_vs_APC_orig", "APC_rate_only", "APC_orig"),
    ("H100_vs_H5", "H100", "H5"),
    ("APC_sparse_vs_H100", "APC_sparse", "H100"),
    ("APC_orig_vs_H100", "APC_orig", "H100"),
]
METRICS = ["p99", "steady_p99", "p999", "steady_p999", "p50", "p95", "max", "comp_rps", "ach_rps", "disp_p99", "resp_p99", "late_per_1k"]
MODES = ["B200", "B350", "JOINT"]


def gmean(v):
    if not v:
        return float("nan")
    if any(x <= 0 for x in v):
        return 0.0
    return math.exp(sum(math.log(x) for x in v) / len(v))


def q(sorted_xs, qq):
    if not sorted_xs:
        return float("nan")
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = qq * (len(sorted_xs) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] * (1 - (pos - lo)) + sorted_xs[hi] * (pos - lo)


def signflip(logr):
    n = len(logr)
    obs = abs(sum(logr))
    tot = 0
    ge = 0
    le_imp = 0
    s_obs = sum(logr)
    for mask in range(1 << n):
        s = 0.0
        for i in range(n):
            s += logr[i] if (mask >> i) & 1 else -logr[i]
        if abs(s) >= obs - 1e-12:
            ge += 1
        if s <= s_obs + 1e-12:
            le_imp += 1
        tot += 1
    return ge / tot, le_imp / tot


def boot_geo(logr, B, rng):
    n = len(logr)
    out = []
    for _ in range(B):
        s = 0.0
        for _i in range(n):
            s += logr[rng.randrange(n)]
        out.append(s / n)
    out.sort()
    return math.exp(q(out, 0.025)), math.exp(q(out, 0.975)), math.exp(q(out, 0.005)), math.exp(q(out, 0.95))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--node", required=True)
    ap.add_argument("--track", default="A")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=50000)
    ap.add_argument("--seed", type=int, default=202615)
    ap.add_argument("--deadline", type=float, default=250.0)
    args = ap.parse_args()
    tdir = args.dir / "tracks" / args.track
    args.out.mkdir(parents=True, exist_ok=True)
    stages = list(csv.DictReader(open(tdir / "stages.csv")))
    runs = list(csv.DictReader(open(tdir / "runs.csv")))
    windows = list(csv.DictReader(open(tdir / "windows.csv")))
    fnum = lambda x: float(x) if x not in ("", None) else float("nan")
    blocks = sorted(set(int(r["block"]) for r in stages))
    arms = sorted(set(r["arm"] for r in stages))

    # ---------- block-level aggregation (two stages per arm/mode in each block)
    per = {}
    for r in stages:
        per.setdefault((int(r["block"]), r["arm"], r["mode"]), []).append(r)
    BE = {}
    for (b, arm, mode), rows in per.items():
        assert len(rows) == 2, (b, arm, mode, len(rows))
        n = sum(int(x["n"]) for x in rows)
        late = sum(int(float(x.get("late_replies") or 0)) for x in rows)
        BE[(b, arm, mode)] = {
            "p99": gmean([fnum(x["lat_p99"]) for x in rows]),
            "steady_p99": gmean([fnum(x["steady_p99"]) for x in rows]),
            "p999": gmean([fnum(x["lat_p999"]) for x in rows]),
            "steady_p999": gmean([fnum(x["steady_p999"]) for x in rows]),
            "p50": gmean([fnum(x["lat_p50"]) for x in rows]),
            "p95": gmean([fnum(x["lat_p95"]) for x in rows]),
            "max": gmean([fnum(x["lat_max"]) for x in rows]),
            "disp_p99": gmean([fnum(x["disp_p99"]) for x in rows]),
            "resp_p99": gmean([fnum(x["resp_p99"]) for x in rows]),
            "comp_rps": gmean([fnum(x["comp_rps"]) for x in rows]),
            "n": n, "sched_n": sum(int(x["sched_n"]) for x in rows), "late": late,
            "late_per_1k": late * 1000.0 / n if n else float("nan"),
        }
    for b in blocks:
        for arm in arms:
            rows = [r for r in stages if int(r["block"]) == b and r["arm"] == arm]
            assert len(rows) == 4
            n = sum(int(x["n"]) for x in rows)
            late = sum(int(float(x.get("late_replies") or 0)) for x in rows)
            BE[(b, arm, "JOINT")] = {
                "p99": gmean([fnum(x["lat_p99"]) for x in rows]),
                "steady_p99": gmean([fnum(x["steady_p99"]) for x in rows]),
                "p999": gmean([fnum(x["lat_p999"]) for x in rows]),
                "steady_p999": gmean([fnum(x["steady_p999"]) for x in rows]),
                "p50": gmean([fnum(x["lat_p50"]) for x in rows]),
                "p95": gmean([fnum(x["lat_p95"]) for x in rows]),
                "max": gmean([fnum(x["lat_max"]) for x in rows]),
                "disp_p99": gmean([fnum(x["disp_p99"]) for x in rows]),
                "resp_p99": gmean([fnum(x["resp_p99"]) for x in rows]),
                "comp_rps": gmean([fnum(x["comp_rps"]) for x in rows]),
                "n": n, "sched_n": sum(int(x["sched_n"]) for x in rows), "late": late,
                "late_per_1k": late * 1000.0 / n if n else float("nan"),
            }
    # window-based achieved completion throughput (replies observed inside the measured 400 ms windows)
    stg_mode = {(int(r["block"]), r["arm"], int(r["stage"])): r["mode"] for r in stages}
    wbe = {}
    for w in windows:
        key = (int(w["block"]), w["arm"], stg_mode[(int(w["block"]), w["arm"], int(w["stage"]))])
        for k2 in (key, (key[0], key[1], "JOINT")):
            a = wbe.setdefault(k2, [0, 0]); a[0] += int(w["n_completed"]); a[1] += 1
    for k2, (c, nw) in wbe.items():
        BE[k2]["ach_rps"] = c / (nw * 0.4)
        BE[k2]["windows"] = nw
        BE[k2]["window_completed"] = c
    for (b, arm, mode), v in BE.items():
        v["ach_rps"] = v.get("ach_rps", float("nan"))
    # block_effects.csv
    be_rows = []
    for (b, arm, mode), v in sorted(BE.items()):
        row = {"node": args.node, "block": b, "arm": arm, "mode": mode}
        row.update({k: (round(v[k], 6) if isinstance(v[k], float) else v[k]) for k in v})
        base5 = BE.get((b, "H5", mode)); baseo = BE.get((b, "APC_orig", mode))
        for k in ("p99", "steady_p99", "p999", "p50", "comp_rps"):
            row["ratio_%s_vs_H5" % k] = round(v[k] / base5[k], 6) if base5 and base5[k] else ""
            row["ratio_%s_vs_orig" % k] = round(v[k] / baseo[k], 6) if baseo and baseo[k] else ""
        be_rows.append(row)
    with open(args.out / "block_effects.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(be_rows[0].keys())); w.writeheader(); w.writerows(be_rows)

    # ---------- paired statistics
    rows = []
    for cname, cand, base in CONTRASTS:
        for mode in MODES:
            for met in METRICS:
                rr = []
                for b in blocks:
                    c = BE[(b, cand, mode)][met]; bb = BE[(b, base, mode)][met]
                    if not (c > 0 and bb > 0):
                        continue
                    rr.append((b, c / bb))
                if len(rr) < 3:
                    continue
                ratios = [x[1] for x in rr]
                logr = [math.log(x) for x in ratios]
                geo = math.exp(sum(logr) / len(logr))
                rng = random.Random(args.seed ^ zlib.crc32(("%s|%s|%s" % (cname, mode, met)).encode()))
                lo, hi, lo1, hi1 = boot_geo(logr, args.boot, rng)
                p2, p1 = signflip(logr)
                sr = sorted(ratios)
                worst_b, worst = max(rr, key=lambda x: x[1])
                best_b, best = min(rr, key=lambda x: x[1])
                rows.append({"node": args.node, "contrast": cname, "mode": mode, "metric": met, "n_blocks": len(rr),
                             "geo_mean_ratio": round(geo, 6), "median_ratio": round(statistics.median(ratios), 6),
                             "q1": round(q(sr, 0.25), 6), "q3": round(q(sr, 0.75), 6), "iqr": round(q(sr, 0.75) - q(sr, 0.25), 6),
                             "ci95_lo": round(lo, 6), "ci95_hi": round(hi, 6), "ci90_one_sided_lo": round(lo1, 6),
                             "improved_blocks": sum(1 for x in ratios if x < 1), "worsened_blocks": sum(1 for x in ratios if x > 1),
                             "worst_block": worst_b, "worst_ratio": round(worst, 6), "best_block": best_b, "best_ratio": round(best, 6),
                             "signflip_p_two_sided": round(p2, 6), "signflip_p_one_sided_improve": round(p1, 6),
                             "per_block_ratios": ";".join("%d:%.4f" % (b, r) for b, r in rr)})
    # Holm within each contrast family (two-sided p over all its mode x metric rows)
    for cname, _, _ in CONTRASTS:
        fam = [r for r in rows if r["contrast"] == cname]
        fam_sorted = sorted(fam, key=lambda r: r["signflip_p_two_sided"])
        m = len(fam_sorted); running = 0.0
        for i, r in enumerate(fam_sorted):
            adj = min(1.0, (m - i) * r["signflip_p_two_sided"])
            running = max(running, adj)
            r["holm_two_sided_within_contrast"] = round(running, 6)
    with open(args.out / "paired_stats.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    # ---------- controller / residency / timing metrics
    stages_by = {(int(r["block"]), r["arm"], int(r["stage"])): r for r in stages}
    cm = []
    for arm in arms:
        w_arm = [w for w in windows if w["arm"] == arm]
        for mode in ["B200", "B350", "ALL"]:
            sel = [w for w in w_arm if mode == "ALL" or stages_by[(int(w["block"]), arm, int(w["stage"]))]["mode"] == mode]
            if not sel:
                continue
            nwin = len(sel)
            minutes = nwin * 0.4 / 60.0
            sw = [w for w in sel if w["switched"] == "True" and str(w["action"]).startswith("write_")]
            rb = [w for w in sel if w["rollback"] == "True"]
            tgt100 = sum(1 for w in sel if w["target"] == "H100")
            # actual H100 residency: per run (block), intervals from readback timestamps; intersect with each window [start,end)
            run_map = {}
            for w in w_arm:
                run_map.setdefault(int(w["block"]), []).append(w)
            h100 = 0; total = 0
            initial = "2550 5000" if arm in ("H5", "APC_orig", "APC_sparse", "APC_rate_only", "APC_slot_only") else "51000 100000"
            for bkey, ws_run in run_map.items():
                ws_run.sort(key=lambda x: int(x["win_global"]))
                ref_run = int(ws_run[0]["win_start_ns"])
                bnd = [(0, initial)]
                for w in ws_run:
                    if w["switched"] == "True" and str(w["action"]).startswith("write_"):
                        bnd.append((int(w["readback_ns"]), w["actual_setting"]))
                bnd.sort(key=lambda x: x[0])
                for w in ws_run:
                    if mode != "ALL" and stages_by[(bkey, arm, int(w["stage"]))]["mode"] != mode:
                        continue
                    a = int(w["win_start_ns"]) - ref_run
                    e = int(w["win_end_ns"]) - ref_run
                    total += e - a
                    for i, (ts, setting) in enumerate(bnd):
                        te = bnd[i + 1][0] if i + 1 < len(bnd) else 10 ** 30
                        lo = max(a, ts); hi = min(e, te)
                        if hi > lo and setting.startswith("51000"):
                            h100 += hi - lo

            dc = [int(w["decision_cost_ns"]) for w in sel if w["decision_cost_ns"] not in ("", "0")]
            wn = [int(w["write_ns"]) for w in sw if w.get("write_ns") not in ("", None)]
            rn = [int(w["readback_dur_ns"]) for w in sw if w.get("readback_dur_ns") not in ("", None)]
            delays = [int(w["delay_ns"]) for w in sel]
            row = {"node": args.node, "arm": arm, "mode": mode, "windows": nwin, "minutes": round(minutes, 3),
                   "switches": len(sw), "switches_per_min": round(len(sw) / minutes, 3), "rollbacks": len(rb), "rollbacks_per_min": round(len(rb) / minutes, 3),
                   "pct_H100_target": round(100.0 * tgt100 / nwin, 3), "H100_actual_residency_pct": round(100.0 * h100 / total, 3) if total > 0 else "",
                   "decision_cost_us_mean": round(statistics.mean(dc) / 1000.0, 3) if dc else "", "decision_cost_us_p50": round(q(sorted(dc), 0.5) / 1000.0, 3) if dc else "",
                   "decision_cost_us_p95": round(q(sorted(dc), 0.95) / 1000.0, 3) if dc else "", "decision_cost_us_max": round(max(dc) / 1000.0, 3) if dc else "",
                   "write_us_mean": round(statistics.mean(wn) / 1000.0, 3) if wn else "", "write_us_p50": round(q(sorted(wn), 0.5) / 1000.0, 3) if wn else "",
                   "write_us_p95": round(q(sorted(wn), 0.95) / 1000.0, 3) if wn else "", "write_us_max": round(max(wn) / 1000.0, 3) if wn else "",
                   "readback_us_mean": round(statistics.mean(rn) / 1000.0, 3) if rn else "", "readback_us_p95": round(q(sorted(rn), 0.95) / 1000.0, 3) if rn else "",
                   "write_plus_readback_us_per_switch_mean": round(statistics.mean([a + b for a, b in zip(wn, rn)]) / 1000.0, 3) if wn and rn else "",
                   "write_total_ms_per_min": round(sum(wn) / 1e6 / minutes, 4) if wn else 0.0,
                   "supervisor_wake_delay_us_p50": round(q(sorted(delays), 0.5) / 1000.0, 2), "supervisor_wake_delay_us_max": round(max(delays) / 1000.0, 2)}
            cm.append(row)
    with open(args.out / "controller_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cm[0].keys())); w.writeheader(); w.writerows(cm)

    # ---------- run-level resource table per arm (from runs.csv)
    res = []
    for arm in arms:
        rr = [r for r in runs if r["arm"] == arm]
        wall = sum(float(r["wall_s"]) for r in rr)
        g = lambda k: sum(int(r[k]) for r in rr if r.get(k) not in ("", None))
        res.append({"node": args.node, "arm": arm, "runs": len(rr), "wall_s": round(wall, 2),
                    "child_usage_usec": g("cpu_usage_usec"), "child_usage_cores": round(g("cpu_usage_usec") / (wall * 1e6), 4),
                    "nr_periods": g("nr_periods"), "nr_throttled": g("nr_throttled"), "throttled_usec": g("throttled_usec"),
                    "throttled_usec_per_s": round(g("throttled_usec") / wall, 1),
                    "parent_nr_throttled": g("parent_nr_throttled"), "parent_throttled_usec": g("parent_throttled_usec"),
                    "steal_pct_max": max(float(r["steal_pct"]) for r in rr), "idle_pct_min": min(float(r["idle_pct"]) for r in rr),
                    "redis_usr_ms": round(sum(float(r["redis_usr_ms"]) for r in rr if r.get("redis_usr_ms") not in ("", None)), 1),
                    "redis_sys_ms": round(sum(float(r["redis_sys_ms"]) for r in rr if r.get("redis_sys_ms") not in ("", None)), 1),
                    "redis_cpu_ms_per_s": round(sum(float(r["redis_usr_ms"]) + float(r["redis_sys_ms"]) for r in rr if r.get("redis_usr_ms") not in ("", None)) / wall, 2),
                    "vol_ctxt": g("voluntary_ctxt_switches"), "nonvol_ctxt": g("nonvoluntary_ctxt_switches")})
    with open(args.out / "run_resources.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0].keys())); w.writeheader(); w.writerows(res)

    # ---------- stage tidy table
    with open(args.out / "stage_table.csv", "w", newline="") as f:
        cols = ["node", "block", "order", "arm", "stage", "mode", "n", "sched_n", "sched_rps", "comp_rps", "lat_p50", "lat_p95", "lat_p99", "lat_p999", "lat_max", "steady_p99", "steady_p999", "disp_p99", "resp_p99", "late_replies", "late_replies_steady", "deadline_ms", "pure_covered_ns", "uncovered_ns"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader()
        for r in stages:
            w.writerow({"node": args.node, **r})
    # ---------- key summary json
    key = {}
    for r in rows:
        if r["contrast"] == "APC_sparse_vs_APC_orig" and r["metric"] in ("p99", "steady_p99", "p999", "comp_rps"):
            key["%s|%s|%s" % (r["contrast"], r["mode"], r["metric"])] = {"geo": r["geo_mean_ratio"], "ci": [r["ci95_lo"], r["ci95_hi"]], "p2": r["signflip_p_two_sided"], "p1": r["signflip_p_one_sided_improve"], "imp": r["improved_blocks"], "worst": r["worst_ratio"], "holm": r.get("holm_two_sided_within_contrast")}
    json.dump({"node": args.node, "track": args.track, "blocks": len(blocks), "arms": arms, "key": key}, open(args.out / "summary.json", "w"), indent=1)
    print("stats done", args.node, "blocks", len(blocks), "rows", len(rows))


if __name__ == "__main__":
    main()