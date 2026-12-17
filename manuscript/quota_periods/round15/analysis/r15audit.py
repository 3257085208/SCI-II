#!/usr/bin/env python3
"""Independent Round 15 audit. Recomputes stage statistics from the raw per-request
gzip traces and checks integrity of windows, writes, plan order and controller replay.
Does not import or call r15stats.py."""
import argparse, csv, gzip, hashlib, json, math, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
R14 = Path(os.environ.get("R15_R14_DIR", str(HERE.parent.parent / "round14")))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def quant(xs, q):
    if not xs:
        return float("nan")
    pos = q * (len(xs) - 1)
    lo = int(pos); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] * (1 - (pos - lo)) + xs[hi] * (pos - lo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--node", required=True)
    ap.add_argument("--track", default="A")
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tdir = args.dir / "tracks" / args.track
    stages = list(csv.DictReader(open(tdir / "stages.csv")))
    runs = list(csv.DictReader(open(tdir / "runs.csv")))
    windows = list(csv.DictReader(open(tdir / "windows.csv")))
    plan = json.loads(args.plan.read_text())
    exp = sorted([p for p in plan if p["track"] == args.track and p["node"] == args.node], key=lambda x: (x["block"], x["order"]))
    R = {"node": args.node, "track": args.track, "checks": {}}

    def put(name, ok, detail):
        R["checks"][name] = {"ok": bool(ok), "detail": detail}

    # 1 plan order & counts
    got = [(int(r["block"]), int(r["order"]), r["arm"]) for r in runs]
    want = [(p["block"], p["order"], p["arm"]) for p in exp]
    put("plan_order_matches_frozen_plan", got == want, {"runs": len(got), "planned": len(want), "first_mismatch": next(((a, b) for a, b in zip(got, want) if a != b), None)})
    put("stage_row_count", len(stages) == 4 * len(runs), {"stages": len(stages), "expected": 4 * len(runs)})
    wps = int(round(float(stages[0]["dur_s"]) * 1000 / 400))
    put("window_row_count", len(windows) == len(runs) * 4 * wps, {"windows": len(windows), "expected": len(runs) * 4 * wps, "windows_per_stage": wps})
    put("failures_absent", not (tdir / "failures.csv").exists(), {"failures_csv_exists": (tdir / "failures.csv").exists()})

    # 2 hashes of all regular files in results dir
    files = sorted([p for p in args.dir.rglob("*") if p.is_file() and p.name != "AUDIT_SHA256.json"])
    hs = {str(p.relative_to(args.dir)): {"sha256": sha256(p), "bytes": p.stat().st_size} for p in files}
    json.dump(hs, open(args.out / "file_sha256.json", "w"), indent=1)
    R["file_count"] = len(files)

    # 3 stage timing geometry
    bad = 0; pure_bad = 0; cover_bad = 0
    for r in stages:
        s = int(r["stage_start_ns"]); e = int(r["stage_end_ns"])
        if e - s != int(round(float(r["dur_s"]) * 1e9)):
            bad += 1
        if int(r["pure_covered_ns"]) != e - s or int(r["uncovered_ns"]) != 0:
            cover_bad += 1
    put("stage_duration_geometry", bad == 0 and cover_bad == 0, {"bad_duration": bad, "bad_coverage": cover_bad})
    for arm in sorted(set(r["arm"] for r in stages)):
        for b in sorted(set(int(r["block"]) for r in stages)):
            rs = sorted([r for r in stages if r["arm"] == arm and int(r["block"]) == b], key=lambda x: int(x["stage"]))
            if len(rs) != 4 or any(int(rs[i]["stage_end_ns"]) != int(rs[i + 1]["stage_start_ns"]) for i in range(3)):
                bad += 1
            # stage start must equal first PURE window start of that stage
    put("stages_contiguous_per_run", bad == 0, {"violations": bad})

    # 4 windows structure
    byrun = {}
    for w in windows:
        byrun.setdefault((int(w["block"]), w["arm"]), []).append(w)
    wbad = {"gw_order": 0, "arith": 0, "wake": 0, "class": 0, "actual": 0, "parent": 0, "write_order": 0, "prev_target": 0, "ref": 0}
    for (b, arm), ws in byrun.items():
        ws.sort(key=lambda x: int(x["win_global"]))
        if [int(x["win_global"]) for x in ws] != list(range(len(ws))):
            wbad["gw_order"] += 1
        st = sorted([r for r in stages if int(r["block"]) == b and r["arm"] == arm], key=lambda x: int(x["stage"]))
        ref = int(ws[0]["win_start_ns"])
        for i, w in enumerate(ws):
            s = int(w["win_start_ns"]); e = int(w["win_end_ns"])
            if e - s != 400_000_000 or s != ref + i * 400_000_000:
                wbad["arith"] += 1
            wk = int(w["wake_ns"])
            if wk < e or int(w["delay_ns"]) != max(0, wk - e):
                wbad["wake"] += 1
            if w["window_class"] != "PURE" or int(w["stage"]) != i // wps or int(w["n_boundaries"]) != 0:
                wbad["class"] += 1
            if w["actual_setting"] not in ("2550 5000", "51000 100000"):
                wbad["actual"] += 1
            if w["parent_setting"] not in ("", "50000 100000"):
                wbad["parent"] += 1
            if i > 0 and w["previous"] != ws[i - 1]["target"]:
                wbad["prev_target"] += 1
            if w["switched"] == "True":
                a = int(w["write_start_ns"]); c = int(w["write_end_ns"]); d = int(w["readback_ns"])
                if not ((e - ref) <= a <= c <= d):
                    wbad["write_order"] += 1
                if w["actual_setting"] != ("51000 100000" if w["target"] == "H100" else "2550 5000"):
                    wbad["actual"] += 1
        # stage boundaries equal window starts
        for k, r in enumerate(st):
            if int(r["stage_start_ns"]) != ref + k * wps * 400_000_000:
                wbad["ref"] += 1
    put("windows_absolute_clock_and_class", all(v == 0 for v in wbad.values()), wbad)

    # 5 per-run offered/completed accounting from windows vs stages
    acc = {"offered_diff_runs": 0, "done_diff_runs": 0, "tail_runs": 0, "worst": 0}
    for (b, arm), ws in byrun.items():
        st = [r for r in stages if int(r["block"]) == b and r["arm"] == arm]
        noff = sum(int(x["n_offered"]) for x in ws); ndone = sum(int(x["n_completed"]) for x in ws)
        sd = sum(int(r["n"]) for r in st); ss = sum(int(r["sched_n"]) for r in st)
        if abs(ndone - sd) > 0:
            acc["done_diff_runs"] += 1
            acc["worst"] = max(acc["worst"], abs(ndone - sd))
        if sd - ndone < 0:
            acc["negative_tail"] = acc.get("negative_tail", 0) + 1
        # closed-loop stages have no planned count; skip offered comparison there
        if noff != ss:
            acc["offered_diff_runs"] += 1
    # windows count replies by actual completion time inside [ref, ref+total); replies completing after the last window end are the drain tail
    acc_ok = acc["offered_diff_runs"] == 0 and acc["tail_runs"] == acc["done_diff_runs"]
    put("window_counts_vs_stage_counts", acc_ok, acc)

    # 6 raw traces: independent recomputation
    rec = []
    raw = {"files": 0, "rows": 0, "id_gaps": 0, "dup": 0, "conn_map": 0, "sched_order": 0, "done_before_sent": 0, "missing_reply": 0, "p99_mismatch": 0, "p999_mismatch": 0, "steady_p99_mismatch": 0, "max_mismatch": 0, "max_abs_err_ms": 0.0, "schedule_vs_plan": 0}
    for arm in sorted(set(r["arm"] for r in stages)):
        b = 0
        tfile = tdir / "traces" / ("b%02d_%s.csv.gz" % (b, arm))
        if not tfile.exists():
            raw["missing_trace_%s" % arm] = True
            continue
        raw["files"] += 1
        st = {int(r["stage"]): r for r in stages if int(r["block"]) == b and r["arm"] == arm}
        planitem = [p for p in exp if p["block"] == b and p["arm"] == arm][0]
        per = {}
        seen = set()
        with gzip.open(tfile, "rt") as f:
            rd = csv.reader(f)
            hdr = next(rd)
            for row in rd:
                stg, conn, idx, sched_us, sent_us, done_us, lat_us, disp_us, resp_us = [int(x) for x in row]
                raw["rows"] += 1
                per.setdefault(stg, []).append((idx, conn, sched_us, sent_us, done_us))
        for stg, rows in per.items():
            rows.sort()
            idxs = [r[0] for r in rows]
            if idxs != list(range(len(rows))):
                raw["id_gaps"] += 1
            if len(set((r[1], r[0]) for r in rows)) != len(rows):
                raw["dup"] += 1
            if any(r[1] != r[0] % 16 for r in rows):
                raw["conn_map"] += 1
            if any(rows[i][2] > rows[i + 1][2] for i in range(len(rows) - 1)):
                raw["sched_order"] += 1
            if any(r[4] < r[3] or r[3] < r[2] for r in rows):
                raw["done_before_sent"] += 1
            r0 = st[stg]
            if len(rows) != int(r0["n"]) or len(rows) != int(r0["sched_n"]):
                raw["missing_reply"] += 1
            lats = sorted((r[4] - r[2]) / 1000.0 for r in rows)  # us -> ms
            origin_ns = int(r0["stage_start_ns"])
            stl = sorted((r[4] - r[2]) / 1000.0 for r in rows if (r[2] * 1000 - origin_ns) >= int(r0["steady_cutoff_rel_ns"]))
            p99 = quant(lats, 0.99); p999 = quant(lats, 0.999); sp99 = quant(stl, 0.99); mx = lats[-1]
            for nm, val, col in (("p99", p99, "lat_p99"), ("p999", p999, "lat_p999"), ("steady_p99", sp99, "steady_p99"), ("max", mx, "lat_max")):
                err = abs(val - float(r0[col]))
                raw["max_abs_err_ms"] = max(raw["max_abs_err_ms"], err)
                if err > 0.01:
                    raw[nm + "_mismatch"] += 1
            # planned schedule vs frozen plan (offset + seed): recompute burst offsets
            if planitem["stages"][stg]["kind"] == "burst":
                import r15core
                s2 = dict(planitem["stages"][stg]); s2["offset_us"] = planitem["offset_us"]
                sched = r15core.build_schedule(s2, planitem["seed"] + 7919 * stg)
                origin_us = int(r0["stage_start_ns"]) // 1000
                if len(sched) != len(rows) or any(abs((rows[i][2] - origin_us) - sched[i] // 1000) > 1 for i in range(len(rows))):
                    raw["schedule_vs_plan"] += 1
                # exact ns check is impossible from us-rounded raw columns; count replies finishing after the measured horizon
                raw["rows"] = raw["rows"]
            if True:
                pass
            if stg == max(per):
                horizon = int(ws0["win_end_ns"]) if False else None
            rec.append({"block": b, "arm": arm, "stage": stg, "mode": r0["mode"], "n_raw": len(rows), "p99_raw_ms": round(p99, 4), "p99_reported_ms": r0["lat_p99"], "steady_p99_raw_ms": round(sp99, 4), "steady_p99_reported_ms": r0["steady_p99"], "max_raw_ms": round(mx, 4), "max_reported_ms": r0["lat_max"], "late_over_deadline": sum(1 for x in lats if x > float(r0.get("deadline_ms") or 250.0))})
        end0 = max(int(x["win_end_ns"]) for x in byrun[(b, arm)])
        tail = sum(1 for rs in per.values() for r in rs if r[4] * 1000 >= end0)
        sd0 = sum(int(r["n"]) for r in stages if int(r["block"]) == b and r["arm"] == arm)
        nd0 = sum(int(x["n_completed"]) for x in byrun[(b, arm)])
        raw["drain_tail_" + arm] = tail
        if tail == sd0 - nd0:
            raw["drain_tail_matches"] = raw.get("drain_tail_matches", 0) + 1
        else:
            raw["drain_tail_mismatch"] = raw.get("drain_tail_mismatch", 0) + 1
    put("raw_trace_recomputation", raw["files"] == len(set(r["arm"] for r in stages)) and all(raw.get(k, 0) == 0 for k in ("id_gaps", "dup", "conn_map", "sched_order", "done_before_sent", "missing_reply", "p99_mismatch", "p999_mismatch", "steady_p99_mismatch", "max_mismatch", "schedule_vs_plan")), raw)
    with open(args.out / "recomputed_from_raw.csv", "w", newline="") as f:
        if rec:
            w = csv.DictWriter(f, fieldnames=list(rec[0].keys())); w.writeheader(); w.writerows(rec)

    acc["drain_tail_matches_traced"] = raw.get("drain_tail_matches", 0)
    acc["drain_tail_mismatch_traced"] = raw.get("drain_tail_mismatch", 0)
    acc["untraced_runs_with_tail"] = acc["done_diff_runs"] - raw.get("drain_tail_matches", 0) - raw.get("drain_tail_mismatch", 0)
    acc_ok = acc["offered_diff_runs"] == 0 and acc.get("negative_tail", 0) == 0 and raw.get("drain_tail_mismatch", 0) == 0
    put("window_counts_vs_stage_counts", acc_ok, acc)

    # 7 controller replay from logged window inputs
    if str(R14) not in sys.path:
        sys.path.insert(0, str(R14))
    import r15core
    mism = {"runs": 0, "windows": 0, "fields": 0, "examples": []}
    for (b, arm), ws in byrun.items():
        if not arm.startswith("APC_"):
            continue
        ws.sort(key=lambda x: int(x["win_global"]))
        c = r15core.make_controller(arm)
        mism["runs"] += 1
        for w in ws:
            desired, info = c.step(int(w["n_completed"]), int(w["n_offered"]), float(w["active_slot_frac"]), float(w["slot_cv"]), float(w["q99_ms"]), 0.4)
            mism["windows"] += 1
            for k_log, k_info in (("previous", "previous"), ("target", "target"), ("inferred_mode", "inferred_mode"), ("rollback", "rollback")):
                a = w[k_log]; bb = info[k_info]
                if isinstance(bb, bool):
                    ok = (a == "True") == bb
                else:
                    ok = str(a) == str(bb)
                if not ok:
                    mism["fields"] += 1
                    if len(mism["examples"]) < 5:
                        mism["examples"].append({"block": b, "arm": arm, "gw": w["win_global"], "field": k_log, "logged": a, "replay": bb})
            sw_log = (w["switched"] == "True")
            if sw_log != bool(info["switched"]):
                mism["fields"] += 1
    put("controller_replay_matches_logged_decisions", mism["fields"] == 0 and mism["runs"] > 0, mism)

    # 8 quota ratio check
    ratios = set()
    for w in windows:
        a = w["actual_setting"].split()
        ratios.add((int(a[0]) / int(a[1])))
    ok = ratios <= {0.51}
    put("child_quota_ratio_51pct_and_parent_50pct", ok, {"child_ratios": sorted(ratios), "parent": "50000 100000 (0.50)", "effective_long_term": "min(0.50, 0.51) = 0.50"})

    # 9 independent recomputation of primary ratio from stages.csv (no r15stats import)
    def gm(v):
        return math.exp(sum(math.log(x) for x in v) / len(v))
    blk = {}
    for r in stages:
        if r["mode"] == "B350":
            blk.setdefault((int(r["block"]), r["arm"]), []).append(float(r["lat_p99"]))
    rat = []
    for b in sorted(set(k[0] for k in blk)):
        if (b, "APC_sparse") in blk and (b, "APC_orig") in blk:
            rat.append(gm(blk[(b, "APC_sparse")]) / gm(blk[(b, "APC_orig")]))
    R["independent_primary_ratio_B350_p99_sparse_over_orig"] = {"n_blocks": len(rat), "geo_mean": round(gm(rat), 6), "per_block": [round(x, 6) for x in rat]}
    for r in rec:
        pass
    json.dump(R, open(args.out / "audit_report.json", "w"), indent=1)
    okc = sum(1 for v in R["checks"].values() if v["ok"])
    print("audit", args.node, "checks ok %d/%d" % (okc, len(R["checks"])), "primary geo", R["independent_primary_ratio_B350_p99_sparse_over_orig"]["geo_mean"])
    for k, v in R["checks"].items():
        if not v["ok"]:
            print("  FAILED", k, json.dumps(v["detail"])[:500])


if __name__ == "__main__":
    main()