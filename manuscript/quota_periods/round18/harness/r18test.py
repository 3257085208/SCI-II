#!/usr/bin/env python3
"""Local unit/integration tests for Round 18 harness (no real measurement; synthetic local socket only)."""
import asyncio as aio, tempfile, time
from pathlib import Path
import r18core as core
from online_meter import Meter
from policy import Policy

def test_schedules():
    s350, m350 = core.build_stage_schedule({"kind": "burst", "dur_s": 56.0, "period_ms": 350, "width_ms": 40, "reqs": 1050}, 150)
    s200, m200 = core.build_stage_schedule({"kind": "burst", "dur_s": 56.0, "period_ms": 200, "width_ms": 40, "reqs": 600}, 150)
    assert len(s350) == 168000 and len(s200) == 168000
    assert m350["planned_n"] == 168000 and m200["planned_n"] == 168000
    assert s350 == sorted(s350) and s200 == sorted(s200)
    assert 0 <= s350[0] < s350[-1] < 56_000_000_000
    print("schedules ok", len(s350), len(s200))

def test_cache():
    c = core.WindowCache()
    c.add([(400000, .25, 1), (800000, .5, 0)])
    assert c.pop_expected(400000)[1] == .25
    c.add([(1200000, 1.0, 2)])
    assert c.pop_expected(800000)[2] == 0
    assert c.pop_expected(1200000)[1] == 1.0
    try:
        c.add([(1200000, 0.0, 0)])
        raise AssertionError("duplicate accepted")
    except RuntimeError:
        pass
    try:
        c.add([(1000000, 0.0, 0)])
        raise AssertionError("backwards accepted")
    except RuntimeError:
        pass
    d = core.WindowCache()
    d.add([(400000, 0.0, 0)])
    try:
        d.pop_expected(800000)
        raise AssertionError("mismatch accepted")
    except RuntimeError:
        pass
    print("window cache ok")

def test_policy_busy_only():
    p = Policy("busy_only", threshold=.95)
    # initial H5; low busy requests H100; cooldown preserved
    a, sw = p.step(3000.0, .5, .8, .10, False)
    assert (a, sw) == (True, True)
    a, sw = p.step(3000.0, .5, .8, .10, False)  # cooldown 1 -> decrement, no change
    assert (a, sw) == (True, False)
    a, sw = p.step(3000.0, 1.0, 0.0, .99, True)  # busy>=0.95 -> immediate H5 rollback
    assert (a, sw) == (False, True)
    # guard shares busy rule on same features
    for rule in ("original", "sparse", "guard", "boundary"):
        assert isinstance(Policy(rule).step(3000, .5, .8, .2, False)[0], bool)
    print("policy busy_only ok")

def test_raw_roundtrip():
    header = {"format": "R18RAW1", "stages": [{"stage": 0}, {"stage": 1}]}
    recs = [[(0, 0, 1000, 1100, 5000), (1, 1, 2000, 2000, 2300)], [(0, 0, 5000, 5000, 8000)]]
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "x.r18.gz"
        b, sha, n = core.write_raw_archive(p, header, recs)
        h, st = core.read_raw_archive(p)
        assert n == 3 and len(h["stages"]) == 2 and sum(len(x) for x in st) == 3
        assert st[0][0] == (0, 1, 1, 5)  # microseconds floor
        print("raw roundtrip ok", b, sha[:8])

class FakeAdapter:
    async def prepare(self, sock): pass
    def build_request(self, idx): return b"x\n"
    async def read_reply(self, reader):
        line = await reader.readline()
        if line != b"ok\n": raise RuntimeError("bad fake reply %r" % (line,))

async def fake_server(path):
    async def handle(r, w):
        try:
            while True:
                line = await r.readline()
                if not line: break
                w.write(b"ok\n")
                await w.drain()
        finally:
            w.close()
    return await aio.start_unix_server(handle, path=str(path))

async def test_integration():
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        sock = td / "s.sock"
        srv = await fake_server(sock)
        parent = td / "parent"; child = parent / "service"; child.mkdir(parents=True)
        (parent / "cpu.max").write_text("50000 100000\n")
        (child / "cpu.max").write_text("2550 5000\n")
        stages = [
            {"label": "B200", "kind": "burst", "dur_s": 0.8, "period_ms": 200, "width_ms": 40, "reqs": 60},
            {"label": "Closed16", "kind": "closed", "dur_s": 0.8},
            {"label": "B200", "kind": "burst", "dur_s": 0.8, "period_ms": 200, "width_ms": 40, "reqs": 60},
            {"label": "Closed16", "kind": "closed", "dur_s": 0.8},
        ]
        cfg = {"stages": stages, "offset_ms": 150, "warm_s": 0.4}
        try:
            res = await core.run_sequence(sock, FakeAdapter(), cfg, {"parent": parent, "child": child}, "busy_only", n_conns=16, shadow=False, counting=True)
        finally:
            srv.close(); await srv.wait_closed()
        assert len(res["windows"]) == 8, len(res["windows"])
        assert res["meter_stats"]["cache_returned"] == res["meter_stats"]["cache_consumed"] == 8
        assert res["meter_stats"]["meter_final_pending"] == 0
        assert all(w["win_end_us"] == (i + 1) * 400000 for i, w in enumerate(res["windows"]))
        tot = sum(s["n"] for s in res["stage_summaries"])
        assert res["warm_info"]["warm_replies"] == res["warm_info"]["warm_expected"] == 1200
        # roundtrip raw
        header = {"format": "R18RAW1", "stages": [{"stage": i} for i in range(4)]}
        rp = td / "t.r18.gz"
        b, sha, n = core.write_raw_archive(rp, header, res["stage_records"])
        assert n == tot
        h, st = core.read_raw_archive(rp)
        assert sum(len(x) for x in st) == tot
        print("integration ok windows=8 requests=%d events=%d writes=%d guard_sw=%d drain_windows=%d" % (tot, res["meter_stats"]["event_calls"], sum(1 for w in res["windows"] if w["switched"]), sum(1 for w in res["windows"] if w["guard_switched"]), res["meter_stats"]["drain_windows_after_formal"]))

if __name__ == "__main__":
    test_schedules(); test_cache(); test_policy_busy_only(); test_raw_roundtrip()
    aio.run(test_integration())
    print("ALL R18 TESTS PASSED")
