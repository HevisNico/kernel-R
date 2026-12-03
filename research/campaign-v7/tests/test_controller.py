"""Campaign v7: unit tests of the terminal-only controller (controller.py) and the boundary check (boundary_check.py).
Pure Python on a fake network, no simulation.

  python -B tests/test_controller.py
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import boundary_check as B  # noqa: E402
import controller as C  # noqa: E402
from fakes import A_TRAIN, CELLS, X0, FakeNet  # noqa: E402


def roundtrip(x):
    return json.loads(json.dumps(x))


def session():
    net = FakeNet(X0)
    cal = C.calibrate(C.ControllerView(net), CELLS, A_TRAIN)
    calib_log = dict(session="calib", actions=roundtrip(net.actions))
    p = C.plan(cal)
    trim_net = FakeNet(X0)
    C.trim(C.ControllerView(trim_net), C.commands(p))
    return net, cal, p, calib_log, trim_net


class D3(unittest.TestCase):
    def test_target_and_wrap(self):
        self.assertEqual(C.TARGET, 63 / 128)
        self.assertEqual(C.TAU_MIN, 1 / 64)
        self.assertEqual(C.trim_ds(0.75), (0.75 - 63 / 128, False))
        self.assertEqual(C.trim_ds(0.25), (0.25 + 1 - 63 / 128, False))
        self.assertEqual(C.trim_ds(63 / 128), (0.0, True))
        self.assertTrue(C.trim_ds(63 / 128 + 1 / 128)[1])
        self.assertFalse(C.trim_ds(63 / 128 + 1 / 64)[1])

    def test_groups(self):
        g = C.groups_of(CELLS)
        self.assertEqual(g[0], [("c1_0", 0, (1, 2)), ("c1_1", 0, (1,)), ("c2_0", 0, (1,))])
        self.assertEqual(g[1], [("c1_1", 1, (2,))])


class Algorithm(unittest.TestCase):
    def test_bisection_reads(self):
        net = FakeNet(X0)
        net._reset()
        x = C.crossing(net, {"c2_0": (1,)})
        self.assertEqual(sum(1 for a in net.actions if a["op"] == "latch"), C.STEPS)
        self.assertLess(x["c2_0"]["lo"], X0[("c2_0", (1,))])
        self.assertGreaterEqual(x["c2_0"]["hi"], X0[("c2_0", (1,))])

    def test_trim_lands_on_target(self):
        net, cal, p, _, trim_net = session()
        kept = {w["group"] for w in p["writes"]}
        self.assertTrue(kept, p["groups"])
        for key, row in p["groups"].items():
            c, g = key.split("/")
            ports = tuple(row["ports"])
            ph = trim_net.true_phase((c, ports), row["A_train"])
            if key in kept:
                self.assertAlmostEqual(ph, C.TARGET, delta=2e-3, msg=key)
            self.assertNotIn("refused", row)

    def test_both_cell_is_one_group_write(self):
        _, _, p, _, _ = session()
        w = [x for x in p["writes"] if x["group"].startswith("c1_0")]
        self.assertEqual(len(w), 1)
        self.assertEqual(w[0]["ports"], ["c1_0/1", "c1_0/2"])
        self.assertEqual(w[0]["split"], "equal")
        self.assertIn("c1_0", C.both_trimmed(p))

    def test_skip_below_one_64th(self):
        # a group whose phase is already on the target: X0 = A_train exp(step (n - 1 + t))
        step = 0.35
        x0 = A_TRAIN["copy"] * math.exp(step * (2 + C.TARGET + 1 / 256))
        net = FakeNet({("c2_0", (1,)): x0}, step=step)
        p = C.plan(C.calibrate(net, [("c2_0", "copy")], A_TRAIN))
        self.assertIn("skipped", p["groups"]["c2_0/g0"])
        self.assertEqual(p["writes"], [])

    def test_refusals(self):
        net = FakeNet({("c2_0", (1,)): 1.0})                      # fires at the preset
        p = C.plan(C.calibrate(net, [("c2_0", "copy")], A_TRAIN))
        self.assertEqual(p["groups"]["c2_0/g0"]["refused"], "fires at the preset (n = 0)")
        net = FakeNet({("c2_0", (1,)): 7.9}, step=0.05)           # too far for six writes
        p = C.plan(C.calibrate(net, [("c2_0", "copy")], A_TRAIN))
        self.assertTrue(p["groups"]["c2_0/g0"]["refused"].startswith("still above"))

    def test_plan_sealed(self):
        _, cal, p, _, _ = session()
        self.assertEqual(C.check_plan(p), (True, None))
        q = copy.deepcopy(p)
        q["writes"][0]["k"] += 1e-9
        self.assertFalse(C.check_plan(q)[0])
        self.assertEqual(C.plan(roundtrip(cal))["sha256"], p["sha256"])

    def test_view_hides_verification(self):
        v = C.ControllerView(FakeNet(X0))
        self.assertFalse(hasattr(v, "verification"))
        with self.assertRaises(AttributeError):
            v.extra = 1

    def test_sham_same_commands_no_move(self):
        _, _, p, _, _ = session()
        a, b = FakeNet(X0), FakeNet(X0, apply_gates=False)
        C.trim(a, C.commands(p))
        C.trim(b, C.commands(p))
        self.assertEqual(a.actions, b.actions)
        self.assertTrue(all(v == 0.0 for v in b.w.values()))
        self.assertTrue(any(v > 0 for v in a.w.values()))


class DraftA(unittest.TestCase):
    def test_tau_min_parameter(self):
        _, cal, p, _, _ = session()
        q = C.plan(cal, tau_min=1 / 32)
        self.assertEqual(q["target"], (1 - 1 / 32) / 2)
        self.assertNotEqual(q["sha256"], p["sha256"])
        self.assertEqual(C.trim_ds(0.5, 1 / 32), (0.5 - (1 - 1 / 32) / 2, True))
        self.assertFalse(C.trim_ds(0.6, 1 / 32)[1])
        with self.assertRaises(ValueError):
            C.plan(cal, tau_min=0)

    def test_crossing_outside_range_refused(self):
        net = FakeNet({("c2_0", (1,)): 9.5})                    # above HI: never fires
        p = C.plan(C.calibrate(net, [("c2_0", "copy")], A_TRAIN))
        self.assertTrue(p["groups"]["c2_0/g0"]["refused"].startswith("crossing outside the probe range"))
        net = FakeNet({("c2_0", (1,)): 0.05})                   # below LO: fires at every probe
        p = C.plan(C.calibrate(net, [("c2_0", "copy")], A_TRAIN))
        self.assertTrue(p["groups"]["c2_0/g0"]["refused"].startswith("crossing outside the probe range"))

    def test_k_outside_level_box_refused(self):
        import math

        def cal(phi, r):
            """One copy group, n = 1: X0 -> X1 one step of 1 (ln units), X_q at quarter ratio R, phase PHI."""
            X0 = 4.0
            X1 = X0 / math.e
            A = X0 * math.exp(-phi)
            Xq = X1 * math.exp(-r)
            br = lambda x: dict(lo=x, hi=x)
            return dict(groups={"c2_0/g0": dict(cell="c2_0", group=0, ports=[1], A_train=A, phase=0,
                                               X=[br(X0), br(X1), br(Xq)],
                                               writes=[dict(k=1.0, amp=1.0, fired=False), dict(k=0.25, amp=1.0, fired=False)])})
        ok = C.plan(cal(0.75, 0.25))["groups"]["c2_0/g0"]          # B = 0: k = ds
        self.assertAlmostEqual(ok["k"], 0.75 - C.TARGET)
        self.assertNotIn("refused", ok)
        low = C.plan(cal(0.75, 0.9))["groups"]["c2_0/g0"]          # B = 0.867 > ds: k < 0
        self.assertTrue(low["refused"].startswith("k ") and "level box" in low["refused"], low)
        high = C.plan(cal(0.2, 1.6))["groups"]["c2_0/g0"]          # r > 1: B > 1, A < 0, k > 1
        self.assertGreater(high["k"], 1)
        self.assertIn("level box", high["refused"])

    def test_single_port_switch(self):
        net = FakeNet(X0)
        cal = C.calibrate(net, CELLS, A_TRAIN, single_port=True)
        sp = cal["groups"]["c1_0/g0"]["single_port"]
        self.assertEqual([(x["when"], x["port"]) for x in sp], [("X0", 1), ("X0", 2), ("Xq", 1), ("Xq", 2)])
        self.assertNotIn("single_port", cal["groups"]["c2_0/g0"])
        base = C.calibrate(FakeNet(X0), CELLS, A_TRAIN)
        self.assertEqual(C.plan(cal)["writes"], C.plan(base)["writes"])
        p = C.plan(cal)
        ok, bad, _ = B.check(CELLS, A_TRAIN, dict(session="calib", actions=roundtrip(net.actions)), roundtrip(p))
        self.assertTrue(ok, bad)

    def test_cost(self):
        net, _, p, calib_log, trim_net = session()
        c = C.cost(calib_log["actions"], p)
        self.assertEqual(c["total"]["slots"], sum(1 for a in net.actions if a["op"] == "latch"))
        self.assertGreaterEqual(c["cells"]["c2_0"]["nominal_writes"], 1)
        self.assertEqual(c["cells"]["c2_0"]["fractional_writes"], 1)
        t = C.cost(trim_net.actions)
        self.assertEqual(t["total"]["fractional_writes"] + t["total"]["nominal_writes"], len(p["writes"]))

    def test_controller_imports(self):
        self.assertEqual(B.imports() - B.ALLOWED_IMPORTS, set())


class Boundary(unittest.TestCase):
    def test_clean_logs_pass(self):
        _, _, p, calib_log, trim_net = session()
        ok, bad, det = B.check(CELLS, A_TRAIN, calib_log, roundtrip(p),
                               [dict(session="trim", actions=roundtrip(trim_net.actions))])
        self.assertTrue(ok, bad)
        self.assertEqual(det["replayed_plan_sha256"], p["sha256"])

    def test_voltage_field_fails(self):
        _, _, p, calib_log, _ = session()
        log = copy.deepcopy(calib_log)
        log["actions"][3]["u"] = 0.42
        ok, bad, _ = B.check(CELLS, A_TRAIN, log, p)
        self.assertFalse(ok)
        self.assertTrue(any("not declared" in b for b in bad), bad)

    def test_undeclared_op_fails(self):
        _, _, p, calib_log, _ = session()
        log = copy.deepcopy(calib_log)
        log["actions"].insert(1, dict(i=1, op="read_node", node="xc1_0.vmem1"))
        self.assertFalse(B.check(CELLS, A_TRAIN, log, p)[0])

    def test_flipped_bit_changes_the_replay_or_plan(self):
        _, _, p, calib_log, _ = session()
        log = copy.deepcopy(calib_log)
        lat = [a for a in log["actions"] if a["op"] == "latch"]
        # flip the last bisection read of the first crossing: the controller's next probe would differ
        a = lat[C.STEPS - 2]
        c = sorted(a["read"])[0]
        a["read"][c] = not a["read"][c]
        ok, bad, _ = B.check(CELLS, A_TRAIN, log, p)
        self.assertFalse(ok)

    def test_trim_log_must_be_the_sealed_stream(self):
        _, _, p, calib_log, trim_net = session()
        acts = roundtrip(trim_net.actions)
        acts[1]["k"] = 0.5
        ok, bad, _ = B.check(CELLS, A_TRAIN, calib_log, p, [dict(session="trim", actions=acts)])
        self.assertFalse(ok)
        self.assertTrue(any("trim[0]" in b for b in bad), bad)

    def test_unused_port_fails(self):
        _, _, p, calib_log, _ = session()
        log = copy.deepcopy(calib_log)
        pr = next(a for a in log["actions"] if a["op"] == "probe" and "c2_0/1" in a["amps"])
        pr["amps"]["c2_0/2"] = 1.0
        self.assertTrue(any("not a used port" in b for b in B.form(log["actions"], CELLS)))


if __name__ == "__main__":
    unittest.main()
