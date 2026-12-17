#!/usr/bin/env python3
"""Round 15 harness unit tests. Pure-stdlib; no Redis/cgroup writes are performed here."""
import os, sys, tempfile, unittest, pathlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r15core

R14 = Path(os.environ.get("R15_R14_DIR", "/tmp/sci2repo/manuscript/quota_periods/round14"))


class T1Schedules(unittest.TestCase):
    def test_burst_matches_round14_200ms(self):
        if not (R14 / "clients.py").exists():
            self.skipTest("round14 kit not available")
        sys.path.insert(0, str(R14))
        from clients import build_burst_schedule_ns
        for off_us in (0, 137, 199):  # round14 quirk: phase shift = (offset_us % frame_ms)*1000 ns; equal to ours only below 1 ms
            ref = build_burst_schedule_ns(60.0, "periodic_200ms", 1, off_us)
            got = r15core.burst_schedule_ns(60.0, 200, 40, 600, off_us)
            self.assertEqual(ref, got)

    def test_350ms_rate(self):
        s = r15core.burst_schedule_ns(60.0, 350, 40, 1050, 0)
        self.assertTrue(abs(len(s) / 60.0 - 3000.0) < 20.0)
        self.assertEqual(s, sorted(s))
        self.assertGreaterEqual(s[0], 0)
        self.assertLess(s[-1], 60_000_000_000)

    def test_empty_warm_disabled(self):
        g = [{"kind": "burst", "period_ms": 350, "width_ms": 40, "reqs": 1050, "dur_s": 1.0}]
        self.assertEqual(len(r15core.window_geometry([0], [1], 0)[0]), 0)
        s = r15core.build_schedule(g[0], 1)
        self.assertTrue(all(0 <= x < 1_000_000_000 for x in s))


class T2WindowGeometry(unittest.TestCase):
    def test_aligned_all_pure(self):
        starts = [i * 60_000_000_000 for i in range(4)]
        ends = [x + 60_000_000_000 for x in starts]
        geo, covered, unc = r15core.window_geometry(starts, ends, 600)
        self.assertTrue(all(g["window_class"] == "PURE" for g in geo))
        self.assertEqual([covered[0]] * 4, [60_000_000_000] * 4)
        self.assertEqual(unc, [0, 0, 0, 0])
        self.assertEqual(sum(1 for g in geo if g["stage"] == 2), 150)

    def test_non_multiple_mixed_and_uncovered(self):
        d = 40_200_000_000
        starts = [i * d for i in range(4)]
        ends = [x + d for x in starts]
        total = 4 * d
        nwin = total // r15core.WIN_NS
        self.assertEqual(nwin * r15core.WIN_NS, total)
        geo, covered, unc = r15core.window_geometry(starts, ends, nwin)
        mixed = [g for g in geo if g["window_class"] == "MIXED"]
        self.assertGreater(len(mixed), 0)
        for g in mixed:
            self.assertGreaterEqual(g["n_boundaries"], 1)
            self.assertTrue(len(g["stage_span"].split(";")) >= 2)
        self.assertTrue(all(u >= 0 for u in unc))
        # every PURE window is completely inside one stage
        for i, g in enumerate(geo):
            if g["window_class"] == "PURE":
                ws, we = i * r15core.WIN_NS, (i + 1) * r15core.WIN_NS
                j = g["stage"]
                self.assertTrue(starts[j] <= ws and we <= ends[j])
        self.assertEqual(sum(covered) + sum(unc), total)
        self.assertGreater(sum(unc), 0)


class T3TimedSwitchSafety(unittest.TestCase):
    def _mk(self):
        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        child = root / "child"; child.mkdir()
        parent = root / "parent"; parent.mkdir()
        (child / "cpu.max").write_text("2550 5000\n")
        (parent / "cpu.max").write_text("50000 100000\n")
        return td, child, parent

    def test_success_and_readback(self):
        td, child, parent = self._mk()
        sw = r15core.timed_switch(child, parent, "H100", 0)
        self.assertEqual(sw["actual_setting"], "51000 100000")
        self.assertEqual((child / "cpu.max").read_text().strip(), "51000 100000")
        self.assertEqual((parent / "cpu.max").read_text().strip(), "50000 100000")
        self.assertGreaterEqual(sw["write_end_ns"], sw["write_start_ns"])
        self.assertGreaterEqual(sw["readback_ns"], sw["write_end_ns"])
        sw2 = r15core.timed_switch(child, parent, "H5", 0)
        self.assertEqual(sw2["actual_setting"], "2550 5000")
        td.cleanup()

    def test_parent_changed_rejected(self):
        td, child, parent = self._mk()
        (parent / "cpu.max").write_text("25000 100000\n")
        with self.assertRaises(RuntimeError):
            r15core.timed_switch(child, parent, "H100", 0)
        self.assertEqual((child / "cpu.max").read_text().strip(), "2550 5000")
        td.cleanup()

    def test_readback_mismatch_raises(self):
        td, child, parent = self._mk()
        real_read = Path.read_text
        table = {"cpu.max": "2550 5000\n"}
        def fake_read(self, *a, **k):
            if self.name == "cpu.max" and self.parent == child:
                return "2550 5000\n"
            return real_read(self, *a, **k)
        import unittest.mock as m
        with m.patch.object(Path, "read_text", fake_read):
            with self.assertRaises(RuntimeError):
                r15core.timed_switch(child, parent, "H100", 0)
        td.cleanup()

    def test_invalid_target_rejected_without_write(self):
        td, child, parent = self._mk()
        with self.assertRaises(Exception):
            r15core.timed_switch(child, parent, "H1000", 0)
        self.assertEqual((child / "cpu.max").read_text().strip(), "2550 5000")
        td.cleanup()


class T4Controllers(unittest.TestCase):
    def setUp(self):
        if not (R14 / "clients.py").exists():
            self.skipTest("round14 kit not available")
        sys.path.insert(0, str(R14))
        sys.path.insert(0, str(Path(__file__).resolve().parent))

    def test_sparse_priority_rules(self):
        c = r15core.make_controller("APC_sparse")
        self.assertEqual(c.current, "H5")
        self.assertEqual(c.classify(1000.0, 0.85, 0.0), "closed")   # occupancy priority even if rate low
        self.assertEqual(c.classify(5000.0, 0.72, 0.0), "burst")    # sparse occupancy -> burst despite high rate
        self.assertEqual(c.mode, "combined")                          # fallback still original combined

    def test_fallback_matches_original(self):
        a = r15core.make_controller("APC_orig")
        s = r15core.make_controller("APC_sparse")
        for r, f, cv in [(3000.0, 0.80, 1.2), (3500.0, 0.79, 0.4), (4200.0, 0.80, 0.3), (3000.0, 0.76, 0.9)]:
            self.assertEqual(s.classify(r, f, cv), a.classify(r, f, cv))
        self.assertEqual(a.classify(3005.0, 0.80, 0.127), "closed")   # original: closed when 0.72<f<0.85 and rps<3800? see code

    def test_orig_poisson_stays_h5_while_sparse_enters_h100(self):
        a = r15core.make_controller("APC_orig")
        s = r15core.make_controller("APC_sparse")
        # f in (0.72, 0.85): both controllers fall back to the original combined classifier -> closed -> H5
        a0, s0 = a.step(1200, 1200, 0.80, 0.3, 1.0, 0.4), s.step(1200, 1200, 0.80, 0.3, 1.0, 0.4)
        self.assertEqual((a0[0], s0[0]), ("H5", "H5"))
        # sparse occupancy (f <= 0.72) with high offered rate: original rate guard says closed (H5), Sparse priority says burst (H100)
        seq_a = [a.step(2000, 2000, 0.30, 1.9, 1.0, 0.4)[0] for _ in range(3)]
        seq_s = [s.step(2000, 2000, 0.30, 1.9, 1.0, 0.4)[0] for _ in range(3)]
        self.assertEqual(seq_a[0], "H5")
        self.assertEqual(seq_s[0], "H100")
        self.assertEqual(seq_s[-1], "H100")

    def test_rate_only_and_slot_only_modes(self):
        r = r15core.make_controller("APC_rate_only"); self.assertEqual(r.classify(3000.0, 0.80, 1.2), "burst")
        r2 = r15core.make_controller("APC_rate_only"); self.assertEqual(r2.classify(3000.0, 0.50, 1.9), "burst")
        self.assertEqual(r.classify(4200.0, 0.5, 0.0), "closed")
        v = r15core.make_controller("APC_slot_only"); self.assertEqual(v.classify(5000.0, 0.72, 0.0), "burst")
        self.assertEqual(v.classify(3000.0, 0.85, 0.0), "closed")
        self.assertEqual(v.classify(3000.0, 0.80, 1.0), "burst")

    def test_static_arm_has_no_controller(self):
        self.assertIsNone(r15core.make_controller("H5"))
        self.assertIsNone(r15core.make_controller("H100"))


class T5StepBehaviour(unittest.TestCase):
    def setUp(self):
        if not (R14 / "clients.py").exists():
            self.skipTest("round14 kit not available")
        sys.path.insert(0, str(R14))
        sys.path.insert(0, str(Path(__file__).resolve().parent))

    def test_rollback_and_cooldown_flags_recorded(self):
        s = r15core.make_controller("APC_sparse")
        # reach H100 at low occupancy
        d, info = s.step(900, 900, 0.30, 1.9, 5.0, 0.4)
        self.assertEqual(d, "H100"); self.assertTrue(info["switched"]); self.assertFalse(info["rollback"])
        # closed occupancy at H100 -> immediate rollback to H5
        d, info = s.step(1000, 1000, 1.0, 0.1, 5.0, 0.4)
        self.assertEqual(d, "H5"); self.assertTrue(info["rollback"]); self.assertEqual(info["previous"], "H100")

    def test_zero_request_window_inputs(self):
        s = r15core.make_controller("APC_sparse")
        d, info = s.step(0, 0, 0.0, 0.0, 0.0, 0.4)
        self.assertIn(d, ("H5", "H100"))
        self.assertEqual(info["sched_rps"], 0.0)

    def test_settings_exact(self):
        self.assertEqual(r15core.SETTING_TEXT["H5"], "2550 5000")
        self.assertEqual(r15core.SETTING_TEXT["H100"], "51000 100000")
        self.assertEqual(r15core.PARENT_EXPECTED, "50000 100000")


if __name__ == "__main__":
    unittest.main(verbosity=2)