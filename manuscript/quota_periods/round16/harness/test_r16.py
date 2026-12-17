#!/usr/bin/env python3
"""Local unit tests for Round 16 harness (no services or cgroup operations)."""
import gzip, json, os, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "/root/r14" if os.path.isdir("/root/r14") else str(HERE.parent.parent / "round14"))
import r16core as C


def brute_schedule(dur_s, P, W, R, off_ms):
    dur_ns = int(dur_s * 1e9); Pn = P * 1_000_000; Wn = W * 1_000_000; off = off_ms * 1_000_000
    out = []
    for k in range(dur_ns // Pn):
        for i in range(R):
            out.append((k * Pn + off + ((2 * i + 1) * Wn) // (2 * R)) % dur_ns)
    return sorted(out)


def test_schedule_counts_and_wrap():
    for dur, P, R, n in [(56, 350, 1050, 168000), (56, 200, 600, 168000), (28, 350, 1050, 84000), (28, 200, 600, 84000)]:
        for off in (0, 25, 50, 75, 100, 125, 150, 175, 200, 225, 250, 275, 300, 325):
            s, m = C.build_burst_schedule_stage(dur, P, 40, R, off)
            assert len(s) == n and m["planned_n"] == n and s == sorted(s)
            assert s == brute_schedule(dur, P, 40, R, off)
            assert min(s) >= 0 and max(s) < dur * 1_000_000_000
            assert m["n_frames"] == dur * 1000 // P
            exp_wrap = 1 if (off % P) + 40 > P else 0
            assert m["wrapped_pulses"] == exp_wrap, (dur, P, off, m)
            if exp_wrap:
                assert m["wrapped_requests"] > 0
                # wrapped head and tail pieces exist near both stage ends
                assert min(s) < 20_000_000 and max(s) > dur * 1_000_000_000 - 40_000_000
    # closed stages
    s, m = C.build_stage_schedule({"label": "Closed16", "kind": "closed", "dur_s": 56.0}, 25)
    assert s is None and m["planned_n"] is None


def test_arm_roles_and_controllers():
    exp = {"H5": ("H5", False, False, True), "H100": ("H100", False, False, True), "Original": ("H5", True, False, True),
           "Sparse": ("H5", True, False, True), "off": ("H5", False, False, False), "count": ("H5", False, False, True),
           "shadow_original": ("H5", True, True, True), "shadow_sparse": ("H5", True, True, True),
           "live_original": ("H5", True, False, True), "live_sparse": ("H5", True, False, True)}
    for k, v in exp.items():
        assert C.arm_roles(k)[:4] == v, k
    assert C.make_controller("H5") is None and C.make_controller("off") is None and C.make_controller("count") is None
    assert C.make_controller("Original").__class__.__name__ == "ApcRateLiveController"
    sp = C.make_controller("Sparse")
    assert sp.__class__.__name__ == "Sparse" and sp.current == "H5"


def test_sparse_priority_boundary():
    # Sparse overrides the rate guard when occupancy <= 0.72; Original (combined) classifies the same window closed.
    orig = C.make_controller("Original"); sp = C.make_controller("Sparse")
    d1, i1 = orig.step(0, 2000, 0.72, 0.2, 100.0, 0.4)   # sched_rps=5000 >= 4200
    d2, i2 = sp.step(0, 2000, 0.72, 0.2, 100.0, 0.4)
    assert d1 == "H5" and i1["target"] == "H5" and not i1["switched"]
    assert d2 == "H100" and i2["switched"] and i2["target"] == "H100"
    # >=0.85 closed rule also applies to Sparse; middle band delegates to combined
    sp2 = C.make_controller("Sparse")
    d, i = sp2.step(100, 1000, 0.90, 0.1, 10.0, 0.4)  # sched_rps=2500, f>=0.85 -> closed
    assert d == "H5" and i["inferred_mode"] == "closed"
    sp3 = C.make_controller("Sparse"); orig3 = C.make_controller("Original")
    for obs in [(0, 1200, 0.10, 1.3, 90.0), (0, 1800, 0.80, 0.25, 95.0), (1500, 1500, 0.60, 0.9, 50.0), (0, 1700, 0.74, 1.1, 80.0)]:
        d1, i1 = orig3.step(*obs, 0.4)
        d2, i2 = sp3.step(*obs, 0.4)
        # f in (0.72, 0.85): Sparse uses super().classify identical to Original
        if 0.72 < obs[2] < 0.85:
            assert (d1, i1["inferred_mode"], i1["switched"]) == (d2, i2["inferred_mode"], i2["switched"])
    # rollback on closed while at H100 for Sparse
    sp4 = C.make_controller("Sparse")
    d, i = sp4.step(0, 1200, 0.10, 1.5, 90.0, 0.4)  # burst -> H100
    assert d == "H100" and not i["rollback"]
    d, i = sp4.step(1900, 1900, 1.0, 0.0, 20.0, 0.4)  # sched_rps=4750, active=1 -> closed
    assert d == "H5" and i["rollback"] and i["switched"]


def test_window_geometry():
    starts = [0, 56_000_000_000, 112_000_000_000, 168_000_000_000]
    ends = [s + 56_000_000_000 for s in starts]
    geo, cov, unc = C.window_geometry(starts, ends, 224_000_000_000 // C.WIN_NS)
    assert len(geo) == 560 and all(g["window_class"] == "PURE" for g in geo)
    assert sum(cov) == 224_000_000_000 and all(u == 0 for u in unc)
    # non-multiple stage boundary inside a window is MIXED with overlap parts
    geo, cov, unc = C.window_geometry([0, 1_000_000_000], [1_000_000_000, 2_000_000_000], 5)
    assert geo[2]["window_class"] == "MIXED" and geo[2]["n_boundaries"] == 1


def test_raw_roundtrip_and_sha():
    # stage 0: unsorted records with large values; stage 1 tiny; stage 2 empty
    recs0 = [(3, 17, 5_000_000, 5_000_123, 180_000_123), (0, 0, 0, 0, 120_000_000), (15, 2, 1_000_000_999, 1_000_001_100, 1_300_000_000),
             (0, 1, 0, 5_000, 130_000_000)]
    recs1 = [(0, 0, 0, 0, 0)]
    header = {"format": "R16RAW1", "node": "TEST", "stages": [{"label": "B350", "planned_n": 4}, {"label": "Closed16", "planned_n": None}, {"label": "X", "planned_n": 0}]}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "t.r16.gz"
        size, sha, n = C.write_raw_archive(p, header, [recs0, recs1, []])
        assert n == 5 and size == p.stat().st_size and len(sha) == 64
        h, st = C.read_raw_archive(p)
        assert h == header
        assert len(st) == 3 and len(st[0]) == 4 and len(st[1]) == 1 and len(st[2]) == 0
        got = sorted(st[0])
        exp = sorted([(c, a // 1000, s // 1000, d // 1000) for (c, idx, a, s, d) in recs0])
        assert got == exp
        assert st[0][0][0] == 0 and st[0][1][0] == 0 and st[0][2][0] == 3 and st[0][3][0] == 15  # sorted by sched then conn
        assert st[1][0] == (0, 0, 0, 0)
        import hashlib
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha
        # reject non-monotonic record
        try:
            C.write_raw_archive(Path(td) / "bad.r16.gz", header, [[(0, 0, 2000, 1000, 3000)]])
            raise AssertionError("should reject")
        except ValueError:
            pass


def test_plan_consistency():
    root = HERE.parent
    plan = json.loads((root / "freeze" / "plan.json").read_text())
    assert len(plan) == 256
    for node in ("LEC-069", "LEC-058"):
        ts = [x for x in plan if x["node"] == node and x["track"] == "transition"]
        c2 = [x for x in plan if x["node"] == node and x["track"] == "control200"]
        oh = [x for x in plan if x["node"] == node and x["track"] == "overhead"]
        assert len(ts) == 56 and len(c2) == 24 and len(oh) == 48
        assert len(set((x["block"], x["arm"]) for x in ts)) == 56
        assert all(len(x["stages"]) == 4 and all(s["dur_s"] == 56.0 for s in x["stages"]) for x in ts)
        assert all(len(x["stages"]) == 1 and x["stages"][0]["label"] == "B200" and x["stages"][0]["dur_s"] == 56.0 for x in c2)
        assert all(len(x["stages"]) == 3 and all(s["dur_s"] == 28.0 for s in x["stages"]) for x in oh)
        for it in ts + c2 + oh:
            total = int(round(sum(s["dur_s"] for s in it["stages"]) * 1e9))
            assert total % C.WIN_NS == 0
            for s in it["stages"]:
                if s["kind"] == "burst":
                    n = int(round(s["dur_s"] * 1000)) // s["period_ms"] * s["reqs"]
                    assert n in (168000, 84000)
        # same offset & seed and identical stage sequence across the arms of one block
        for b in set(x["block"] for x in ts):
            g = [x for x in ts if x["block"] == b]
            assert len(g) == 4 and len(set(x["seed"] for x in g)) == 1 and len(set(x["offset_ms"] for x in g)) == 1
            assert len(set(tuple(s["label"] for s in x["stages"]) for x in g)) == 1
    pilot = json.loads((root / "freeze" / "pilot_plan.json").read_text())
    assert len(pilot) == 10 and all(x["node"] == "PILOT_LEC-069" for x in pilot)


def test_no_accidental_mutation_of_design():
    # freeze plan must reproduce the design CSVs exactly in arm/order/offset/seed/stage sequence
    design = HERE.parent.parent / "round16_design"
    if not design.exists():
        return
    import csv
    plan = json.loads((HERE.parent / "freeze" / "plan.json").read_text())
    for node in ("LEC-069", "LEC-058"):
        rows = list(csv.DictReader(open(design / (node + ".csv"))))
        assert len(rows) == 128
        for r, it in zip(rows, [x for x in plan if x["node"] == node]):
            assert (r["experiment"], int(r["block"]), int(r["order"]), r["arm"], int(r["offset_ms"]), int(r["shared_seed"])) == (
                it["track"], it["block"], it["order"], it["arm"], it["offset_ms"], it["seed"])
            assert r["stages"].split("|") == [s["label"] for s in it["stages"]]
            assert float(r["seconds_per_stage"]) == it["stages"][0]["dur_s"]


if __name__ == "__main__":
    fs = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for f in fs:
        f(); print("ok", f.__name__)
    print("ALL", len(fs), "TESTS PASSED")